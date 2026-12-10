"""Fox and Geese: one fox against thirteen geese on a cross-shaped board.

The board is the 33 points of a plus sign, 7 points across each way, joined by
lines across and down. One player is the fox, the other moves all the geese.

- A goose steps one point along a line: down (towards the fox's side), left or
  right. Geese never go back up.
- The fox steps one point in any direction along a line, or jumps a goose
  next to it onto the empty point just beyond, catching it. If it can jump
  again from there, it must keep going (like checkers). It never has to start
  a jump.
- The geese win by trapping the fox: on its turn it can't step or jump.
- The fox wins by catching `CATCH_TO_WIN` geese, if the geese can't move, or if
  the sun sets: the geese have `SUNSET` moves to trap it.

The sun keeps every game finite (geese could shuffle sideways forever) and
gives children a clock they can see. Both numbers were picked by measuring
strong play on both sides (see `definition.py`).

Points are numbered 0-32 in reading order; a set of points is a 33-bit mask.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

SIZE = 7
CATCH_TO_WIN = 5
SUNSET = 70  # goose moves before the fox escapes

POINTS = [(row, col) for row in range(SIZE) for col in range(SIZE) if 2 <= row <= 4 or 2 <= col <= 4]
INDEX = {point: index for index, point in enumerate(POINTS)}
UP, DOWN, LEFT, RIGHT = (-1, 0), (1, 0), (0, -1), (0, 1)
DIRECTIONS = (UP, DOWN, LEFT, RIGHT)
GOOSE_DIRECTIONS = (DOWN, LEFT, RIGHT)


def _step(point: int, direction: tuple[int, int]) -> int | None:
    """The point next to `point` in `direction`, or None off the board."""
    row, col = POINTS[point]
    return INDEX.get((row + direction[0], col + direction[1]))


# NEXT[point][direction] -> neighbouring point or None, computed once.
NEXT = [{direction: _step(point, direction) for direction in DIRECTIONS} for point in range(len(POINTS))]

START_GEESE = sum(1 << INDEX[(row, col)] for (row, col) in POINTS if row <= 2)  # top arm and the row across
START_FOX = INDEX[(4, 3)]

Move = tuple[int, ...]  # (from, to) for a step; (from, landing, landing...) for the fox's jumps


@dataclass(frozen=True)
class State:
    """A position.

    geese:        mask of points with a goose
    fox:          the fox's point
    to_move:      the player to move (0 or 1)
    fox_player:   which player is the fox
    goose_moves:  moves the geese have made (the sun sets at SUNSET)
    """

    geese: int
    fox: int
    to_move: int
    fox_player: int
    goose_moves: int = 0


def new_game(first_player: int, fox_player: int) -> State:
    """Geese across the top, the fox just below the middle."""
    return State(START_GEESE, START_FOX, first_player, fox_player)


def geese_points(geese: int) -> list[int]:
    """The points in a mask."""
    return [point for point in range(len(POINTS)) if geese >> point & 1]


def caught(state: State) -> int:
    """Geese the fox has caught."""
    return 13 - state.geese.bit_count()


def is_fox_turn(state: State) -> bool:
    return state.to_move == state.fox_player


def fox_moves(state: State) -> list[Move]:
    """Jumps first (longest first: search likes good moves early), then steps."""
    jumps = sorted(_jump_paths(state.fox, state.geese, (state.fox,)), key=len, reverse=True)
    occupied = state.geese
    steps = [
        (state.fox, target)
        for direction in DIRECTIONS
        if (target := NEXT[state.fox][direction]) is not None and not occupied >> target & 1
    ]
    return jumps + steps


def _jump_paths(point: int, geese: int, path: tuple[int, ...]) -> list[Move]:
    """Every full jump sequence from `point`: once jumping, the fox keeps going while it can."""
    paths = []
    for direction in DIRECTIONS:
        over = NEXT[point][direction]
        if over is None or not geese >> over & 1:
            continue
        landing = NEXT[over][direction]
        if landing is None or geese >> landing & 1:
            continue
        longer = _jump_paths(landing, geese & ~(1 << over), (*path, landing))
        paths.extend(longer or [(*path, landing)])
    return paths


def goose_moves(state: State) -> list[Move]:
    """One step down, left or right onto an empty point. Down first: it is usually better."""
    occupied = state.geese | 1 << state.fox
    return [
        (goose, target)
        for direction in GOOSE_DIRECTIONS
        for goose in geese_points(state.geese)
        if (target := NEXT[goose][direction]) is not None and not occupied >> target & 1
    ]


def legal_moves(state: State) -> list[Move]:
    if winner(state) is not None:
        return []
    return fox_moves(state) if is_fox_turn(state) else goose_moves(state)


def jumped_points(path: Move) -> list[int]:
    """The geese a fox's path jumps over (empty for a step)."""
    jumped = []
    for start, landing in pairwise(path):
        start_row, start_col = POINTS[start]
        land_row, land_col = POINTS[landing]
        if abs(start_row - land_row) + abs(start_col - land_col) == 2:
            jumped.append(INDEX[((start_row + land_row) // 2, (start_col + land_col) // 2)])
    return jumped


def apply(state: State, move: Move) -> State:
    """The position after `move`."""
    other = 1 - state.to_move
    if is_fox_turn(state):
        geese = state.geese
        for point in jumped_points(move):
            geese &= ~(1 << point)
        return State(geese, move[-1], other, state.fox_player, state.goose_moves)
    start, target = move
    geese = state.geese & ~(1 << start) | 1 << target
    return State(geese, state.fox, other, state.fox_player, state.goose_moves + 1)


def winner(state: State) -> int | None:
    """The winning player, or None while the game goes on."""
    fox, geese = state.fox_player, 1 - state.fox_player
    if caught(state) >= CATCH_TO_WIN:
        return fox
    if is_fox_turn(state):
        return geese if not fox_moves(state) else None
    if state.goose_moves >= SUNSET or not goose_moves(state):
        return fox
    return None


def fox_freedom(state: State) -> int:
    """How many points the fox could step or jump to: few means nearly trapped."""
    return len({path[1] for path in fox_moves(state)})


def score(state: State, player: int) -> float:
    """A guess at how good the position is for `player`.

    For the fox: geese caught (each a big step towards winning), room to move,
    and the sun going down. The geese want the opposite, and to close in from
    above as a line. A goose that has walked below the fox is out of play: it
    can never come back up to help trap it, so it counts against the geese.
    """
    fox_row = POINTS[state.fox][0]
    geese = geese_points(state.geese)
    in_play = [point for point in geese if POINTS[point][0] <= fox_row]
    advance = sum(POINTS[point][0] for point in in_play)
    passed = len(geese) - len(in_play)
    fox_view = (
        10.0 * caught(state)
        + 1.5 * fox_freedom(state)
        + 0.2 * state.goose_moves
        - 0.3 * advance
        + 2.0 * passed
    )
    return fox_view if player == state.fox_player else -fox_view


class FoxAndGeeseRules:
    """The Rules protocol for Fox and Geese."""

    def to_move(self, state: State) -> int:
        return state.to_move

    def legal_moves(self, state: State) -> list[Move]:
        return legal_moves(state)

    def apply(self, state: State, move: Move) -> State:
        return apply(state, move)

    def winner(self, state: State) -> int | None:
        return winner(state)

    def score(self, state: State, player: int) -> float:
        return score(state, player)


RULES = FoxAndGeeseRules()
