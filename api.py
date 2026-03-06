import requests
import json
from pathlib import Path


class DeadlockAPI:
    base_url = "https://api.deadlock-api.com"

    def __init__(self, cache_dir: str = "match_cache") -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()

    def get(self, url: str, params: dict = None) -> dict:
        print(f"GET {url}")
        response = self.session.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()

    def get_match_history(
        self, account_id: int, only_stored_history: bool = True
    ) -> dict:
        url = f"{self.base_url}/v1/players/{account_id}/match-history"
        params = {"only_stored_history": "true"} if only_stored_history else {}
        return self.get(url, params=params)

    def get_matches_metadata_bulk(
        self,
        match_ids: list[int],
        include_info: bool = True,
        include_objectives: bool = False,
        include_mid_boss: bool = False,
        include_player_info: bool = True,
        include_player_items: bool = True,
        min_duration_s: int = 900,
        order_by: str = "start_time",
    ) -> list[dict]:

        url = f"{self.base_url}/v1/matches/metadata"
        params = {
            "match_ids": ",".join(map(str, match_ids)),
            "include_info": "true" if include_info else "false",
            "include_objectives": "true" if include_objectives else "false",
            "include_mid_boss": "true" if include_mid_boss else "false",
            "include_player_info": "true" if include_player_info else "false",
            "include_player_items": "true" if include_player_items else "false",
            "min_duration_s": str(min_duration_s),
            "order_by": order_by,
        }
        return self.get(url, params=params)
