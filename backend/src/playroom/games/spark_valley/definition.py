"""Spark Valley as the web server sees it: levels, JSON, what a move did, helpers.

The browser's human is always seat 0; the computer plays every other seat at
the chosen level. The position JSON carries the whole game, plus the map (so the
screen needs no geometry of its own) and the numbers the screen would otherwise
work out: what each town costs you, what fuel costs, who is where.
"""

from __future__ import annotations

from dataclasses import MISSING, fields

from playroom.core.game import GameDefinition, Level
from playroom.games.spark_valley.board import TOWNS, VALLEY, region_of
from playroom.games.spark_valley.clippy import clippy
from playroom.games.spark_valley.players import SKILLS, GridPlayer
from playroom.games.spark_valley.rules import (
    FUEL_KINDS,
    INCOME,
    MARKET_BUYABLE,
    RESUPPLY,
    RULES,
    SLOTS,
    STATIONS,
    State,
    best_pay_day,
    buyable,
    end_towns,
    fuel_price,
    fuel_room,
    is_legal,
    legal_moves,
    new_game,
    play,
    station_capacity,
    towns_of,
    wiring_costs,
)

# Weakest first. The levels are measured with `spark-ladder` (see the README).
LEVELS = [
    Level(key, how, lambda key=key: GridPlayer(SKILLS[key]))
    for key, how in (
        ("chick", "mostly random: forgets fuel, wires anywhere, bids wildly"),
        ("bunny", "often slips; overpays for stations"),
        ("turtle", "still slips a lot; takes whatever fuel is nearest"),
        ("kitty", "values stations badly and sometimes forgets fuel"),
        ("puppy", "mostly sensible, a little careless"),
        ("fox", "values stations well; wires the cheapest towns"),
        ("owl", "likes towns with cheap lines onward"),
        ("lion", "values towns lit highly; outbids the leader; spends spare cash at once"),
        ("dragon", "Lion, tuned by self-play: counts fuel bills, bids a little above worth"),
    )
] + [
    # Not an animal: a neural net trained by playing itself (clippy.py, clippy_train.py).
    Level("clippy", "a neural net that learned the game by playing itself", clippy),
]

_TUPLE_FIELDS = {
    "owners",
    "money",
    "stations",
    "fuel",
    "market",
    "deck",
    "stock",
    "order",
    "done",
    "ring",
    "lit",
}


def _new_game(options: dict) -> State:
    """Options: first_player (any seat), opponents (2 or 3)."""
    players = int(options.get("opponents", 3)) + 1
    if players not in (3, 4):
        raise ValueError("opponents must be 2 or 3")
    first_player = int(options.get("first_player", 0))
    if not 0 <= first_player < players:
        raise ValueError("first_player must be a seat at the table")
    return new_game(players, first_player)


def _to_tuple(value):
    return tuple(_to_tuple(item) for item in value) if isinstance(value, list) else value


def _state_from_json(data: dict) -> State:
    values = {}
    for field in fields(State):
        if field.name not in data:
            if field.default is not MISSING:
                continue
            raise ValueError(f"missing {field.name}")
        raw = data[field.name]
        values[field.name] = _to_tuple(raw) if field.name in _TUPLE_FIELDS else raw
    state = State(**values)
    _check(state)
    return state


def _check(state: State) -> None:
    """Shapes and sizes match the table: a malformed position is a 400, not a crash."""
    players = state.players
    if players not in (3, 4) or not 0 <= state.to_move < players or state.step not in (1, 2):
        raise ValueError("bad players")
    if len(state.owners) != TOWNS or any(
        not 0 <= seat < players for owners in state.owners for seat in owners
    ):
        raise ValueError("towns don't fit the valley")
    per_seat = (state.money, state.stations, state.fuel, state.done, state.lit)
    if any(len(items) != players for items in per_seat) or sorted(state.order) != list(range(players)):
        raise ValueError("seats don't fit the table")
    if any(len(row) != FUEL_KINDS for row in state.fuel) or len(state.stock) != FUEL_KINDS:
        raise ValueError("fuel doesn't fit")
    numbers = [*state.market, *state.deck, *(n for owned in state.stations for n in owned)]
    if any(n not in STATIONS for n in numbers) or any(len(owned) > 3 for owned in state.stations):
        raise ValueError("unknown station")
    if any(m < 0 for m in state.money) or any(s < 0 or s > len(SLOTS[k]) for k, s in enumerate(state.stock)):
        raise ValueError("bad money or fuel")


def _seat_summary(state: State, seat: int) -> dict:
    """What the screen shows for each seat, worked out once here."""
    towns = len(towns_of(state, seat))
    capacity = station_capacity(state.stations[seat])
    lit_now, _ = best_pay_day(state.stations[seat], state.fuel[seat], towns)
    return {
        "towns": towns,
        "capacity": capacity,
        "can_light": lit_now,
        "room": [fuel_room(state, seat, kind) for kind in range(FUEL_KINDS)],
    }


def _state_to_json(state: State) -> dict:
    data = {field.name: getattr(state, field.name) for field in fields(State)}
    over = state.winner is not None
    data |= {
        "seats": [_seat_summary(state, seat) for seat in range(state.players)],
        "prices": [fuel_price(state, kind, 1) for kind in range(FUEL_KINDS)],
        "slots": [list(row) for row in SLOTS],
        "buyable": list(buyable(state)),
        "buyable_count": MARKET_BUYABLE[state.step],
        "wiring": {str(t): c for t, c in wiring_costs(state, 0).items()} if state.phase == "wiring" else {},
        "end_towns": end_towns(state),
        "resupply": list(RESUPPLY[state.players][state.step]),
        "valley": VALLEY_JSON,
        "is_over": over,
        "legal_moves": legal_moves(state),
    }
    return _to_lists(data)


# The map, for the screen: sent with every position so the browser never hard-codes it.
VALLEY_JSON = {
    "names": list(VALLEY.names),
    "xy": [list(point) for point in VALLEY.xy],
    "lines": [list(line) for line in VALLEY.lines],
    "regions": [region_of(t) for t in range(TOWNS)],
}


def _to_lists(value):
    if isinstance(value, (tuple, list)):
        return [_to_lists(item) for item in value]
    if isinstance(value, dict):
        return {key: _to_lists(item) for key, item in value.items()}
    return value


def _move_from_json(data) -> tuple:
    if not isinstance(data, list) or not data or not isinstance(data[0], str):
        raise ValueError("a move is a list starting with its name")
    return tuple(data)


def _describe_move(state: State, move: tuple) -> dict:
    after, happened = play(state, move)
    return {"state": _state_to_json(after), **_to_lists(happened)}


def _helpers(state: State) -> dict:
    """For the human (seat 0): which station is the best buy, and what a station adds."""
    judge = GridPlayer(SKILLS["dragon"], seed=0)
    worth = {
        str(number): round(judge.station_worth(state, 0, number) - number)
        for number in buyable(state)
        if number <= state.money[0]
    }
    best = max(worth, key=lambda key: worth[key]) if worth else None
    return {
        "station_net": worth,
        "best_station": int(best) if best is not None else None,
        "income": list(INCOME),
    }


GAME = GameDefinition(
    key="spark",
    title="Spark Valley",
    rules=RULES,
    levels=LEVELS,
    new_game=_new_game,
    state_from_json=_state_from_json,
    state_to_json=_state_to_json,
    move_from_json=_move_from_json,
    move_to_json=_to_lists,
    describe_move=_describe_move,
    helpers=_helpers,
    hint_player=lambda: GridPlayer(SKILLS["dragon"], seed=0),
    opening_plies=0,
    is_legal=is_legal,
)
