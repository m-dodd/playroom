"""Fox and Geese rules and players, one test per rule."""

from __future__ import annotations

import random

import pytest

from playroom.games.fox_and_geese.definition import GAME, _describe_move, _helpers
from playroom.games.fox_and_geese.players import RulePlayer
from playroom.games.fox_and_geese.rules import (
    CATCH_TO_WIN,
    INDEX,
    POINTS,
    START_GEESE,
    SUNSET,
    State,
    apply,
    caught,
    fox_moves,
    goose_moves,
    legal_moves,
    new_game,
    winner,
)

FOX, GEESE = 0, 1  # player 0 plays the fox in these tests


def at(row: int, col: int) -> int:
    return INDEX[(row, col)]


def mask(*points: tuple[int, int]) -> int:
    return sum(1 << at(*point) for point in points)


# Spare geese at the top, out of the way, so a test position isn't already a fox win.
SPARE = [(0, 2), (0, 3), (0, 4), (1, 2), (1, 4), (2, 0), (2, 6), (1, 3), (2, 1)]


def position(
    fox: tuple[int, int], geese: list[tuple[int, int]], to_move: int = FOX, goose_moves: int = 0
) -> State:
    """`geese` plus spares up to 13 - CATCH_TO_WIN + 1 geese."""
    wanted = 13 - CATCH_TO_WIN + 1
    spares = [point for point in SPARE if point not in geese and point != fox]
    padded = geese + spares[: max(0, wanted - len(geese))]
    return State(mask(*padded), at(*fox), to_move, FOX, goose_moves)


def test_the_board_is_a_cross_of_33_points():
    assert len(POINTS) == 33
    assert (0, 0) not in INDEX and (0, 2) in INDEX and (3, 0) in INDEX


def test_a_new_game_has_13_geese_across_the_top():
    # Act
    state = new_game(FOX, FOX)

    # Assert
    assert START_GEESE.bit_count() == 13
    assert caught(state) == 0
    assert winner(state) is None


def test_geese_step_down_or_sideways_never_up():
    # Arrange: one goose in the middle of the board
    state = position(fox=(6, 2), geese=[(3, 3)], to_move=GEESE)

    # Act
    targets = {move[1] for move in goose_moves(state) if move[0] == at(3, 3)}

    # Assert
    assert targets == {at(4, 3), at(3, 2), at(3, 4)}


def test_the_fox_steps_any_way_along_a_line():
    state = position(fox=(3, 3), geese=[(0, 2)])
    assert {move[1] for move in fox_moves(state)} == {at(2, 3), at(4, 3), at(3, 2), at(3, 4)}


def test_the_fox_jumps_a_goose_onto_an_empty_point_and_catches_it():
    # Arrange
    state = position(fox=(3, 3), geese=[(3, 4), (0, 2)])

    # Act
    after = apply(state, (at(3, 3), at(3, 5)))

    # Assert
    assert (at(3, 3), at(3, 5)) in fox_moves(state)
    assert after.fox == at(3, 5)
    assert caught(after) == caught(state) + 1


def test_a_double_jump_is_one_move():
    # Arrange: geese at (5,3) and (3,3): the fox at (6,3) jumps to (4,3) then (2,3)
    state = position(fox=(6, 3), geese=[(5, 3), (3, 3), (0, 2)])

    # Act / Assert
    assert fox_moves(state)[0] == (at(6, 3), at(4, 3), at(2, 3))
    assert (at(6, 3), at(4, 3)) not in fox_moves(state)  # it must keep going


def test_the_geese_win_when_the_fox_cannot_move():
    # Arrange: fox in the bottom arm's corner, boxed in two deep
    state = position(fox=(6, 2), geese=[(5, 2), (4, 2), (6, 3), (6, 4)])

    # Assert
    assert fox_moves(state) == []
    assert winner(state) == GEESE
    assert legal_moves(state) == []


def test_the_fox_wins_by_catching_enough_geese():
    geese = [(0, 2), (0, 3), (0, 4), (1, 2), (1, 3), (1, 4), (2, 0), (2, 1)][: 13 - CATCH_TO_WIN]
    state = State(mask(*geese), at(4, 3), GEESE, FOX)
    assert winner(state) == FOX


def test_the_fox_escapes_at_sunset():
    # Arrange
    geese = [(0, 2), (0, 3), (0, 4), (1, 2), (1, 3), (1, 4), (2, 0), (2, 1), (2, 2)]

    # Assert
    assert winner(position(fox=(4, 3), geese=geese, to_move=GEESE, goose_moves=SUNSET)) == FOX
    assert winner(position(fox=(4, 3), geese=geese, to_move=GEESE, goose_moves=SUNSET - 1)) is None


def test_careful_geese_never_leave_a_goose_to_be_jumped():
    # Arrange: moving (3,4) right or down would leave nothing jumpable; moving (2,3) down next to the fox would
    state = position(fox=(4, 3), geese=[(2, 3), (1, 3), (0, 2)], to_move=GEESE)
    random.seed(1)

    # Act
    picks = {RulePlayer(careful=True).choose(state) for _ in range(20)}

    # Assert
    assert (at(2, 3), at(3, 3)) not in picks


def test_the_rule_fox_always_jumps():
    state = position(fox=(3, 3), geese=[(3, 4), (0, 2)])
    assert RulePlayer(careful=False).choose(state) == (at(3, 3), at(3, 5))


def test_describe_move_lists_the_geese_caught():
    # Arrange
    state = position(fox=(6, 3), geese=[(5, 3), (3, 3), (0, 2)])

    # Act
    result = _describe_move(state, (at(6, 3), at(4, 3), at(2, 3)))

    # Assert
    assert result["fox"] and result["jumped"] == [at(5, 3), at(3, 3)]
    assert result["state"]["caught"] == caught(state) + 2


def test_helpers_show_jumps_and_geese_in_danger():
    state = position(fox=(3, 3), geese=[(3, 4), (0, 2)], to_move=GEESE)
    assert _helpers(state) == {"jumps": [at(3, 5)], "in_danger": [at(3, 4)], "fox_room": 4}


def test_json_round_trip_and_bad_positions():
    # Arrange
    state = apply(GAME.new_game({"fox_player": 1}), legal_moves(GAME.new_game({"fox_player": 1}))[0])

    # Act / Assert
    assert GAME.state_from_json(GAME.state_to_json(state)) == state
    with pytest.raises(ValueError):
        GAME.state_from_json(GAME.state_to_json(state) | {"fox": 99})
    with pytest.raises(ValueError):
        GAME.new_game({"fox_player": 2})
