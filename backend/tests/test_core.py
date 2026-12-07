"""The shared search and players, checked on a toy game: Nim.

Nim: a pile of stones, each turn take 1, 2 or 3, whoever takes the last stone
wins. Best play is known exactly (leave a multiple of 4), so the search can be
tested without any real game's rules getting in the way.
"""

from __future__ import annotations

from dataclasses import dataclass

from playroom.core.game import DRAW
from playroom.core.players import DeepSearchPlayer, RandomPlayer, SearchPlayer
from playroom.core.search import WIN, Search


@dataclass(frozen=True)
class Pile:
    stones: int
    to_move: int


class Nim:
    """Takes 1-3; the player who takes the last stone wins."""

    def to_move(self, state: Pile) -> int:
        return state.to_move

    def legal_moves(self, state: Pile) -> list[int]:
        return [take for take in (3, 2, 1) if take <= state.stones]

    def apply(self, state: Pile, move: int) -> Pile:
        return Pile(state.stones - move, 1 - state.to_move)

    def winner(self, state: Pile) -> int | None:
        return 1 - state.to_move if state.stones == 0 else None  # the last taker won

    def score(self, state: Pile, player: int) -> float:
        return 0.0  # no idea without searching: a good test of the search itself


def test_search_leaves_a_multiple_of_four():
    for stones in (5, 6, 7, 9, 10, 11):
        move, value = Search(Nim()).best_move(Pile(stones, 0), depth=stones)
        assert (stones - move) % 4 == 0
        assert value > WIN / 2  # and it knows it is winning


def test_search_knows_a_lost_position():
    _, value = Search(Nim()).best_move(Pile(8, 0), depth=8)
    assert value < -WIN / 2


def test_players_return_legal_moves():
    rules, state = Nim(), Pile(13, 0)
    for player in (RandomPlayer(rules), SearchPlayer(rules, 3), DeepSearchPlayer(rules, 0.05)):
        assert player.choose(state) in rules.legal_moves(state)
    assert DeepSearchPlayer(rules, 0.2).choose(state) == 1  # 13 -> 12


def test_draw_constant_is_not_a_player():
    assert DRAW not in (0, 1)
