"""Checkers as the web server sees it: levels, JSON, animation trace, helpers."""

from __future__ import annotations

from playroom.core.game import GameDefinition, Level
from playroom.core.players import DeepSearchPlayer, RandomPlayer, SearchPlayer, SloppyPlayer
from playroom.games.checkers.players import RulePlayer
from playroom.games.checkers.rules import (
    RULES,
    SIZE,
    State,
    apply_move,
    is_jump,
    jumped_squares,
    legal_moves,
    new_game,
    was_crowned,
    winner,
)


def _careful(mistake_rate: float) -> SloppyPlayer:
    """The careful rule player (big jumps, crowns, safety), random `mistake_rate` of the time.

    Keeping pieces safe is the skill that wins at this level, so the low rungs
    are the same careful player making fewer and fewer random moves.
    """
    return SloppyPlayer(RULES, RulePlayer(big_jumps=True, crowns=True, safety=True), mistake_rate)


# Weakest first. Score of each against the one before it (1.00 = wins every
# game), measured 2026-12-07 with `playroom-ladder checkers`, seats swapped:
#   bunny 0.71, turtle 0.78, kitty 0.79, puppy 0.79 (200 games each),
#   fox 0.60, owl 0.78 (100 games), lion 0.75, dragon 0.81 (16 games each:
#   lion and dragon are slow to measure, so these two are rough, +-0.1).
LEVELS = [
    Level("chick", "any move", lambda: RandomPlayer(RULES)),
    Level("bunny", "careful rules, 70% random moves", lambda: _careful(0.7)),
    Level("turtle", "careful rules, 45% random moves", lambda: _careful(0.45)),
    Level("kitty", "careful rules, 20% random moves", lambda: _careful(0.2)),
    Level("puppy", "careful rules: biggest jump, crowns, safety", lambda: _careful(0.0)),
    Level("fox", "search, 2 moves ahead", lambda: SearchPlayer(RULES, 2)),
    Level("owl", "search, 4 moves ahead", lambda: SearchPlayer(RULES, 4)),
    Level("lion", "search, 6 moves ahead", lambda: SearchPlayer(RULES, 6)),
    Level("dragon", "deep search, 2 s", lambda: DeepSearchPlayer(RULES, 2.0)),
]


def _new_game(options: dict) -> State:
    """Options: first_player (0 or 1), must_jump (true/false)."""
    first_player = int(options.get("first_player", 0))
    if first_player not in (0, 1):
        raise ValueError("first_player must be 0 or 1")
    return new_game(first_player, bool(options.get("must_jump", True)))


def _state_from_json(data: dict) -> State:
    """{"board": [64 pieces], "to_move", "quiet_plies", "must_jump"} -> State."""
    board = tuple(int(piece) for piece in data["board"])
    to_move = int(data["to_move"])
    if (
        len(board) != SIZE * SIZE
        or any(piece not in (-2, -1, 0, 1, 2) for piece in board)
        or to_move not in (0, 1)
    ):
        raise ValueError("a board has 64 squares holding -2..2, and to_move is 0 or 1")
    return State(board, to_move, int(data.get("quiet_plies", 0)), bool(data.get("must_jump", True)))


def _state_to_json(state: State) -> dict:
    """State -> JSON, with the legal moves (as square lists) and the result."""
    result = winner(state)
    return {
        "board": list(state.board),
        "to_move": state.to_move,
        "quiet_plies": state.quiet_plies,
        "must_jump": state.must_jump,
        "is_over": result is not None,
        "winner": result,
        "legal_moves": [list(move) for move in legal_moves(state)],
    }


def _describe_move(state: State, move: tuple[int, ...]) -> dict:
    """Play a move with what the animation needs: the path, captures, a crown."""
    return {
        "state": _state_to_json(apply_move(state, move)),
        "path": list(move),
        "captured": jumped_squares(move),
        "crowned": was_crowned(state, move),
    }


def _helpers(state: State) -> dict:
    """Jumps the mover can make now, and the mover's pieces the other side could jump."""
    if winner(state) is not None:
        return {"jumps": [], "danger": []}
    jumps = [list(move) for move in legal_moves(state) if is_jump(move)]
    their_view = State(state.board, 1 - state.to_move, state.quiet_plies, must_jump=False)
    danger = sorted({square for move in legal_moves(their_view) for square in jumped_squares(move)})
    return {"jumps": jumps, "danger": danger}


GAME = GameDefinition(
    key="checkers",
    title="Checkers",
    rules=RULES,
    levels=LEVELS,
    new_game=_new_game,
    state_from_json=_state_from_json,
    state_to_json=_state_to_json,
    move_from_json=lambda move: tuple(int(square) for square in move),
    move_to_json=list,
    describe_move=_describe_move,
    helpers=_helpers,
    hint_seconds=0.8,
)
