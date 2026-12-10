"""Number Pairs players: how much they remember is what makes them stronger.

Each one remembers the cards turned over in the last `memory` flips (its own
and the other player's), like a child who remembers the last few cards and
forgets older ones. With that, every player plays the same simple way:

1. A pair it remembers? Take it.
2. Otherwise turn over a card it doesn't know, to learn something new.
3. Second card: the partner of the first, if it remembers where it is;
   otherwise another card it doesn't know (it might match).

Dragon remembers everything. (Turning over a card it already knows, so as not
to show the other player a new one, made it weaker: 0.47 against itself.)
"""

from __future__ import annotations

import random

from playroom.games.number_pairs.rules import NEVER, State, legal_moves, matches


class MemoryPlayer:
    """Remembers the last `memory` flips (None: everything)."""

    def __init__(self, memory: int | None):
        self.memory = memory

    def choose(self, state: State) -> int:
        """The card to turn over."""
        known = self.known_cards(state)
        if state.up:
            return self._second_card(state, known)
        return self._first_card(state, known)

    def known_cards(self, state: State) -> set[int]:
        """Cards on the table (not face up now) that this player remembers."""
        return {card for card in legal_moves(state) if self._remembers(state, card)}

    def _remembers(self, state: State, card: int) -> bool:
        """Seen within the last `memory` flips."""
        seen = state.last_seen[card]
        if seen == NEVER:
            return False
        return self.memory is None or state.flips - 1 - seen < self.memory

    def _first_card(self, state: State, known: set[int]) -> int:
        """Half of a remembered pair, or a card it doesn't know."""
        for card in sorted(known):
            if any(matches(state.cards[card], state.cards[other]) for other in known if other != card):
                return card
        return self._unknown_card(state, known)

    def _second_card(self, state: State, known: set[int]) -> int:
        """The first card's partner if remembered; else a card it doesn't know (it might match)."""
        first = state.up[0]
        for card in known:
            if matches(state.cards[first], state.cards[card]):
                return card
        return self._unknown_card(state, known)

    def _unknown_card(self, state: State, known: set[int]) -> int:
        """A card it doesn't remember (any card, if it remembers them all)."""
        cards = legal_moves(state)
        unknown = [card for card in cards if card not in known]
        return random.choice(unknown or cards)
