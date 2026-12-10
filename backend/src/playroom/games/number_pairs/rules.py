"""Number Pairs: a memory game where the pairs are number facts.

Cards lie face down. On your turn you turn over two. If they match, you keep
them and go again; if not, they turn back and it is the other player's turn.
A match is a question and its answer: "3 + 4" goes with "7", "3 x 4" with "12",
four dots with "4". Most pairs wins.

A move turns over one card, so the second card of a turn is chosen after
seeing the first. The cards are dealt at random when the game starts; after
that, `apply` is deterministic.

The cards are hidden from the players, not from the program: the position
holds every card. Players must only use what they have seen (`last_seen`),
which is why search, which would look at every card, can't play this game.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace

from playroom.core.game import DRAW

ON_TABLE = -1  # owner of a card nobody has taken yet
NEVER = -1  # last_seen of a card nobody has turned over yet


@dataclass(frozen=True)
class Card:
    """One card: the number it stands for, and what is printed on it.

    A question ("3 + 4") and its answer ("7") share `answer`. On a counting
    card the label is "dots:4", which the screen draws as four dots.
    """

    answer: int
    label: str
    is_question: bool


def matches(first: Card, second: Card) -> bool:
    """A question and its own answer."""
    return first.answer == second.answer and first.is_question != second.is_question


# Each deck: the answers it can use, and how to write a question for an answer.
def _count_question(answer: int, rng: random.Random) -> str:
    """Dots to count."""
    return f"dots:{answer}"


def _add_question(answer: int, rng: random.Random) -> str:
    """Two numbers, each at least 1 (and at most 10), that add up to `answer`."""
    first = rng.randint(max(1, answer - 10), min(10, answer - 1))
    return f"{first} + {answer - first}"


def _take_question(answer: int, rng: random.Random) -> str:
    """A take-away from a number up to 12 that leaves `answer`."""
    taken = rng.randint(1, 12 - answer)
    return f"{answer + taken} − {taken}"


def _times_question(answer: int, rng: random.Random) -> str:
    """Two factors from the 2 to 10 times tables."""
    factors = [
        (first, answer // first)
        for first in range(2, 11)
        if answer % first == 0 and 2 <= answer // first <= 10
    ]
    first, second = rng.choice(factors)
    return f"{first} × {second}"


TIMES_ANSWERS = sorted({first * second for first in range(2, 11) for second in range(2, 11)})

DECKS = {
    "count": (list(range(1, 11)), _count_question),
    "add": (list(range(2, 13)), _add_question),
    "add20": (list(range(11, 21)), _add_question),
    "take": (list(range(10)), _take_question),
    "times": (TIMES_ANSWERS, _times_question),
}
PAIR_COUNTS = (6, 8, 10)


@dataclass(frozen=True)
class State:
    """A position.

    cards:      every card, in table order (row by row)
    owner:      who took each card, or ON_TABLE
    up:         the card turned over this turn, if any (a second one is
                settled at once: taken, or turned back)
    to_move:    whose turn it is
    flips:      cards turned over so far in the game
    last_seen:  for each card, the flip number when it was last face up, or
                NEVER. Both players see every flip.
    """

    cards: tuple[Card, ...]
    owner: tuple[int, ...]
    up: tuple[int, ...]
    to_move: int
    flips: int
    last_seen: tuple[int, ...]


def deal(deck: str, pair_count: int, rng: random.Random | None = None) -> tuple[Card, ...]:
    """Shuffle `pair_count` pairs from `deck`; every answer appears in one pair only."""
    if deck not in DECKS:
        raise ValueError(f"deck must be one of {sorted(DECKS)}")
    if pair_count not in PAIR_COUNTS:
        raise ValueError(f"pairs must be one of {PAIR_COUNTS}")
    rng = rng or random.Random(random.getrandbits(64))
    answers, question_for = DECKS[deck]
    cards = []
    for answer in rng.sample(answers, pair_count):
        cards.append(Card(answer, question_for(answer, rng), True))
        cards.append(Card(answer, str(answer), False))
    rng.shuffle(cards)
    return tuple(cards)


def new_game(first_player: int, cards: tuple[Card, ...]) -> State:
    """Every card face down on the table."""
    count = len(cards)
    return State(cards, (ON_TABLE,) * count, (), first_player, 0, (NEVER,) * count)


def legal_moves(state: State) -> list[int]:
    """Any card still on the table that isn't already face up."""
    if winner(state) is not None:
        return []
    return [index for index, owner in enumerate(state.owner) if owner == ON_TABLE and index not in state.up]


def apply(state: State, card: int) -> State:
    """Turn over `card`. The second card of a turn takes the pair or ends the turn."""
    last_seen = _seen(state.last_seen, card, state.flips)
    turned = replace(state, flips=state.flips + 1, last_seen=last_seen)
    if not state.up:
        return replace(turned, up=(card,))
    first = state.up[0]
    if matches(state.cards[first], state.cards[card]):
        owner = list(state.owner)
        owner[first] = owner[card] = state.to_move
        return replace(turned, up=(), owner=tuple(owner))  # a pair: go again
    return replace(turned, up=(), to_move=1 - state.to_move)


def _seen(last_seen: tuple[int, ...], card: int, flip: int) -> tuple[int, ...]:
    """`last_seen` with `card` seen at `flip`."""
    return last_seen[:card] + (flip,) + last_seen[card + 1 :]


def pairs_taken(state: State, player: int) -> int:
    """How many pairs `player` has."""
    return state.owner.count(player) // 2


def winner(state: State) -> int | None:
    """Most pairs once the table is empty; equal is a draw."""
    if ON_TABLE in state.owner:
        return None
    mine, theirs = pairs_taken(state, 0), pairs_taken(state, 1)
    return DRAW if mine == theirs else 0 if mine > theirs else 1


def partner_of(state: State, card: int) -> int:
    """Where the card that matches `card` lies."""
    return next(index for index, other in enumerate(state.cards) if matches(state.cards[card], other))


class NumberPairsRules:
    """The Rules protocol for Number Pairs."""

    def to_move(self, state: State) -> int:
        return state.to_move

    def legal_moves(self, state: State) -> list[int]:
        return legal_moves(state)

    def apply(self, state: State, move: int) -> State:
        return apply(state, move)

    def winner(self, state: State) -> int | None:
        return winner(state)

    def score(self, state: State, player: int) -> float:
        return pairs_taken(state, player) - pairs_taken(state, 1 - player)


RULES = NumberPairsRules()
