from heroes import HeroRegistry
from items import ItemRegistry
from match import Match
from cli import render_timelines
from api import DeadlockAPI
from caching import check_cache

from datetime import datetime, timedelta, timezone
import json

ACCOUNT_ID = 1285605078
MATCH_ID = 64378717


def filter_by_date(match_history: list[dict], days: int = 30) -> list[dict]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    cutoff_ts = int(cutoff.timestamp())

    filtered = [
        m for m in match_history if int(m.get("start_time", 0) or 0) >= cutoff_ts
    ]
    return sorted(
        filtered, key=lambda m: int(m.get("start_time", 0) or 0), reverse=True
    )


def filter_match_history(
    match_history: list[dict], hero_id: int, days: int = 30
) -> list[int]:

    filtered = filter_by_date(match_history, days)
    removed_old = len(match_history) - len(filtered)
    hero_filtered = [m for m in filtered if int(m.get("hero_id") or -1) == hero_id]
    print(
        f"Removed {removed_old} matches older than {days} days; {len(hero_filtered)} matches found for hero_id={hero_id}\n"
    )
    return [int(m.get("match_id")) for m in hero_filtered]


def main():
    heroes = HeroRegistry(path="heroes_cache/heroes.json")
    heroes.load()
    items = ItemRegistry()
    api = DeadlockAPI()
    match_history = api.get_match_history(ACCOUNT_ID)
    filtered_history = filter_match_history(match_history, hero_id=14, days=30)
    matches_metadata = check_cache(api, filtered_history)
    for meta in matches_metadata:
        match = Match(meta, ACCOUNT_ID)
        player = match.player
        start_time = match.start_time.astimezone() if match.start_time else None
        hero_id = player.hero_id if player else -1
        hero_name = heroes.get(hero_id).name if hero_id != -1 else f"Unknown({hero_id})"
        title = f"{hero_name} - K{player.kills} - D{player.deaths} - A{player.assists} -{start_time.strftime('%Y-%m-%d %H:%M:%S UTC')}"
        print(title)

    # render_timelines(match.item_events, items)


main()
