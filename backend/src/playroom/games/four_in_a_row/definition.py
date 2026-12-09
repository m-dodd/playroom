"""Four in a Row as the web server sees it: levels, JSON, animation details, helpers."""

from __future__ import annotations

from playroom.core.game import GameDefinition, Level
from playroom.core.players import DeepSearchPlayer, RandomPlayer, SearchPlayer, SloppyPlayer
from playroom.games.four_in_a_row.players import RulePlayer
from playroom.games.four_in_a_row.rules import (
    ROWS,
    RULES,
    State,
    drop,
    from_cells,
    landing_row,
    legal_moves,
    new_game,
    to_cells,
    winner,
    winning_cells,
    winning_columns,
)


def _careful(mistake_rate: float) -> SloppyPlayer:
    """Wins, blocks, never sets the other player up, likes the middle; random `mistake_rate` of the time."""
    return SloppyPlayer(RULES, RulePlayer(win=True, block=True, safe=True, middle=True), mistake_rate)


# Weakest first. Score of each against the one before it (1.00 = wins every
# game), measured with `playroom-ladder four`, seats swapped: see LADDER_NOTES.
LEVELS = [
    Level("chick", "any column", lambda: RandomPlayer(RULES)),
    Level("bunny", "makes four when it can", lambda: RulePlayer(win=True)),
    Level("turtle", "makes four, blocks yours", lambda: RulePlayer(win=True, block=True)),
    Level("kitty", "makes four, blocks, careful, 25% random", lambda: _careful(0.25)),
    Level("puppy", "makes four, blocks, careful, likes the middle", lambda: _careful(0.0)),
    Level("fox", "search, 2 moves ahead", lambda: SearchPlayer(RULES, 2)),
    Level("owl", "search, 4 moves ahead", lambda: SearchPlayer(RULES, 4)),
    Level("lion", "search, 6 moves ahead", lambda: SearchPlayer(RULES, 6)),
    Level("dragon", "deep search, 2 s", lambda: DeepSearchPlayer(RULES, 2.0)),
]


def _new_game(options: dict) -> State:
    """Options: first_player (0 or 1)."""
    first_player = int(options.get("first_player", 0))
    if first_player not in (0, 1):
        raise ValueError("first_player must be 0 or 1")
    return new_game(first_player)


def _state_from_json(data: dict) -> State:
    """{"board": [42 cells, -1 empty], "to_move"} -> State."""
    to_move = int(data["to_move"])
    if to_move not in (0, 1):
        raise ValueError("to_move is 0 or 1")
    return from_cells([int(cell) for cell in data["board"]], to_move)


def _state_to_json(state: State) -> dict:
    """State -> JSON, with the legal columns and the result."""
    result = winner(state)
    return {
        "board": to_cells(state),
        "to_move": state.to_move,
        "is_over": result is not None,
        "winner": result,
        "legal_moves": legal_moves(state),
    }


def _describe_move(state: State, column: int) -> dict:
    """Drop a disc, with what the animation needs: where it lands, and any winning line."""
    after = drop(state, column)
    row_from_top = ROWS - 1 - landing_row(state, column)
    return {
        "state": _state_to_json(after),
        "column": column,
        "row": row_from_top,
        "line": winning_cells(after),
        "blocked": column in winning_columns(state, 1 - state.to_move),
    }


def _helpers(state: State) -> dict:
    """Columns that make four now, columns the other player would make four in, and traps.

    A trap is a column where dropping a disc would let the other player make
    four on top of it.
    """
    if winner(state) is not None:
        return {"wins": [], "blocks": [], "traps": []}
    me, them = state.to_move, 1 - state.to_move
    traps = [column for column in legal_moves(state) if winning_columns(drop(state, column), them)]
    return {"wins": winning_columns(state, me), "blocks": winning_columns(state, them), "traps": traps}


GAME = GameDefinition(
    key="four",
    title="Four in a Row",
    rules=RULES,
    levels=LEVELS,
    new_game=_new_game,
    state_from_json=_state_from_json,
    state_to_json=_state_to_json,
    move_from_json=int,
    move_to_json=int,
    describe_move=_describe_move,
    helpers=_helpers,
    hint_seconds=0.8,
)
