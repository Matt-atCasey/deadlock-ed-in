from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # repo root (deadlock/)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


import streamlit as st

from app.data import load_resources, load_matches, hero_options
from app.render import (
    max_paid_len,
    compute_conditional_build_path,
    compute_unconditional_build_path,
    render_build_path,
    render_completed_build_sets,
    render_completed_core_swaps,
    max_ability_len,
    compute_conditional_ability_path,
    render_ability_frequency,
)


def main():
    st.set_page_config(page_title="Deadlock Build", layout="wide")

    api, heroes, items = load_resources()
    st.title("Deadlock Build Analysis")

    with st.sidebar:
        st.header("Filters")
        account_id = st.number_input(
            "Account ID", min_value=1, value=1285605078, step=1
        )

        opts = hero_options(heroes)
        default_id = 14
        default_idx = next(
            (i for i, (hid, _) in enumerate(opts) if hid == default_id), 0
        )

        choice = st.selectbox(
            "Hero", opts, index=default_idx, format_func=lambda x: x[1]
        )
        hero_id = int(choice[0])

        days = st.slider("Last N days", 1, 90, 30)
        limit = st.slider("Max matches", 1, 300, 50)

        st.markdown("---")
        st.header("Build Path Settings")
        alts = st.slider("Alternatives per slot", 0, 4, 2)
        cards_per_row = st.slider("Cards per row", 3, 8, 6)
        conditional = st.checkbox("Conditional (coherent build path)", value=True)

    hero_def = heroes.heroes.get(hero_id)
    hero_name = hero_def.name if hero_def else f"Unknown Hero (id={hero_id})"
    st.caption(f"Hero: {hero_name} (id={hero_id})")

    with st.spinner("Loading matches…"):
        matches = load_matches(int(account_id), int(hero_id), int(days), int(limit))

    st.write(f"Matches loaded: **{len(matches)}**")
    st.caption(
        f"Total item events parsed (your player): {sum(len(m.item_events) for m in matches)}"
    )

    # Dynamic slots (based on data)
    max_slots = max(3, min(30, max_paid_len(matches, items)))
    slots = st.slider("Slots", 3, max_slots, min(6, max_slots))

    tab1, tab2, tab3 = st.tabs(["Build Path", "Completed Builds", "Ability Upgrades"])

    with tab1:
        st.caption("Mode: Conditional" if conditional else "Mode: Unconditional")
        if conditional:
            mainline, alt_lists, nseq = compute_conditional_build_path(
                matches, items, slots=int(slots), alts=int(alts)
            )
            render_build_path(
                mainline,
                alt_lists,
                nseq=nseq,
                cards_per_row=int(cards_per_row),
                caption="Percentages are conditional on previous picks.",
            )
        else:
            mainline, alt_lists, nseq = compute_unconditional_build_path(
                matches, items, slots=int(slots), alts=int(alts)
            )
            render_build_path(
                mainline,
                alt_lists,
                nseq=nseq,
                cards_per_row=int(cards_per_row),
                caption="Percentages are unconditional per slot.",
            )

    with tab2:
        view = st.radio(
            "Completed build view",
            ["Core + swaps", "Exact build sets"],
            horizontal=True,
        )
        if view == "Core + swaps":
            render_completed_core_swaps(matches, items)
        else:
            render_completed_build_sets(matches, items)

    with tab3:
        st.subheader("Ability Upgrades")

        # dynamic slots for ability upgrades
        max_aslots = max(3, min(20, max_ability_len(matches, items)))
        ability_slots = st.slider(
            "Ability steps", 3, max_aslots, min(10, max_aslots), key="ability_slots"
        )
        ability_alts = st.slider("Alternatives per step", 0, 4, 2, key="ability_alts")
        ability_cards_per_row = st.slider(
            "Cards per row", 3, 8, 6, key="ability_cards_row"
        )

        st.markdown("#### Most common upgrade order (conditional)")
        amain, aalt, anseq = compute_conditional_ability_path(
            matches, items, slots=int(ability_slots), alts=int(ability_alts)
        )
        render_build_path(
            amain,
            aalt,
            nseq=anseq,
            cards_per_row=int(ability_cards_per_row),
            caption="Percentages are conditional on previous ability upgrade picks.",
        )

        st.markdown("---")
        st.markdown("#### Frequency (overall)")
        render_ability_frequency(matches, items, top_n=25)


if __name__ == "__main__":
    main()
