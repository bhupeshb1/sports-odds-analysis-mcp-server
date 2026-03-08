"""
Sports Odds Analyzers — Transform raw odds data into actionable insights.

Provides odds summarization, implied probability calculation,
value bet detection, and line movement analysis.
"""

from datetime import datetime
from dateutil import parser as date_parser


# ── Odds Conversion Helpers ────────────────────────────────────────

def decimal_to_implied_prob(decimal_odds: float) -> float:
    """Convert decimal odds to implied probability (0-100%)."""
    if decimal_odds <= 0:
        return 0.0
    return round(100.0 / decimal_odds, 2)


def american_to_implied_prob(american_odds: float) -> float:
    """Convert American odds to implied probability (0-100%)."""
    if american_odds > 0:
        return round(100.0 / (american_odds + 100) * 100, 2)
    elif american_odds < 0:
        return round(abs(american_odds) / (abs(american_odds) + 100) * 100, 2)
    return 0.0


def decimal_to_american(decimal_odds: float) -> str:
    """Convert decimal odds to American format string."""
    if decimal_odds >= 2.0:
        return f"+{round((decimal_odds - 1) * 100)}"
    elif decimal_odds > 1.0:
        return f"-{round(100 / (decimal_odds - 1))}"
    return "N/A"


# ── Odds Extraction ───────────────────────────────────────────────

def extract_odds_summary(fixtures: list[dict]) -> list[dict]:
    """
    Flatten the nested OddsPapi fixture/odds structure into a readable
    list of match summaries with key odds.

    Args:
        fixtures: Raw fixture list from the odds-by-tournaments endpoint.

    Returns:
        List of simplified match dicts with odds info.
    """
    summaries = []

    for fix in fixtures:
        start_time = fix.get("startTime", "")
        try:
            dt = date_parser.parse(start_time)
            display_time = dt.strftime("%b %d, %Y %I:%M %p UTC")
        except (ValueError, TypeError):
            display_time = start_time

        match_info = {
            "fixture_id": fix.get("fixtureId", ""),
            "home": fix.get("participant1Name", f"Team {fix.get('participant1Id', '?')}"),
            "away": fix.get("participant2Name", f"Team {fix.get('participant2Id', '?')}"),
            "start_time": display_time,
            "sport_id": fix.get("sportId"),
            "tournament_id": fix.get("tournamentId"),
            "odds": {},
        }

        # Extract odds from the first bookmaker
        bookmaker_odds = fix.get("bookmakerOdds", {})
        for bookie_name, bookie_data in bookmaker_odds.items():
            if not isinstance(bookie_data, dict):
                continue
            markets = bookie_data.get("markets", {})
            match_info["bookmaker"] = bookie_name

            # Market 101 = Match Result (1X2 / Moneyline)
            market_101 = markets.get("101", {})
            outcomes_101 = market_101.get("outcomes", {})
            for oid, odata in outcomes_101.items():
                players = odata.get("players", {})
                player0 = players.get("0", {})
                price = player0.get("price")
                if price is not None:
                    label = {"101": "home_win", "102": "draw", "103": "away_win"}.get(oid, oid)
                    match_info["odds"][label] = price

            # Market 104 = Over/Under
            market_104 = markets.get("104", {})
            outcomes_104 = market_104.get("outcomes", {})
            for oid, odata in outcomes_104.items():
                players = odata.get("players", {})
                player0 = players.get("0", {})
                price = player0.get("price")
                if price is not None:
                    label = {"104": "over", "105": "under"}.get(oid, oid)
                    match_info["odds"][label] = price

            break  # Only process first bookmaker

        summaries.append(match_info)

    return summaries


def calculate_implied_probabilities(odds_summary: list[dict]) -> list[dict]:
    """
    Add implied probability percentages to each match's odds.

    Args:
        odds_summary: Output from extract_odds_summary().

    Returns:
        Same list with added 'implied_probabilities' dict per match.
    """
    for match in odds_summary:
        probs = {}
        for label, price in match.get("odds", {}).items():
            if isinstance(price, (int, float)) and price > 0:
                probs[label] = decimal_to_implied_prob(price)
        match["implied_probabilities"] = probs

        # Calculate overround (total implied prob — measures bookmaker margin)
        moneyline_keys = ["home_win", "draw", "away_win"]
        ml_probs = [probs.get(k, 0) for k in moneyline_keys if k in probs]
        if ml_probs:
            overround = sum(ml_probs)
            match["overround_pct"] = round(overround, 2)
            match["bookmaker_margin_pct"] = round(overround - 100, 2) if overround > 100 else 0

    return odds_summary


def find_value_bets(odds_summary: list[dict], margin_threshold: float = 5.0) -> list[dict]:
    """
    Identify potential value bets — matches where the bookmaker margin
    is unusually low or where implied probability suggests a potential edge.

    A lower bookmaker margin means odds are "sharper" (closer to true
    probabilities), which is where value often lives.

    Args:
        odds_summary: Output from calculate_implied_probabilities().
        margin_threshold: Maximum bookmaker margin % to flag as value (default: 5.0).

    Returns:
        List of matches with low margins and their analysis.
    """
    value_bets = []

    for match in odds_summary:
        margin = match.get("bookmaker_margin_pct", 999)
        if margin <= margin_threshold and match.get("odds"):
            # Find the highest odds (biggest underdog) — most potential value
            odds = match.get("odds", {})
            probs = match.get("implied_probabilities", {})

            best_value_label = max(odds, key=lambda k: odds[k]) if odds else None
            entry = {
                "fixture_id": match["fixture_id"],
                "match": f"{match['home']} vs {match['away']}",
                "start_time": match["start_time"],
                "bookmaker": match.get("bookmaker", "unknown"),
                "bookmaker_margin_pct": margin,
                "odds": odds,
                "implied_probabilities": probs,
            }
            if best_value_label:
                entry["highest_odds_outcome"] = best_value_label
                entry["highest_odds_price"] = odds[best_value_label]
                entry["highest_odds_implied_pct"] = probs.get(best_value_label, 0)

            value_bets.append(entry)

    # Sort by lowest margin (best value first)
    value_bets.sort(key=lambda x: x["bookmaker_margin_pct"])
    return value_bets


def analyze_line_movement(historical_data: dict) -> dict:
    """
    Analyze historical odds data to summarize line movements.

    Args:
        historical_data: Raw response from the historical-odds endpoint.

    Returns:
        Dict summarizing how each outcome's odds moved over time.
    """
    fixture_id = historical_data.get("fixtureId", "")
    bookmakers_data = historical_data.get("bookmakers", {})

    analysis = {
        "fixture_id": fixture_id,
        "bookmakers": {},
    }

    for bookie_name, bookie in bookmakers_data.items():
        bookie_analysis = {}
        markets = bookie.get("markets", {})

        for market_id, market_data in markets.items():
            market_name = {"101": "Match Result", "104": "Over/Under"}.get(market_id, f"Market {market_id}")
            outcomes = market_data.get("outcomes", {})
            market_movements = {}

            for outcome_id, outcome_data in outcomes.items():
                outcome_label = {
                    "101": "Home", "102": "Draw", "103": "Away",
                    "104": "Over", "105": "Under",
                }.get(outcome_id, f"Outcome {outcome_id}")

                players = outcome_data.get("players", {})
                player0 = players.get("0", [])

                if not isinstance(player0, list) or not player0:
                    continue

                # Sort by time (oldest first)
                entries = sorted(player0, key=lambda e: e.get("createdAt", ""))

                prices = [e["price"] for e in entries if "price" in e]
                if not prices:
                    continue

                opening = prices[0]
                current = prices[-1]
                high = max(prices)
                low = min(prices)

                movement = {
                    "opening_odds": opening,
                    "current_odds": current,
                    "high": high,
                    "low": low,
                    "num_changes": len(prices),
                    "direction": (
                        "SHORTENED" if current < opening
                        else "DRIFTED" if current > opening
                        else "UNCHANGED"
                    ),
                    "change_pct": round((current - opening) / opening * 100, 2) if opening else 0,
                }
                market_movements[outcome_label] = movement

            if market_movements:
                bookie_analysis[market_name] = market_movements

        if bookie_analysis:
            analysis["bookmakers"][bookie_name] = bookie_analysis

    # Summary insight
    insights = []
    for bookie, markets in analysis["bookmakers"].items():
        for market, outcomes in markets.items():
            for outcome, movement in outcomes.items():
                if movement["direction"] == "SHORTENED":
                    insights.append(
                        f"{outcome} odds shortened from {movement['opening_odds']} → "
                        f"{movement['current_odds']} ({bookie}, {market}) — "
                        f"money coming in on this outcome"
                    )
                elif movement["direction"] == "DRIFTED":
                    insights.append(
                        f"{outcome} odds drifted from {movement['opening_odds']} → "
                        f"{movement['current_odds']} ({bookie}, {market}) — "
                        f"less confidence in this outcome"
                    )

    analysis["insights"] = insights
    return analysis
