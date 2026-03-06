from dataclasses import dataclass


@dataclass(frozen=True)
class ItemEvent:
    item_id: int
    game_time_s: int
    upgrade_id: int = 0
    sold_time_s: int = 0
    flags: int = 0
    imbued_ability_id: int = 0


class Match:
    def __init__(self, match_json: dict, account_id: int) -> None:
        self.match_json = match_json
        self.account_id = account_id
        self.item_events = self._extract_item_events()

    def _extract_item_events(self) -> list[ItemEvent]:
        match_info = self.match_json.get("match_info", {})
        players = match_info.get("players", []) or []

        for player in players:
            if player.get("account_id") != self.account_id:
                continue

            events: list[ItemEvent] = []
            for it in player.get("items", []) or []:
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
            return sorted(events, key=lambda e: e.game_time_s)

        return []
