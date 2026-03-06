import json
from dataclasses import dataclass
from pathlib import Path
import requests


@dataclass
class HeroDef:
    hero_id: int
    name: str
    raw: dict
    icon_url: str


class HeroRegistry:
    def __init__(self, path: str = "heroes.json") -> None:
        self.heroes: dict[int, HeroDef] = {}
        self.path = Path(path)

    def load(self, force_refresh: bool = False) -> None:
        data = None

        if self.path.exists() and not force_refresh:
            with open(self.path, "r") as f:
                data = json.load(f)
        else:
            url = "https://assets.deadlock-api.com/v2/heroes"
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            data = r.json()

        for hero in data:
            hero_def = HeroDef(
                hero_id=hero["id"],
                name=hero["name"],
                raw=hero,
                icon_url=hero.get("images", {}).get("icon_hero_card", ""),
            )
            self.heroes[hero_def.hero_id] = hero_def

    def get(self, hero_id: int) -> HeroDef | None:
        return self.heroes.get(hero_id)
