"""Smoke test for the Sports Odds MCP server (OddsPapi API)."""
import asyncio
import sys

from odds_api import OddsAPIClient


async def main():
    client = OddsAPIClient()
    try:
        # Test 1: Get tournaments
        print("=== Test 1: get_tournaments(sport_id=10) [Soccer] ===")
        tournaments = await client.get_tournaments(sport_id=10)
        print(f"  Found {len(tournaments)} tournaments")
        for t in tournaments[:5]:
            print(f"  - [{t['tournamentId']}] {t['tournamentName']} ({t.get('categoryName', '')})")
        assert len(tournaments) > 0, "No tournaments returned!"

        # Test 2: Get odds — find a tournament with actual fixtures
        # Pick one with upcoming or future fixtures
        active_t = next(
            (t for t in tournaments if t.get("upcomingFixtures", 0) > 0 or t.get("futureFixtures", 0) > 0),
            tournaments[0],
        )
        tid = active_t["tournamentId"]
        tname = active_t["tournamentName"]
        print(f"\n=== Test 2: get_odds(tournament_ids=[{tid}]) [{tname}] ===")
        fixtures = await client.get_odds([tid])
        print(f"  Found {len(fixtures)} fixtures")
        if fixtures:
            fix = fixtures[0]
            print(f"  First fixture: {fix.get('fixtureId')}")
            print(f"    Start: {fix.get('startTime')}")
            print(f"    Has odds: {fix.get('hasOdds')}")
        else:
            print(f"  (No upcoming fixtures for {tname} right now — that's OK)")

        # Test 3: Get account info
        print("\n=== Test 3: get_account() ===")
        account = await client.get_account()
        subs = account.get("subscriptions", [])
        active = next((s for s in subs if s.get("is_active")), None)
        if active:
            print(f"  Request limit: {active.get('request_limit')}")
            print(f"  Requests used: {active.get('request_count')}")
            print(f"  Sports: {active.get('sport_ids')}")

        print("\n✅ All tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback; traceback.print_exc()
        sys.exit(1)
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
