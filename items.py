import json
from dataclasses import dataclass
from pathlib import Path
import requests


@dataclass(frozen=True)
class ItemDef:
    item_id: int
    name: str
    cost: int
    raw: dict
    icon_url: str
    type: str = ""


class ItemRegistry:
    def __init__(self, cache_dir: str = "item_cache") -> None:
        self.items: dict[int, ItemDef] = {}
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True, parents=True)

    def _cache_path(self, item_id: int) -> Path:
        return self.cache_dir / f"{item_id}.json"

    def _fetch_item_json(self, item_id: int) -> dict:
        print(f"Fetching item {item_id} from API...")
        url = f"https://assets.deadlock-api.com/v2/items/{item_id}"
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching item {item_id}: {e}")
            return {}

    def get(self, item_id: int) -> ItemDef:
        if item_id in self.items:
            return self.items[item_id]

        cache_path = self._cache_path(item_id)
        if cache_path.exists():
            with open(cache_path, "r") as f:
                item_json = json.load(f)
        else:
            item_json = self._fetch_item_json(item_id)
            with open(cache_path, "w") as f:
                json.dump(item_json, f, indent=4)

        item = ItemDef(
            item_id=item_id,
            name=item_json.get("name", "Unknown Item"),
            cost=item_json.get("cost", 0),
            raw=item_json,
            icon_url=item_json.get("shop_image") or item_json.get("image", ""),
            type=item_json.get("type", ""),
        )
        self.items[item_id] = item
        return item
