# app/data.py  (Streamlit 1.16)
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import streamlit as st

from api import DeadlockAPI
from caching import check_cache
from heroes import HeroRegistry
from items import ItemRegistry
from match import Match


def filter_match_ids(
    match_history: list[dict],
    hero_id: int,
    days: int = 30,
    limit: int | None = None,
) -> list[int]:
    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

    rows = [
        m
        for m in match_history
        if int(m.get("hero_id") or -1) == hero_id
        and int(m.get("start_time") or 0) >= cutoff_ts
    ]
    rows.sort(key=lambda m: int(m.get("start_time") or 0), reverse=True)

    if limit is not None:
        rows = rows[:limit]

    return [int(m["match_id"]) for m in rows]


def hero_options(heroes: HeroRegistry) -> list[tuple[int, str]]:
    opts = [(hid, h.name) for hid, h in heroes.heroes.items()]
    opts.sort(key=lambda x: x[1].lower())
    return opts


@st.experimental_singleton
def load_resources():
    heroes = HeroRegistry(path="heroes_cache/heroes.json")
    heroes.load()

    items = ItemRegistry()
    if hasattr(items, "load"):
        items.load()

    api = DeadlockAPI()
    return api, heroes, items


@st.experimental_memo
def load_matches(account_id: int, hero_id: int, days: int, limit: int) -> list[Match]:
    api, _, _ = load_resources()
    history = api.get_match_history(account_id)

    match_ids = filter_match_ids(history, hero_id=hero_id, days=days, limit=limit)
    metas = check_cache(api, match_ids)  # list[dict] metadata in requested order
    return [Match(meta, account_id=account_id) for meta in metas]
