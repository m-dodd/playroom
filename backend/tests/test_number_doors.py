"""Number Doors rules and players, one test per rule."""

from __future__ import annotations

import random

import pytest

from playroom.core.game import DRAW
from playroom.games.number_doors.definition import GAME, _describe_move, _helpers
from playroom.games.number_doors.players import (
    FewestDoorsPlayer,
    WinPlayer,
    expected_score,
    first_player_value,
    second_player_value,
)
from playroom.games.number_doors.rules import (
    ROLL,
    State,
    legal_moves,
    mask_of,
    new_game,
    open_doors,
    roll,
    roll_chances,
    score,
    uses_one_die,
    ways_to_make,
    winner,
)

EVERY_DOOR = mask_of(tuple(range(1, 10)))


def doors(*numbers: int) -> int:
    return mask_of(numbers)


def test_a_new_game_starts_with_every_door_closed_and_a_roll():
    state = new_game()
    assert score(state, 0) == score(state, 1) == 45
    assert legal_moves(state) == [ROLL]


def test_every_way_to_make_seven():
    ways = {tuple(d for d in range(1, 10) if way >> (d - 1) & 1) for way in ways_to_make(7, EVERY_DOOR)}
    assert ways == {(7,), (1, 6), (2, 5), (3, 4), (1, 2, 4)}


def test_ways_use_closed_doors_only():
    assert ways_to_make(7, doors(1, 2, 3)) == ()
    assert ways_to_make(5, doors(2, 3)) == (doors(2, 3),)


def test_rolling_then_opening_doors():
    state = roll(new_game(), (3, 4))
    assert [7] in [list(move) for move in legal_moves(state)]
    after = open_doors(state, (3, 4))
    assert score(after, 0) == 45 - 7
    assert after.to_move == 0 and after.dice == ()


def test_a_roll_that_cant_be_made_ends_the_turn():
    state = State((doors(9), EVERY_DOOR), 0)
    after = roll(state, (1, 1))  # 2 can't be made from just the 9
    assert after.finished == (True, False)
    assert after.to_move == 1


def test_one_die_once_the_big_doors_are_open():
    assert not uses_one_die(doors(1, 7), 9)
    assert uses_one_die(doors(1, 2, 6), 9)
    assert uses_one_die(EVERY_DOOR & doors(1, 2, 3, 4, 5, 6), 6)
    assert sum(chance for _, chance in roll_chances(False)) == 1.0
    assert dict(roll_chances(False))[7] == 6 / 36


def test_opening_every_door_ends_the_turn_on_zero():
    state = roll(State((doors(3, 4), EVERY_DOOR), 0), (3, 4))
    after = open_doors(state, (3, 4))
    assert score(after, 0) == 0
    assert after.finished == (True, False)


def test_second_player_wins_the_moment_they_get_under():
    state = State((doors(9), doors(4, 5)), 1, (4,), (True, False))  # first scored 9; second has 9 left
    after = open_doors(state, (4,))
    assert after.finished == (True, True)
    assert winner(after) == 1


def test_lower_score_wins_and_level_scores_draw():
    assert winner(State((doors(3), doors(5)), 0, (), (True, True))) == 0
    assert winner(State((doors(5), doors(2, 3)), 0, (), (True, True))) == DRAW


def test_json_round_trip():
    state = roll(new_game(1), (6, 6))
    assert GAME.state_from_json(GAME.state_to_json(state)) == state


def test_describe_move_rolls_dice():
    random.seed(1)
    result = _describe_move(new_game(), ROLL)
    assert len(result["dice"]) == 2
    assert result["stuck"] is False  # every total 2-12 can be made from all nine doors


def test_helpers_list_the_rolls_that_work():
    state = State((doors(9), EVERY_DOOR), 0)
    rolls = {entry["total"]: entry["can"] for entry in _helpers(state)["rolls"]}
    assert rolls[9] is True and rolls[8] is False


def test_fewest_doors_takes_the_single_door():
    state = roll(new_game(), (4, 4))
    assert FewestDoorsPlayer().choose(state) == (8,)


def test_chances_are_sensible():
    assert 0 < expected_score(EVERY_DOOR, 9) < 45
    assert second_player_value(EVERY_DOOR, 0, 9) <= 0.5  # can only draw a perfect 0
    assert second_player_value(EVERY_DOOR, 46, 9) == pytest.approx(1.0)  # anything beats 46
    assert 0.3 < first_player_value(EVERY_DOOR, 9) < 0.7


def test_win_player_plays_a_whole_game():
    random.seed(3)
    state = new_game()
    player = WinPlayer()
    for _ in range(100):
        if winner(state) is not None:
            break
        state = GAME.rules.apply(state, player.choose(state))
    assert winner(state) is not None
