"""Pockets as the web server sees it: levels, JSON, animation trace, helpers."""

from __future__ import annotations

from playroom.core.game import GameDefinition, Level
from playroom.core.players import DeepSearchPlayer, RandomPlayer, SearchPlayer
from playroom.games.pockets.players import RulePlayer, load_net, net_evaluator
from playroom.games.pockets.rules import (
    BOARD_SIZE,
    RULES,
    State,
    move_previews,
    new_game,
    play,
    pockets_in_danger,
    winner,
)


def _learned(net_name: str, depth: int, temperature: float = 0.0) -> SearchPlayer:
    """A reinforcement-learning player: the shared search, judged by a trained net."""
    return SearchPlayer(RULES, depth, evaluate=net_evaluator(load_net(net_name)), temperature=temperature)


# Weakest first. Score of each against the one before it, from
# `playroom-ladder pockets` (200 games a pairing, seats swapped):
#   0.69, 0.81, 0.71, 0.56, 0.64, 0.63, 0.63, then Dragon.
LEVELS = [
    Level("chick", "any pocket", lambda: RandomPlayer(RULES)),
    Level("bunny", "early net (game 300), 1 move, temperature 0.15", lambda: _learned("early", 1, 0.15)),
    Level("turtle", "rules: free turns", lambda: RulePlayer(free_turns=True)),
    Level("kitty", "rules: free turns, steals", lambda: RulePlayer(free_turns=True, steals=True)),
    Level(
        "puppy",
        "rules: free turns, steals, guards",
        lambda: RulePlayer(free_turns=True, steals=True, guard=True),
    ),
    Level("fox", "trained net, 1 move ahead", lambda: _learned("final", 1)),
    Level("owl", "trained net, 2 moves ahead", lambda: _learned("final", 2)),
    Level("lion", "trained net, 4 moves ahead", lambda: _learned("final", 4)),
    Level("dragon", "deep search on store difference, 1.5 s", lambda: DeepSearchPlayer(RULES, 1.5)),
]


def _new_game(options: dict) -> State:
    """Options: rocks (per pocket, 1-8), first_player (0 or 1)."""
    rocks = int(options.get("rocks", 4))
    first_player = int(options.get("first_player", 0))
    if not 1 <= rocks <= 8 or first_player not in (0, 1):
        raise ValueError("rocks must be 1-8 and first_player 0 or 1")
    return new_game(rocks, first_player)


def _state_from_json(data: dict) -> State:
    """{"board": [14 counts], "to_move": 0|1} -> State."""
    board = tuple(int(n) for n in data["board"])
    to_move = int(data["to_move"])
    if len(board) != BOARD_SIZE or min(board) < 0 or to_move not in (0, 1):
        raise ValueError("a board has 14 non-negative counts and to_move is 0 or 1")
    return State(board, to_move)


def _state_to_json(state: State) -> dict:
    """State -> JSON, with what the screen needs: legal pockets and the result."""
    return {
        "board": list(state.board),
        "to_move": state.to_move,
        "is_over": state.is_over,
        "winner": winner(state),
        "legal_moves": state.legal_moves(),
    }


def _describe_move(state: State, pocket: int) -> dict:
    """Play a pocket with the full trace: where each rock went, steals, free turn, sweep."""
    result = play(state, pocket)
    return {
        "state": _state_to_json(result.state),
        "sow_path": result.sow_path,
        "capture": result.capture,
        "extra_turn": result.extra_turn,
        "sweep": result.sweep,
    }


def _helpers(state: State) -> dict:
    """What each move would do, and which pockets could be stolen."""
    return {"moves": move_previews(state), "danger": pockets_in_danger(state)}


GAME = GameDefinition(
    key="pockets",
    title="Pockets",
    rules=RULES,
    levels=LEVELS,
    new_game=_new_game,
    state_from_json=_state_from_json,
    state_to_json=_state_to_json,
    move_from_json=int,
    move_to_json=int,
    describe_move=_describe_move,
    helpers=_helpers,
)
