"""Number Pairs rules and players, one test per rule."""

from __future__ import annotations

import random
import re

import pytest

from playroom.core.game import DRAW
from playroom.games.number_pairs.definition import GAME, _describe_move, _helpers
from playroom.games.number_pairs.players import MemoryPlayer
from playroom.games.number_pairs.rules import (
    DECKS,
    NEVER,
    ON_TABLE,
    Card,
    State,
    apply,
    deal,
    legal_moves,
    matches,
    new_game,
    partner_of,
    winner,
)

# A small fixed table: 6 pairs, each answer's question right after its answer.
CARDS = tuple(
    card
    for answer in range(1, 7)
    for card in (Card(answer, str(answer), False), Card(answer, f"dots:{answer}", True))
)


def table(first_player: int = 0) -> State:
    return new_game(first_player, CARDS)


def _value(label: str) -> int:
    """Work out a question card: "3 + 4", "9 − 2", "3 × 4" or "dots:4"."""
    if label.startswith("dots:"):
        return int(label[5:])
    first, sign, second = re.fullmatch(r"(\d+) (.) (\d+)", label).groups()
    return {"+": int(first) + int(second), "−": int(first) - int(second), "×": int(first) * int(second)}[sign]


@pytest.mark.parametrize("deck", sorted(DECKS))
@pytest.mark.parametrize("pair_count", [6, 8, 10])
def test_every_deck_deals_true_questions_with_one_answer_each(deck, pair_count):
    # Arrange / Act
    cards = deal(deck, pair_count, random.Random(7))

    # Assert
    questions = [card for card in cards if card.is_question]
    answers = [card for card in cards if not card.is_question]
    assert len(questions) == len(answers) == pair_count
    assert all(_value(card.label) == card.answer for card in questions)
    assert sorted(card.answer for card in answers) == sorted({card.answer for card in answers})


def test_a_question_matches_its_answer_only():
    assert matches(CARDS[0], CARDS[1])
    assert not matches(CARDS[0], CARDS[0])
    assert not matches(CARDS[0], CARDS[3])
    assert not matches(CARDS[0], Card(1, "1", False))  # two answers are not a pair


def test_the_first_card_stays_up_and_is_remembered():
    # Act
    after = apply(table(), 4)

    # Assert
    assert after.up == (4,)
    assert after.to_move == 0
    assert after.last_seen[4] == 0
    assert 4 not in legal_moves(after)


def test_a_pair_is_kept_and_the_player_goes_again():
    # Act
    after = apply(apply(table(), 0), 1)

    # Assert
    assert after.owner[:2] == (0, 0)
    assert after.up == ()
    assert after.to_move == 0
    assert 0 not in legal_moves(after) and 1 not in legal_moves(after)


def test_no_pair_turns_the_cards_back_and_passes_the_turn():
    # Act
    after = apply(apply(table(), 0), 2)

    # Assert
    assert after.owner[0] == after.owner[2] == ON_TABLE
    assert after.up == ()
    assert after.to_move == 1
    assert after.last_seen[0] == 0 and after.last_seen[2] == 1


def test_most_pairs_wins_and_equal_is_a_draw():
    # Arrange
    four_two = State(CARDS, (0,) * 8 + (1,) * 4, (), 0, 30, (1,) * 12)
    three_each = State(CARDS, (0,) * 6 + (1,) * 6, (), 0, 30, (1,) * 12)

    # Assert
    assert winner(four_two) == 0
    assert winner(three_each) == DRAW
    assert winner(table()) is None
    assert legal_moves(four_two) == []


def test_partner_of_finds_the_matching_card():
    assert partner_of(table(), 5) == 4


def test_a_player_takes_a_pair_it_remembers():
    # Arrange: cards 0 and 1 (a pair) were seen in the last two flips
    state = State(CARDS, (ON_TABLE,) * 12, (), 0, 2, (0, 1) + (NEVER,) * 10)

    # Act / Assert
    assert MemoryPlayer(2).choose(state) in (0, 1)


def test_a_player_forgets_cards_older_than_its_memory():
    # Arrange: the pair was seen 10 and 9 flips ago
    state = State(CARDS, (ON_TABLE,) * 12, (), 0, 11, (0, 1) + (NEVER,) * 10)

    # Act
    picks = {MemoryPlayer(3).choose(state) for _ in range(50)}

    # Assert: it no longer knows them, so it picks among every card, as if new
    assert len(picks) > 2
    assert MemoryPlayer(None).choose(state) in (0, 1)


def test_the_second_card_is_the_partner_when_remembered():
    # Arrange: card 2 is up; its partner 3 was seen just before
    state = State(CARDS, (ON_TABLE,) * 12, (2,), 0, 2, (NEVER, NEVER, 1, 0) + (NEVER,) * 8)

    # Act / Assert
    assert MemoryPlayer(4).choose(state) == 3


def test_describe_move_reports_a_pair_and_a_miss():
    # Arrange
    one_up = apply(table(), 0)

    # Act
    pair = _describe_move(one_up, 1)
    miss = _describe_move(one_up, 2)

    # Assert
    assert pair["matched"] and pair["pair"] == [0, 1] and not pair["first"]
    assert not miss["matched"] and miss["state"]["to_move"] == 1


def test_helpers_show_where_seen_cards_are_not_what_they_are():
    # Arrange
    state = apply(apply(table(), 0), 2)

    # Act / Assert
    assert _helpers(state) == {"seen": [0, 2]}


def test_json_round_trip_and_bad_positions():
    # Arrange
    state = apply(GAME.new_game({"deck": "times", "pairs": 6}), 3)

    # Act / Assert
    assert GAME.state_from_json(GAME.state_to_json(state)) == state
    bad = GAME.state_to_json(state) | {"to_move": 2}
    with pytest.raises(ValueError):
        GAME.state_from_json(bad)
    with pytest.raises(ValueError):
        GAME.new_game({"pairs": 7})
    with pytest.raises(ValueError):
        GAME.new_game({"deck": "nope"})


def test_dragon_beats_chick():
    # Arrange
    random.seed(3)
    dragon, chick = GAME.level("dragon").build(), GAME.level("chick").build()
    wins = 0

    # Act
    for game_number in range(20):
        state = GAME.new_game({"first_player": game_number % 2})
        while winner(state) is None:
            player = dragon if state.to_move == 0 else chick
            state = apply(state, player.choose(state))
        wins += winner(state) == 0

    # Assert
    assert wins >= 17
