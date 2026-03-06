from heroes import HeroRegistry
from items import ItemRegistry
from match import Match
from cli import render_timelines

import json

ACCOUNT_ID = 1285605078
MATCH_ID = 64378717


def main():
    heroes = HeroRegistry(path="heroes.json")
    heroes.load()
    items = ItemRegistry()

    with open("response.json", "r") as f:
        match = json.load(f)

    match = Match(match, ACCOUNT_ID)
    render_timelines(match.item_events, items)


main()
