# app/build.py
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import streamlit as st

from match import Match


# ---------- Build path (paid items only) ----------


@dataclass(frozen=True)
class SlotChoice:
    name: str
    pct: float
    count: int
    img: str


def _paid_item_seq(match: Match, item_registry) -> list:
    """Return list[ItemDef] of paid items in buy order."""
    seq = []
    for ev in match.item_events:
        it = item_registry.get(ev.item_id)
        if it and it.cost > 0:
            seq.append(it)
    return seq


def max_paid_len(matches: list[Match], item_registry) -> int:
    best = 0
    for m in matches:
        n = 0
        for ev in m.item_events:
            it = item_registry.get(ev.item_id)
            if it and it.cost > 0:
                n += 1
        best = max(best, n)
    return best


def compute_conditional_build_path(
    matches: list[Match],
    item_registry,
    *,
    slots: int = 6,
    alts: int = 2,
) -> tuple[list[SlotChoice], list[list[SlotChoice]], int]:
    seqs = [_paid_item_seq(m, item_registry) for m in matches]
    seqs = [s for s in seqs if s]
    nseq = len(seqs)

    mainline: list[SlotChoice] = []
    alternatives: list[list[SlotChoice]] = []
    prefix: list[str] = []

    for k in range(slots):
        eligible = []
        for seq in seqs:
            if len(seq) <= k:
                continue
            if all(
                j < len(seq) and seq[j].name == prefix[j] for j in range(len(prefix))
            ):
                eligible.append(seq)

        if not eligible:
            break

        counts = Counter(seq[k].name for seq in eligible)
        total = sum(counts.values())
        ranked = counts.most_common(alts + 1)

        def img_for(name: str) -> str:
            for seq in eligible:
                for it in seq:
                    if it.name == name:
                        return it.icon_url or ""
            return ""

        top_name, top_count = ranked[0]
        mainline.append(
            SlotChoice(
                name=top_name,
                pct=top_count / total if total else 0.0,
                count=top_count,
                img=img_for(top_name),
            )
        )
        prefix.append(top_name)

        alt_list: list[SlotChoice] = []
        for name, c in ranked[1:]:
            alt_list.append(
                SlotChoice(
                    name=name,
                    pct=c / total if total else 0.0,
                    count=c,
                    img=img_for(name),
                )
            )
        alternatives.append(alt_list)

    return mainline, alternatives, nseq


def compute_unconditional_build_path(
    matches: list[Match],
    item_registry,
    *,
    slots: int = 6,
    alts: int = 2,
) -> tuple[list[SlotChoice], list[list[SlotChoice]], int]:
    seqs = [_paid_item_seq(m, item_registry) for m in matches]
    seqs = [s for s in seqs if s]
    nseq = len(seqs)

    mainline: list[SlotChoice] = []
    alternatives: list[list[SlotChoice]] = []

    for k in range(slots):
        eligible = [seq for seq in seqs if len(seq) > k]
        if not eligible:
            break

        counts = Counter(seq[k].name for seq in eligible)
        total = sum(counts.values())
        ranked = counts.most_common(alts + 1)

        def img_for(name: str) -> str:
            for seq in eligible:
                for it in seq:
                    if it.name == name:
                        return it.icon_url or ""
            return ""

        top_name, top_count = ranked[0]
        mainline.append(
            SlotChoice(
                name=top_name,
                pct=top_count / total if total else 0.0,
                count=top_count,
                img=img_for(top_name),
            )
        )

        alt_list: list[SlotChoice] = []
        for name, c in ranked[1:]:
            alt_list.append(
                SlotChoice(
                    name=name,
                    pct=c / total if total else 0.0,
                    count=c,
                    img=img_for(name),
                )
            )
        alternatives.append(alt_list)

    return mainline, alternatives, nseq


def render_build_path(
    mainline: list[SlotChoice],
    alternatives: list[list[SlotChoice]],
    *,
    nseq: int,
    cards_per_row: int = 6,
    caption: str | None = None,
) -> None:
    if not mainline:
        st.info("No paid item sequences found for these filters.")
        return

    if caption:
        st.caption(caption)
    else:
        st.caption(
            f"Based on {nseq} matches with at least 1 paid item. Percentages are conditional on previous picks."
        )

    for start in range(0, len(mainline), cards_per_row):
        end = min(len(mainline), start + cards_per_row)
        cols = st.columns(end - start)

        for idx, col in enumerate(cols, start=start):
            pick = mainline[idx]
            with col:
                st.markdown(f"### Item {idx+1}")

                img = (pick.img or "").strip()
                if img:
                    st.image(img, width=64)
                else:
                    st.write("🧩")

                st.markdown(f"**{pick.pct*100:.2f}%**")
                st.caption(f"{pick.count}/{nseq}")

                for alt in alternatives[idx]:
                    st.markdown("**OR**")
                    aimg = (alt.img or "").strip()
                    if aimg:
                        st.image(aimg, width=64)
                    else:
                        st.write("🧩")
                    st.markdown(f"{alt.pct*100:.2f}%")
                    st.caption(f"{alt.count}/{nseq}")


# ---------- Completed builds: exact sets ----------


@dataclass(frozen=True)
class BuildSummary:
    key: frozenset[int]
    count: int
    match_pct: float
    items: list  # list[ItemDef]


def final_build_item_ids(match: Match, item_registry) -> frozenset[int]:
    owned: set[int] = set()
    for ev in match.item_events:
        it = item_registry.get(ev.item_id)
        if not it or it.cost == 0:
            continue
        if ev.sold_time_s:
            owned.discard(ev.item_id)
        else:
            owned.add(ev.item_id)
    return frozenset(owned)


def compute_completed_builds(matches: list[Match], item_registry) -> list[BuildSummary]:
    builds = [final_build_item_ids(m, item_registry) for m in matches]
    builds = [b for b in builds if b]
    n = len(builds)
    counts = Counter(builds)

    out: list[BuildSummary] = []
    for key, c in counts.most_common():
        item_defs = []
        for item_id in key:
            it = item_registry.get(item_id)
            if it:
                item_defs.append(it)
        item_defs.sort(key=lambda x: x.name.lower())

        out.append(
            BuildSummary(
                key=key,
                count=c,
                match_pct=(c / n) if n else 0.0,
                items=item_defs,
            )
        )
    return out


def render_completed_build_sets(matches: list[Match], item_registry):
    st.subheader("Completed builds (exact final sets)")

    builds = compute_completed_builds(matches, item_registry)
    if not builds:
        st.info("No completed builds found.")
        return

    top_k = st.slider("Top builds to show", 3, 30, 10, key="top_builds_k")
    per_row = st.slider("Icons per row", 4, 12, 8, key="build_icons_row")

    for i, b in enumerate(builds[:top_k], start=1):
        st.markdown(f"### #{i} — {b.count} matches ({b.match_pct*100:.1f}%)")

        items = b.items
        for start in range(0, len(items), per_row):
            row = items[start : start + per_row]
            cols = st.columns(per_row)
            for col, it in zip(cols, row):
                with col:
                    img = (it.icon_url or "").strip()
                    if img:
                        st.image(img, width=56)
                    else:
                        st.write("🧩")
                    st.caption(it.name)
            for col in cols[len(row) :]:
                with col:
                    st.write("")


# ---------- Completed builds: core + swaps ----------


@dataclass(frozen=True)
class FlexChoice:
    name: str
    pct: float
    count: int
    img: str


def _final_paid_build_names(match: Match, item_registry) -> set[str]:
    owned: set[int] = set()
    for ev in match.item_events:
        it = item_registry.get(ev.item_id)
        if not it or it.cost == 0:
            continue
        if ev.sold_time_s:
            owned.discard(ev.item_id)
        else:
            owned.add(ev.item_id)

    out = set()
    for iid in owned:
        it = item_registry.get(iid)
        if it:
            out.add(it.name)
    return out


def analyze_core_and_flex(matches: list[Match], item_registry, core_pct: float = 0.85):
    builds = [_final_paid_build_names(m, item_registry) for m in matches]
    builds = [b for b in builds if b]
    n = len(builds)
    if n == 0:
        return set(), [], 0

    appear = Counter()
    for b in builds:
        appear.update(b)

    threshold = max(1, int(core_pct * n))
    core = {name for name, c in appear.items() if c >= threshold}

    flex_items = [(name, c) for name, c in appear.items() if name not in core]
    flex_items.sort(key=lambda x: (-x[1], x[0].lower()))

    def icon_for(name: str) -> str:
        for m in matches:
            for ev in m.item_events:
                it = item_registry.get(ev.item_id)
                if it and it.name == name:
                    return it.icon_url or ""
        return ""

    flex = [
        FlexChoice(name=n_, pct=c / n, count=c, img=icon_for(n_))
        for n_, c in flex_items
    ]
    return core, flex, n


def render_completed_core_swaps(matches: list[Match], item_registry):
    st.subheader("Completed builds — core + swaps")

    core_pct = st.slider("Core threshold (%)", 50, 100, 85, key="core_pct") / 100.0
    top_flex = st.slider("Flex items to show", 5, 40, 15, key="top_flex")

    core, flex, n = analyze_core_and_flex(matches, item_registry, core_pct=core_pct)
    if n == 0:
        st.info("No completed builds found.")
        return

    st.caption(f"Based on {n} matches with at least 1 paid item at end.")

    st.markdown("### Core (almost always)")
    if not core:
        st.write("None at this threshold.")
    else:
        core_list = sorted(core, key=str.lower)
        per_row = 10
        for i in range(0, len(core_list), per_row):
            row = core_list[i : i + per_row]
            cols = st.columns(per_row)
            for col, name in zip(cols, row):
                with col:
                    img = ""
                    for m in matches:
                        for ev in m.item_events:
                            it = item_registry.get(ev.item_id)
                            if it and it.name == name:
                                img = it.icon_url or ""
                                break
                        if img:
                            break
                    if img.strip():
                        st.image(img, width=56)
                    else:
                        st.write("🧩")
                    st.caption(name)
            for col in cols[len(row) :]:
                with col:
                    st.write("")

    st.markdown("### Flex (swapped out)")
    if not flex:
        st.write("No flex items at this threshold.")
        return

    for fc in flex[:top_flex]:
        left, right = st.columns([1, 6])
        with left:
            if (fc.img or "").strip():
                st.image(fc.img, width=56)
            else:
                st.write("🧩")
        with right:
            st.markdown(f"**{fc.name}** — {fc.pct*100:.1f}% ({fc.count}/{n})")


# ----- Ability upgrades (cost == 0) -----


def _ability_seq(match: Match, item_registry) -> list:
    """Return list[ItemDef] of ability upgrades (cost==0) in order."""
    seq = []
    for ev in match.item_events:
        it = item_registry.get(ev.item_id)
        if it and it.cost == 0:
            seq.append(it)
    return seq


def max_ability_len(matches: list[Match], item_registry) -> int:
    best = 0
    for m in matches:
        n = 0
        for ev in m.item_events:
            it = item_registry.get(ev.item_id)
            if it and it.cost == 0:
                n += 1
        best = max(best, n)
    return best


def compute_conditional_ability_path(
    matches: list[Match],
    item_registry,
    *,
    slots: int = 10,
    alts: int = 2,
) -> tuple[list[SlotChoice], list[list[SlotChoice]], int]:
    """
    Conditional prefix path but for ability upgrades (cost==0).
    """
    seqs = [_ability_seq(m, item_registry) for m in matches]
    seqs = [s for s in seqs if s]
    nseq = len(seqs)

    mainline: list[SlotChoice] = []
    alternatives: list[list[SlotChoice]] = []
    prefix: list[str] = []

    for k in range(slots):
        eligible = []
        for seq in seqs:
            if len(seq) <= k:
                continue
            if all(
                j < len(seq) and seq[j].name == prefix[j] for j in range(len(prefix))
            ):
                eligible.append(seq)

        if not eligible:
            break

        counts = Counter(seq[k].name for seq in eligible)
        total = sum(counts.values())
        ranked = counts.most_common(alts + 1)

        def img_for(name: str) -> str:
            for seq in eligible:
                for it in seq:
                    if it.name == name:
                        return it.icon_url or ""
            return ""

        top_name, top_count = ranked[0]
        mainline.append(
            SlotChoice(
                name=top_name,
                pct=top_count / total if total else 0.0,
                count=top_count,
                img=img_for(top_name),
            )
        )
        prefix.append(top_name)

        alt_list: list[SlotChoice] = []
        for name, c in ranked[1:]:
            alt_list.append(
                SlotChoice(
                    name=name,
                    pct=c / total if total else 0.0,
                    count=c,
                    img=img_for(name),
                )
            )
        alternatives.append(alt_list)

    return mainline, alternatives, nseq


def render_ability_frequency(
    matches: list[Match], item_registry, top_n: int = 25
) -> None:
    """
    Simple overall frequency table for ability upgrades (cost==0).
    """
    from rich.table import (
        Table,
    )  # optional; but since we're in Streamlit, use st.table-like

    # We'll use Streamlit directly:
    counts = Counter()
    appears = Counter()

    for m in matches:
        seen = set()
        for ev in m.item_events:
            it = item_registry.get(ev.item_id)
            if not it or it.cost != 0:
                continue
            counts[it.name] += 1
            seen.add(it.name)
        for name in seen:
            appears[name] += 1

    rows = []
    n = len(matches)
    for name, total in counts.most_common(top_n):
        rows.append(
            {
                "ability_upgrade": name,
                "matches": f"{appears[name]}/{n}",
                "match_pct": round((appears[name] / n) * 100, 1) if n else 0.0,
                "total_upgrades": total,
                "avg_per_match": round(total / n, 2) if n else 0.0,
            }
        )

    if not rows:
        st.info("No ability upgrades found.")
    else:
        st.dataframe(rows, use_container_width=True)
