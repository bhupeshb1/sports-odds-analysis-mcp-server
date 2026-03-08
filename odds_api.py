"""
OddsPapi API Client — Sports Odds data fetching.

Async wrapper around the OddsPapi REST API (api.oddspapi.io/v4)
for tournaments, fixture odds, historical line movements, and
account info.
"""

import json
import os
import asyncio
from typing import Optional

import aiohttp


# ── Configuration ──────────────────────────────────────────────────
_config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
with open(_config_path, "r") as f:
    CONFIG = json.load(f)

BASE_URL = CONFIG.get("oddspapi_base_url", "https://api.oddspapi.io/v4")
API_KEY = CONFIG.get("api_key", "")
DEFAULT_BOOKMAKER = CONFIG.get("default_bookmaker", "pinnacle")
DEFAULT_ODDS_FMT = CONFIG.get("default_odds_format", "american")
REQUEST_TIMEOUT = CONFIG.get("request_timeout", 30)

# Sport ID → Name mapping (common ones available on free tier)
SPORT_IDS = {
    10: "Football (Soccer)",
    11: "Basketball",
    12: "Tennis",
    13: "Ice Hockey",
    14: "Handball",
    15: "Volleyball",
}

# Market ID → human-readable name
MARKET_NAMES = {
    "101": "Match Result (1X2)",
    "104": "Over/Under",
}

# Outcome ID → human-readable name
OUTCOME_NAMES = {
    "101": "Home",
    "102": "Draw",
    "103": "Away",
    "104": "Over",
    "105": "Under",
}


class OddsAPIClient:
    """Async client for the OddsPapi Sports Odds API."""

    def __init__(
        self,
        base_url: str = BASE_URL,
        api_key: str = API_KEY,
        timeout: int = REQUEST_TIMEOUT,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=self.timeout,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "SportsOddsMCPServer/1.0",
                },
            )
        return self._session

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()

    async def _get(self, endpoint: str, params: dict | None = None) -> dict | list:
        """Make a GET request to the OddsPapi API."""
        session = await self._get_session()
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        if params is None:
            params = {}
        params["apiKey"] = self.api_key

        try:
            async with session.get(url, params=params, ssl=False) as resp:
                if resp.status == 200:
                    return await resp.json(content_type=None)
                elif resp.status == 404:
                    # No data found — return empty result instead of crashing
                    return [] if endpoint != "historical-odds" else {}
                elif resp.status == 429:
                    raise Exception(
                        "OddsPapi rate limit reached. Please wait a moment and retry."
                    )
                elif resp.status == 401:
                    raise Exception(
                        "Invalid API key. Check your config.json api_key setting."
                    )
                else:
                    text = await resp.text()
                    raise Exception(
                        f"OddsPapi API error ({resp.status}): {text[:300]}"
                    )
        except aiohttp.ClientError as e:
            raise Exception(f"Network error contacting OddsPapi: {str(e)}")
        except asyncio.TimeoutError:
            raise Exception(
                f"OddsPapi request timed out after {self.timeout.total}s"
            )

    # ── Public API ─────────────────────────────────────────────────

    async def get_tournaments(self, sport_id: int = 10) -> list[dict]:
        """
        Get available tournaments/leagues for a sport.

        Args:
            sport_id: Sport ID (10=Soccer, 11=Basketball, 12=Tennis,
                      13=Hockey, 14=Handball, 15=Volleyball)
        Returns:
            List of tournament dicts with tournamentId, tournamentName, etc.
        """
        return await self._get("tournaments", {"sportId": sport_id})

    async def get_odds(
        self,
        tournament_ids: list[int],
        bookmaker: str = DEFAULT_BOOKMAKER,
        odds_format: str = DEFAULT_ODDS_FMT,
    ) -> list[dict]:
        """
        Get upcoming fixtures and odds for given tournaments.

        Args:
            tournament_ids: List of tournament IDs (e.g. [17, 8])
            bookmaker: Bookmaker slug (default: pinnacle)
            odds_format: "decimal" or "american"
        Returns:
            List of fixture dicts with bookmakerOdds.
        """
        ids_str = ",".join(str(t) for t in tournament_ids)
        params = {
            "tournamentIds": ids_str,
            "bookmaker": bookmaker,
            "oddsFormat": odds_format,
        }
        return await self._get("odds-by-tournaments", params)

    async def get_historical_odds(
        self,
        fixture_id: str,
        bookmakers: str = DEFAULT_BOOKMAKER,
    ) -> dict:
        """
        Get historical odds / line movement for a fixture.

        Args:
            fixture_id: Fixture ID string (e.g. "id1000001764618978")
            bookmakers: Comma-separated bookmaker slugs (max 3)
        Returns:
            Dict with fixtureId and bookmakers → markets → outcomes history.
        """
        return await self._get(
            "historical-odds",
            {"fixtureId": fixture_id, "bookmakers": bookmakers},
        )

    async def get_account(self) -> dict:
        """Get account info including subscription and usage stats."""
        return await self._get("account")
