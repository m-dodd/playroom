"""Number Pairs as the web server sees it: levels, JSON, what a flip did, helpers."""

from __future__ import annotations

from playroom.core.game import GameDefinition, Level
from playroom.games.number_pairs.players import MemoryPlayer
from playroom.games.number_pairs.rules import (
    NEVER,
    ON_TABLE,
    PAIR_COUNTS,
    RULES,
    Card,
    State,
    apply,
    deal,
    legal_moves,
    matches,
    new_game,
    pairs_taken,
    winner,
)

# Weakest first: how many flips each one remembers. Score of each against the
# one before it (1.00 = wins every game), 8 pairs, measured 2026-12-09 with
# `playroom-ladder pairs --games 4000`:
#   bunny 0.81, turtle 0.72, kitty 0.64, puppy 0.63, fox 0.66, owl 0.66,
#   lion 0.68, dragon 0.66; dragon against chick 1.00.
# Remembering only the last card is no better than nothing (0.48): one card
# can't make a pair. So Bunny starts at two.
LEVELS = [
    Level("chick", "turns over any cards, remembers nothing", lambda: MemoryPlayer(0)),
    Level("bunny", "remembers the last 2 cards", lambda: MemoryPlayer(2)),
    Level("turtle", "remembers the last 3 cards", lambda: MemoryPlayer(3)),
    Level("kitty", "remembers the last 4 cards", lambda: MemoryPlayer(4)),
    Level("puppy", "remembers the last 5 cards", lambda: MemoryPlayer(5)),
    Level("fox", "remembers the last 7 cards", lambda: MemoryPlayer(7)),
    Level("owl", "remembers the last 10 cards", lambda: MemoryPlayer(10)),
    Level("lion", "remembers the last 15 cards", lambda: MemoryPlayer(15)),
    Level("dragon", "remembers every card", lambda: MemoryPlayer(None)),
]


def _new_game(options: dict) -> State:
    """Options: first_player (0 or 1), deck (see DECKS), pairs (6, 8 or 10)."""
    first_player = int(options.get("first_player", 0))
    if first_player not in (0, 1):
        raise ValueError("first_player must be 0 or 1")
    return new_game(first_player, deal(options.get("deck", "add"), int(options.get("pairs", 8))))


def _card_from_json(data: dict) -> Card:
    """{"answer", "label", "question"} -> Card."""
    return Card(int(data["answer"]), str(data["label"]), bool(data["question"]))


def _state_from_json(data: dict) -> State:
    """The JSON of `_state_to_json` -> State, checked."""
    cards = tuple(_card_from_json(card) for card in data["cards"])
    count = len(cards)
    owner = tuple(int(who) for who in data["owner"])
    up = tuple(int(card) for card in data.get("up", []))
    last_seen = tuple(int(flip) for flip in data["last_seen"])
    to_move, flips = int(data["to_move"]), int(data["flips"])
    if (
        count // 2 not in PAIR_COUNTS
        or len(owner) != count
        or len(last_seen) != count
        or any(who not in (ON_TABLE, 0, 1) for who in owner)
        or len(up) > 1
        or any(not 0 <= card < count or owner[card] != ON_TABLE for card in up)
        or to_move not in (0, 1)
        or any(not NEVER <= flip < max(flips, 1) for flip in last_seen)
        or sum(1 for card in cards if not card.is_question) * 2 != count
    ):
        raise ValueError("not a Number Pairs position")
    return State(cards, owner, up, to_move, flips, last_seen)


def _state_to_json(state: State) -> dict:
    """State -> JSON. It holds the face-down cards too: the screen must not show them."""
    result = winner(state)
    return {
        "cards": [
            {"answer": card.answer, "label": card.label, "question": card.is_question} for card in state.cards
        ],
        "owner": list(state.owner),
        "up": list(state.up),
        "to_move": state.to_move,
        "flips": state.flips,
        "last_seen": list(state.last_seen),
        "scores": [pairs_taken(state, 0), pairs_taken(state, 1)],
        "is_over": result is not None,
        "winner": result,
        "legal_moves": legal_moves(state),
    }


def _describe_move(state: State, card: int) -> dict:
    """What a flip did, for the animation:

    card       the card just turned over
    first      it is the first card of the turn (it stays up)
    matched    the two cards are a pair: the mover keeps them and goes again
    pair       the turn's two cards (second card only)
    seen_before the card had been turned over before, by anyone
    """
    after = apply(state, card)
    pair = [state.up[0], card] if state.up else []
    return {
        "state": _state_to_json(after),
        "card": card,
        "first": not state.up,
        "matched": bool(pair) and matches(state.cards[pair[0]], state.cards[pair[1]]),
        "pair": pair,
        "seen_before": state.last_seen[card] != NEVER,
    }


def _helpers(state: State) -> dict:
    """seen: cards on the table that have been turned over before (by anyone).

    Only where they are, never what they are: the helper reminds a child that
    they have seen a card, and they still have to remember it.
    """
    return {
        "seen": [
            card for card in legal_moves(state) if state.last_seen[card] != NEVER and card not in state.up
        ]
    }


GAME = GameDefinition(
    key="pairs",
    title="Number Pairs",
    rules=RULES,
    levels=LEVELS,
    new_game=_new_game,
    state_from_json=_state_from_json,
    state_to_json=_state_to_json,
    move_from_json=int,
    move_to_json=int,
    describe_move=_describe_move,
    helpers=_helpers,
    hint_player=lambda: MemoryPlayer(None),
    opening_plies=0,  # every deal is different already
)
