"""Saltwind as the web server sees it: levels, JSON, what a move did, helpers.

The browser's human is always seat 0; the computer plays every other seat at
the chosen level. The position JSON carries everything, hidden cards included
(the screen shows the human only their own), plus the island's shape so the
board can be drawn without knowing any hex maths.
"""

from __future__ import annotations

import random
from dataclasses import MISSING, fields

from playroom.core.game import GameDefinition, Level
from playroom.games.saltwind.board import RESOURCES, SHAPES
from playroom.games.saltwind.players import SKILLS, STYLES, IslandPlayer
from playroom.games.saltwind.rules import (
    CHART_KINDS,
    COSTS,
    RULES,
    Move,
    State,
    bank,
    board,
    is_legal,
    legal_moves,
    longest_trail,
    new_game,
    play,
    points,
    public_points,
    trade_rate,
    village_spots,
)

# Weakest first. Measured 2026-12-09 with `uv run saltwind-ladder --games 600`: each
# level's win share at a table with three of the level below (0.25 = no better;
# 600 games give about +-0.035):
#   bunny 0.34, turtle 0.72, kitty 0.49, puppy 0.38, fox 0.46, owl 0.38,
#   lion 0.27, dragon 0.24 (dragon: 600 games of the A/B in the README).
# Trading with the bank is the biggest single skill (turtle). The rules run out
# at the top: Owl, Lion and Dragon play nearly alike. A stronger Dragon needs
# look-ahead or a learned value of positions, as Pockets has.
LEVELS = [
    Level(key, _how, lambda key=key: IslandPlayer(SKILLS[key]))
    for key, _how in (
        ("chick", "random spots, wastes half its turns, never trades"),
        ("bunny", "poor spots, wastes a third of its turns"),
        ("turtle", "trades with the bank; still wastes turns"),
        ("kitty", "plays its charts"),
        ("puppy", "aims the storm at the leader"),
        ("fox", "trades with other players, carefully"),
        ("owl", "saves for the nearest build; chases the longest trail"),
        ("lion", "best spots, never wastes a turn"),
        ("dragon", "Lion, plus keeps its hand small and makes two offers a turn"),
    )
]


def _styled_player(level: str, style: str) -> IslandPlayer:
    """A level wearing a style: the key "lion:builder" comes here as ("lion", "builder")."""
    if style not in STYLES:
        raise ValueError(f"saltwind has no style {style!r}")
    return IslandPlayer(SKILLS[level], style=STYLES[style])


def _new_game(options: dict) -> State:
    """Options: first_player (any seat), opponents (2 or 3), shape ("wild" or "round")."""
    players = int(options.get("opponents", 3)) + 1
    if players not in (3, 4):
        raise ValueError("opponents must be 2 or 3")
    first_player = int(options.get("first_player", 0))
    if not 0 <= first_player < players:
        raise ValueError("first_player must be a seat at the table")
    shape = options.get("shape", "wild")
    if shape not in SHAPES:
        raise ValueError(f"shape must be one of {SHAPES}")
    return new_game(players, first_player, shape)


# ---------------------------------------------------------------- JSON

_TUPLE_FIELDS = {
    "hexes",
    "harbors",
    "owner",
    "town",
    "trail",
    "hands",
    "charts",
    "fresh",
    "captains",
    "deck",
    "owed",
    "answers",
    "dice",
}


def _to_tuple(value):
    """JSON lists -> nested tuples (positions must be hashable)."""
    return tuple(_to_tuple(item) for item in value) if isinstance(value, list) else value


def _state_from_json(data: dict) -> State:
    """The fields of State, as JSON; derived fields (board, points...) are ignored."""
    values = {}
    for field in fields(State):
        if field.name not in data:
            if field.default is not MISSING:
                continue
            raise ValueError(f"missing {field.name}")
        raw = data[field.name]
        values[field.name] = _to_tuple(raw) if field.name in _TUPLE_FIELDS or field.name == "offer" else raw
    state = State(**values)
    _check(state)
    return state


def _check(state: State) -> None:
    """Shapes and sizes match the island: a malformed position is a 400, not a crash."""
    shape = board(state)
    players = state.players
    if players not in (3, 4) or not 0 <= state.current < players or not 0 <= state.to_move < players:
        raise ValueError("bad players")
    if len(state.owner) != len(shape.vertex_xy) or len(state.town) != len(shape.vertex_xy):
        raise ValueError("buildings don't fit the island")
    if len(state.trail) != len(shape.edges) or not 0 <= state.storm < len(state.hexes):
        raise ValueError("trails or storm don't fit the island")
    for per_player, width in (
        (state.hands, RESOURCES),
        (state.charts, CHART_KINDS),
        (state.fresh, CHART_KINDS),
    ):
        if len(per_player) != players or any(len(row) != width or min(row) < 0 for row in per_player):
            raise ValueError("hands don't fit the table")


def _state_to_json(state: State) -> dict:
    """State -> JSON, with what the screen needs: the island, points, rates, legal moves."""
    data = {field.name: getattr(state, field.name) for field in fields(State)}
    shape = board(state)
    data |= {
        "board": {
            "hex_xy": shape.hex_xy,
            "hex_vertices": shape.hex_vertices,
            "vertex_xy": shape.vertex_xy,
            "edges": shape.edges,
        },
        "points": [points(state, p) for p in range(state.players)],
        "public_points": [public_points(state, p) for p in range(state.players)],
        "trail_lengths": [longest_trail(state, p) for p in range(state.players)],
        "rates": [trade_rate(state, 0, r) for r in range(RESOURCES)],
        "bank": bank(state),
        "deck_left": len(state.deck),
        "is_over": state.winner is not None,
        "legal_moves": legal_moves(state),
    }
    return _to_lists(data)


def _to_lists(value):
    if isinstance(value, (tuple, list)):
        return [_to_lists(item) for item in value]
    if isinstance(value, dict):
        return {key: _to_lists(item) for key, item in value.items()}
    return value


def _move_from_json(data) -> Move:
    if not isinstance(data, list) or not data or not isinstance(data[0], str):
        raise ValueError("a move is a list starting with its name")
    return _to_tuple(data)


def _describe_move(state: State, move: Move) -> dict:
    """The new position and what happened: dice, who got what, steals, trades."""
    after, happened = play(state, move, random)
    return {"state": _state_to_json(after), "mover": state.to_move, **_to_lists(happened)}


def _helpers(state: State) -> dict:
    """For the human (seat 0): the best open village spots, and what they can afford."""
    judge = IslandPlayer(SKILLS["dragon"])
    setup = state.phase == "setup_village"
    spots = village_spots(state, 0, setup=setup) if setup else _open_corners(state)
    ranked = sorted(spots, key=lambda v: judge.spot_value(state, 0, v), reverse=True)[:3]
    hand = state.hands[0]
    affordable = [
        name for name, cost in COSTS.items() if all(h >= c for h, c in zip(hand, cost, strict=True))
    ]
    return {"best_spots": ranked, "affordable": affordable}


def _open_corners(state: State) -> list[int]:
    """Corners a village could go on once a trail gets there."""
    shape = board(state)
    return [
        v
        for v, who in enumerate(state.owner)
        if who == -1 and all(state.owner[n] == -1 for n in shape.vertex_neighbours[v])
    ]


GAME = GameDefinition(
    key="saltwind",
    title="Saltwind",
    rules=RULES,
    levels=LEVELS,
    new_game=_new_game,
    state_from_json=_state_from_json,
    state_to_json=_state_to_json,
    move_from_json=_move_from_json,
    move_to_json=_to_lists,
    describe_move=_describe_move,
    helpers=_helpers,
    hint_player=lambda: IslandPlayer(SKILLS["dragon"]),
    opening_plies=0,
    is_legal=is_legal,
    styled_player=_styled_player,
)
