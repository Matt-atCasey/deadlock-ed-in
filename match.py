from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class ItemEvent:
    item_id: int
    game_time_s: int
    upgrade_id: int = 0
    sold_time_s: int = 0
    flags: int = 0
    imbued_ability_id: int = 0


from dataclasses import dataclass


@dataclass(frozen=True)
class Player:
    account_id: int
    player_slot: int | None = None
    team: int | None = None
    hero_id: int | None = None
    assigned_lane: int | None = None
    kills: int = 0
    deaths: int = 0
    assists: int = 0
    net_worth: int = 0
    item_events: tuple[ItemEvent, ...] = field(default_factory=tuple)


class Match:
    def __init__(self, match_json: dict, account_id: int) -> None:
        self.match_json = match_json
        self.account_id = account_id
        self.match_id = int(match_json.get("match_id", 0))
        self.start_time = self._parse_time(self.match_json.get("start_time"))
        self.player = self._extract_player()
        self.item_events = self.player.item_events if self.player else tuple()

    def _parse_time(self, time_str: str) -> datetime | None:
        try:
            return datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            return None

    def _extract_player(self) -> Player | None:
        for p in self.match_json.get("players", []) or []:
            if int(p.get("account_id") or 0) != self.account_id:
                continue

            events = []
            for it in p.get("items", []) or []:
                events.append(
                    ItemEvent(
                        item_id=int(it.get("item_id", 0)),
                        game_time_s=int(it.get("game_time_s", 0)),
                        upgrade_id=int(it.get("upgrade_id", 0)),
                        sold_time_s=int(it.get("sold_time_s", 0)),
                        flags=int(it.get("flags", 0)),
                        imbued_ability_id=int(it.get("imbued_ability_id", 0)),
                    )
                )
            events.sort(key=lambda e: e.game_time_s)

            return Player(
                account_id=self.account_id,
                hero_id=p.get("hero_id"),
                assigned_lane=p.get("assigned_lane"),
                kills=int(p.get("kills") or 0),
                deaths=int(p.get("deaths") or 0),
                assists=int(p.get("assists") or 0),
                net_worth=int(p.get("net_worth") or 0),
                item_events=tuple(events),
            )

        return None
