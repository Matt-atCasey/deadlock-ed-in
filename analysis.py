from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class MatchSummary:
    label: str
    item_counts: Counter


def summarize_match(label: str, item_events, item_registry) -> MatchSummary:
    counts = Counter()
    for ev in item_events:
        item = item_registry.get(ev.item_id)
        if not item or item.cost == 0:
            continue
        counts[item.name] += 1
    return MatchSummary(label=label, item_counts=counts)
