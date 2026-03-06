from dataclasses import dataclass
from rich.console import Console
from rich.table import Table
from rich.text import Text


@dataclass(frozen=True)
class TLChip:
    t: int
    kind: str
    label: str


def mmss(t: int) -> str:
    return f"{t//60}:{t%60:02d}"


def _short(label: str, max_len: int = 14) -> str:
    return label if len(label) <= max_len else label[: max_len - 1] + "…"


def chip_line(c: TLChip) -> Text:
    if c.kind == "buy":
        return Text(f"+ {_short(c.label)}", style="green")
    if c.kind == "sell":
        return Text(f"- {_short(c.label)}", style="red")
    return Text(f"* {_short(c.label)}", style="cyan")


def render_timelines(
    item_events, item_registry, title="Timeline", bucket_minutes: int = 5
) -> None:
    console = Console()
    bucket_s = bucket_minutes * 60

    item_chips: list[TLChip] = []
    ability_chips: list[TLChip] = []

    for ev in item_events:
        item = item_registry.get(ev.item_id)
        if not item:
            item_chips.append(TLChip(ev.game_time_s, "buy", f"Unknown({ev.item_id})"))
            continue

        if item.cost == 0:
            ability_chips.append(TLChip(ev.game_time_s, "ability", item.name))
            continue

        item_chips.append(TLChip(ev.game_time_s, "buy", item.name))
        if ev.sold_time_s:
            item_chips.append(TLChip(ev.sold_time_s, "sell", item.name))

    item_chips.sort(key=lambda c: c.t)
    ability_chips.sort(key=lambda c: c.t)

    max_t = 0
    if item_chips:
        max_t = max(max_t, item_chips[-1].t)
    if ability_chips:
        max_t = max(max_t, ability_chips[-1].t)

    num_buckets = max(1, (max_t // bucket_s) + 1)

    item_buckets: list[list[TLChip]] = [[] for _ in range(num_buckets)]
    abil_buckets: list[list[TLChip]] = [[] for _ in range(num_buckets)]

    def bidx(t: int) -> int:
        return min(num_buckets - 1, max(0, t // bucket_s))

    for c in item_chips:
        item_buckets[bidx(c.t)].append(c)
    for c in ability_chips:
        abil_buckets[bidx(c.t)].append(c)

    table = Table(title=f"{title} ({bucket_minutes}m buckets)", show_lines=True)

    table.add_column("")

    for i in range(num_buckets):
        start = i * bucket_s
        end = start + bucket_s
        table.add_column(f"{mmss(start)}–{mmss(end)}", overflow="fold")

    def bucket_cell(chips: list[TLChip]) -> Text:
        cell = Text()
        for c in chips:
            cell.append_text(chip_line(c))
            cell.append("  ")
            cell.append(Text(f"{mmss(c.t)}", style="dim"))
            cell.append("\n")
        return cell if chips else Text(" ", style="dim")

    item_row = [Text("Items", style="bold")] + [bucket_cell(b) for b in item_buckets]
    abil_row = [Text("Abilities", style="bold")] + [
        bucket_cell(b) for b in abil_buckets
    ]

    table.add_row(*item_row)
    table.add_row(*abil_row)

    console.print(table)
