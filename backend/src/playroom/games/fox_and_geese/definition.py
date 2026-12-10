"""Fox and Geese as the web server sees it: levels, JSON, what a move did, helpers."""

from __future__ import annotations

from playroom.core.game import GameDefinition, Level
from playroom.core.players import DeepSearchPlayer, Player, RandomPlayer, SearchPlayer, SloppyPlayer
from playroom.games.fox_and_geese.players import RulePlayer, SidePlayer
from playroom.games.fox_and_geese.rules import (
    CATCH_TO_WIN,
    POINTS,
    RULES,
    SUNSET,
    Move,
    State,
    apply,
    caught,
    fox_moves,
    geese_points,
    is_fox_turn,
    jumped_points,
    legal_moves,
    new_game,
    winner,
)


def _sides(fox: Player, geese: Player) -> SidePlayer:
    """A level that plays the fox one way and the geese another."""
    return SidePlayer(fox, geese)


def _search(depth: int, mistake_rate: float = 0.0) -> Player:
    """Search `depth` moves ahead, playing a random move `mistake_rate` of the time."""
    player = SearchPlayer(RULES, depth)
    return SloppyPlayer(RULES, player, mistake_rate) if mistake_rate else player


# Weakest first. Measured with `playroom-ladder fox`, seats swapped (so every
# level plays the fox and the geese equally often): bunny 0.70, turtle 0.59,
# kitty 0.65, puppy 0.66, fox 0.79, owl 0.66, lion 0.64; dragon 0.47.
# Weak geese lose to any fox, even a random one, so each level plays its geese
# a step better than its fox and the ladder climbs through the geese. Geese only
# get better at even depths (2, 4, 6): at odd depths the fox gets the last word.
# The top is flat: deep search for 2 s is no better than 1 s (0.47), nor 0.5 s
# (0.47), nor searching even depths only (0.53). It plays as well as `score`
# can judge a position; a better Dragon needs a better judge (a learned value
# net, as in Pockets).
LEVELS = [
    Level("chick", "any move", lambda: RandomPlayer(RULES)),
    Level(
        "bunny",
        "fox: any move; geese: look 2 moves ahead, 25% random moves",
        lambda: _sides(RandomPlayer(RULES), _search(2, 0.25)),
    ),
    Level(
        "turtle",
        "fox keeps room to run; geese look 2 moves ahead",
        lambda: _sides(RulePlayer(careful=True), _search(2)),
    ),
    Level(
        "kitty",
        "fox: 2 moves ahead, 25% random; geese: 3 moves ahead",
        lambda: _sides(_search(2, 0.25), _search(3)),
    ),
    Level("puppy", "both look 3 moves ahead", lambda: _sides(_search(3), _search(3))),
    Level("fox", "fox: 3 moves ahead; geese: 4", lambda: _sides(_search(3), _search(4))),
    Level("owl", "fox: 4 moves ahead; geese: 6", lambda: _sides(_search(4), _search(6))),
    Level("lion", "deep search, 1 s", lambda: DeepSearchPlayer(RULES, 1.0)),
    Level("dragon", "deep search, 2 s", lambda: DeepSearchPlayer(RULES, 2.0)),
]


def _new_game(options: dict) -> State:
    """Options: first_player (0 or 1), fox_player (0 or 1: who plays the fox)."""
    first_player = int(options.get("first_player", 0))
    fox_player = int(options.get("fox_player", 0))
    if first_player not in (0, 1) or fox_player not in (0, 1):
        raise ValueError("first_player and fox_player must be 0 or 1")
    return new_game(first_player, fox_player)


def _state_from_json(data: dict) -> State:
    """{"geese": [points], "fox", "to_move", "fox_player", "goose_moves"} -> State."""
    geese_list = [int(point) for point in data["geese"]]
    fox, to_move, fox_player = int(data["fox"]), int(data["to_move"]), int(data["fox_player"])
    goose_moves = int(data.get("goose_moves", 0))
    points = range(len(POINTS))
    if (
        any(point not in points for point in [*geese_list, fox])
        or len(set(geese_list)) != len(geese_list)
        or fox in geese_list
        or not 0 < len(geese_list) <= 13
        or to_move not in (0, 1)
        or fox_player not in (0, 1)
        or not 0 <= goose_moves <= SUNSET
    ):
        raise ValueError("not a Fox and Geese position")
    return State(sum(1 << point for point in geese_list), fox, to_move, fox_player, goose_moves)


def _state_to_json(state: State) -> dict:
    """State -> JSON, with the board's points, the counts children watch, and the result."""
    result = winner(state)
    return {
        "points": [list(point) for point in POINTS],
        "geese": geese_points(state.geese),
        "fox": state.fox,
        "to_move": state.to_move,
        "fox_player": state.fox_player,
        "goose_moves": state.goose_moves,
        "sunset": SUNSET,
        "caught": caught(state),
        "catch_to_win": CATCH_TO_WIN,
        "is_over": result is not None,
        "winner": result,
        "how": _how_it_ended(state, result),
        "legal_moves": [list(move) for move in legal_moves(state)],
    }


def _how_it_ended(state: State, result: int | None) -> str | None:
    """trapped, caught (enough geese), sunset, or stuck (the geese can't move)."""
    if result is None:
        return None
    if result != state.fox_player:
        return "trapped"
    if caught(state) >= CATCH_TO_WIN:
        return "caught"
    return "sunset" if state.goose_moves >= SUNSET else "stuck"


def _describe_move(state: State, move: Move) -> dict:
    """What a move did, for the animation:

    path     the points the piece moved through
    fox      the fox moved (else a goose)
    jumped   the geese caught on the way, in order
    """
    after = apply(state, move)
    return {
        "state": _state_to_json(after),
        "path": list(move),
        "fox": is_fox_turn(state),
        "jumped": jumped_points(move),
    }


def _helpers(state: State) -> dict:
    """What a child can learn from.

    jumps:      landing points of every jump the fox could make right now
                (for the fox: where to go; for the geese: who is in danger)
    in_danger:  geese the fox could jump if it moved now
    fox_room:   how many points the fox can reach in one move (0 = trapped)
    """
    jumps = [move for move in fox_moves(state) if jumped_points(move)]
    return {
        "jumps": sorted({move[-1] for move in jumps}),
        "in_danger": sorted({point for move in jumps for point in jumped_points(move)[:1]}),
        "fox_room": len({move[1] for move in fox_moves(state)}),
    }


def _move_from_json(move: list) -> Move:
    path = tuple(int(point) for point in move)
    if len(path) < 2:
        raise ValueError("a move goes from one point to another")
    return path


GAME = GameDefinition(
    key="fox",
    title="Fox and Geese",
    rules=RULES,
    levels=LEVELS,
    new_game=_new_game,
    state_from_json=_state_from_json,
    state_to_json=_state_to_json,
    move_from_json=_move_from_json,
    move_to_json=list,
    describe_move=_describe_move,
    helpers=_helpers,
    hint_seconds=1.0,
)
