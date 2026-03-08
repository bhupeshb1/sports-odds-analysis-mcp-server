"""
Sports Odds Intelligence — MCP Server

An MCP server powered by the OddsPapi API that provides sports
odds tools for querying live/upcoming odds, comparing bookmaker
lines, detecting value bets, and tracking line movements.
"""

import json
from mcp.server.fastmcp import FastMCP

from odds_api import OddsAPIClient, SPORT_IDS
from analyzers import (
    extract_odds_summary,
    calculate_implied_probabilities,
    find_value_bets,
    analyze_line_movement,
)


# ── Create MCP server ──────────────────────────────────────────────
mcp = FastMCP("sports-odds")

_client: OddsAPIClient | None = None


async def _get_client() -> OddsAPIClient:
    global _client
    if _client is None:
        _client = OddsAPIClient()
    return _client


# ── Tool 1: Get Tournaments ───────────────────────────────────────
@mcp.tool()
async def get_tournaments(sport: str = "soccer") -> str:
    """
    Browse available leagues and tournaments for a sport.

    Use this to discover tournament IDs needed for other tools.
    Returns leagues with their IDs, names, countries, and fixture counts.

    Args:
        sport: Sport name. Options: "soccer" (or "football"), "basketball",
               "tennis", "hockey" (or "ice hockey"), "handball", "volleyball".
               Default: "soccer".
    """
    sport_map = {
        "soccer": 10, "football": 10,
        "basketball": 11,
        "tennis": 12,
        "hockey": 13, "ice hockey": 13,
        "handball": 14,
        "volleyball": 15,
    }
    sport_id = sport_map.get(sport.lower().strip(), 10)

    client = await _get_client()
    try:
        tournaments = await client.get_tournaments(sport_id)
        if not tournaments:
            return json.dumps({"message": f"No tournaments found for {sport}"})

        # Simplify for readability
        simplified = []
        for t in tournaments:
            simplified.append({
                "id": t.get("tournamentId"),
                "name": t.get("tournamentName"),
                "country": t.get("categoryName"),
                "upcoming_fixtures": t.get("upcomingFixtures", 0),
                "future_fixtures": t.get("futureFixtures", 0),
                "live_fixtures": t.get("liveFixtures", 0),
            })

        return json.dumps({
            "sport": SPORT_IDS.get(sport_id, sport),
            "total_tournaments": len(simplified),
            "tournaments": simplified,
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 2: Get Upcoming Odds ─────────────────────────────────────
@mcp.tool()
async def get_upcoming_odds(
    tournament_ids: str,
    bookmaker: str = "pinnacle",
    odds_format: str = "decimal",
) -> str:
    """
    Get upcoming fixtures and betting odds for specific tournaments.

    Returns matches with their moneyline odds (home/draw/away) and
    over/under lines from the specified bookmaker.

    Args:
        tournament_ids: Comma-separated tournament IDs (e.g., "17,8").
                       Use get_tournaments to find IDs.
        bookmaker: Bookmaker slug (default: "pinnacle"). Other examples:
                   "bet365", "draftkings", "fanduel", "betmgm".
        odds_format: "decimal" (e.g., 2.50) or "american" (e.g., +150).
                     Default: "decimal".
    """
    client = await _get_client()
    try:
        ids = [int(x.strip()) for x in tournament_ids.split(",")]
        fixtures = await client.get_odds(ids, bookmaker, odds_format)

        if not fixtures:
            return json.dumps({
                "message": f"No upcoming fixtures found for tournaments: {tournament_ids}"
            })

        summaries = extract_odds_summary(fixtures)

        return json.dumps({
            "tournament_ids": ids,
            "bookmaker": bookmaker,
            "odds_format": odds_format,
            "total_fixtures": len(summaries),
            "fixtures": summaries,
        }, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 3: Compare Odds / Analyze ─────────────────────────────────
@mcp.tool()
async def compare_odds(
    tournament_ids: str,
    bookmaker: str = "pinnacle",
) -> str:
    """
    Analyze odds for upcoming matches with implied probabilities and
    bookmaker margins.

    Provides deeper analysis than get_upcoming_odds: calculates implied
    win probabilities, bookmaker overround (margin), and flags matches
    with the tightest lines.

    Args:
        tournament_ids: Comma-separated tournament IDs (e.g., "17,8").
        bookmaker: Bookmaker slug (default: "pinnacle").
    """
    client = await _get_client()
    try:
        ids = [int(x.strip()) for x in tournament_ids.split(",")]
        fixtures = await client.get_odds(ids, bookmaker, "decimal")

        if not fixtures:
            return json.dumps({
                "message": f"No fixtures found for tournaments: {tournament_ids}"
            })

        summaries = extract_odds_summary(fixtures)
        analyzed = calculate_implied_probabilities(summaries)

        return json.dumps({
            "tournament_ids": ids,
            "bookmaker": bookmaker,
            "total_fixtures": len(analyzed),
            "fixtures": analyzed,
        }, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 4: Find Value Bets ───────────────────────────────────────
@mcp.tool()
async def detect_value_bets(
    tournament_ids: str,
    bookmaker: str = "pinnacle",
    max_margin: float = 5.0,
) -> str:
    """
    Detect potential value betting opportunities.

    Finds matches where the bookmaker margin is unusually low (sharp lines),
    suggesting odds closer to true probabilities. Lower margins mean
    better value for bettors.

    Args:
        tournament_ids: Comma-separated tournament IDs (e.g., "17,8").
        bookmaker: Bookmaker slug (default: "pinnacle").
        max_margin: Maximum bookmaker margin % to flag as value (default: 5.0).
                    Lower = stricter filter, higher = more results.
    """
    client = await _get_client()
    try:
        ids = [int(x.strip()) for x in tournament_ids.split(",")]
        fixtures = await client.get_odds(ids, bookmaker, "decimal")

        if not fixtures:
            return json.dumps({
                "message": f"No fixtures found for tournaments: {tournament_ids}"
            })

        summaries = extract_odds_summary(fixtures)
        analyzed = calculate_implied_probabilities(summaries)
        value_bets = find_value_bets(analyzed, margin_threshold=max_margin)

        if not value_bets:
            return json.dumps({
                "message": f"No value bets found with margin under {max_margin}%",
                "tip": "Try increasing max_margin or checking different tournaments.",
            })

        return json.dumps({
            "tournament_ids": ids,
            "bookmaker": bookmaker,
            "max_margin_filter": max_margin,
            "value_bets_found": len(value_bets),
            "value_bets": value_bets,
        }, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 5: Line Movement ─────────────────────────────────────────
@mcp.tool()
async def get_line_movement(
    fixture_id: str,
    bookmakers: str = "pinnacle",
) -> str:
    """
    Track how odds have changed over time for a specific fixture.

    Shows opening odds, current odds, high/low, direction of movement,
    and insights about where the money is flowing.

    Args:
        fixture_id: The fixture ID (e.g., "id1000001764618978").
                    Get this from get_upcoming_odds results.
        bookmakers: Comma-separated bookmaker slugs, max 3 (default: "pinnacle").
    """
    client = await _get_client()
    try:
        historical = await client.get_historical_odds(fixture_id, bookmakers)

        if not historical or not historical.get("bookmakers"):
            return json.dumps({
                "message": f"No historical odds found for fixture: {fixture_id}"
            })

        analysis = analyze_line_movement(historical)

        return json.dumps(analysis, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 6: Calculate Probabilities ────────────────────────────────
@mcp.tool()
async def calculate_probabilities(
    home_odds: float,
    draw_odds: float = 0,
    away_odds: float = 0,
    odds_format: str = "decimal",
) -> str:
    """
    Convert betting odds to implied win probabilities.

    Works for both 2-way (no draw) and 3-way markets. Shows implied
    probability for each outcome and the bookmaker's built-in margin.

    Args:
        home_odds: Odds for the home team / favorite.
        draw_odds: Odds for a draw (0 if not applicable, e.g., basketball).
        away_odds: Odds for the away team / underdog.
        odds_format: "decimal" (e.g., 2.50) or "american" (e.g., +150).
    """
    from analyzers import decimal_to_implied_prob, american_to_implied_prob, decimal_to_american

    try:
        results = {}
        total = 0.0

        odds_list = [
            ("home", home_odds),
            ("draw", draw_odds),
            ("away", away_odds),
        ]

        for label, odds in odds_list:
            if odds == 0:
                continue

            if odds_format.lower() == "american":
                prob = american_to_implied_prob(odds)
                display_odds = odds
            else:
                prob = decimal_to_implied_prob(odds)
                display_odds = odds

            results[label] = {
                "odds": display_odds,
                "implied_probability_pct": prob,
            }
            total += prob

        overround = round(total, 2)
        margin = round(total - 100, 2) if total > 100 else 0

        # Calculate "true" (fair) probabilities by removing margin
        if total > 0:
            for label in results:
                raw = results[label]["implied_probability_pct"]
                results[label]["fair_probability_pct"] = round(raw / total * 100, 2)

        return json.dumps({
            "outcomes": results,
            "total_implied_probability_pct": overround,
            "bookmaker_margin_pct": margin,
            "interpretation": (
                f"The bookmaker has a {margin}% edge built into these odds. "
                f"Fair probabilities (margin removed) are shown as 'fair_probability_pct'."
                if margin > 0
                else "These odds appear to have no built-in margin (exchange/sharp line)."
            ),
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 7: Account Info ──────────────────────────────────────────
@mcp.tool()
async def get_account_info() -> str:
    """
    Check your OddsPapi API account status.

    Shows subscription details, available sports, request limits,
    usage count, and bookmaker access.
    """
    client = await _get_client()
    try:
        account = await client.get_account()

        # Simplify output
        subs = account.get("subscriptions", [])
        active_sub = next((s for s in subs if s.get("is_active")), None)

        result = {
            "language": account.get("language_name", "English"),
        }

        if active_sub:
            sport_ids = active_sub.get("sport_ids", [])
            result["subscription"] = {
                "status": "Active",
                "sports": [SPORT_IDS.get(sid, f"Sport {sid}") for sid in sport_ids],
                "bookmakers": list(active_sub.get("bookmakers", {}).keys()),
                "request_limit": active_sub.get("request_limit"),
                "requests_used": active_sub.get("request_count"),
                "websocket_access": bool(active_sub.get("websocket_access")),
            }

        return json.dumps(result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Entry point ─────────────────────────────────────────────────────
if __name__ == "__main__":
    mcp.run(transport="stdio")
