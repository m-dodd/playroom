"""Rule checks for Kalah."""

from __future__ import annotations

import random

from playroom.games.pockets.rules import (
    State,
    apply_move,
    move_previews,
    new_game,
    play,
    pockets_in_danger,
    step,
)


def test_first_pocket_lands_in_store_for_extra_turn() -> None:
    # Arrange: pocket 2 holds 4 rocks, exactly enough to reach store 6
    state = new_game(4)

    # Act
    result = play(state, 2)

    # Assert
    assert result.sow_path == [3, 4, 5, 6]
    assert result.extra_turn
    assert result.state.to_move == 0


def test_capture_takes_opposite_pocket() -> None:
    # Arrange: pocket 0 has 1 rock, pocket 1 is empty, pocket 11 (opposite of 1) has 5
    board = [1, 0, 3, 3, 3, 3, 0, 3, 3, 3, 3, 5, 3, 0]
    state = State(tuple(board), 0)

    # Act
    result = play(state, 0)

    # Assert
    assert result.capture == {"pocket": 1, "opposite": 11, "rocks": 6, "store": 6}
    assert result.state.board[6] == 6
    assert result.state.board[1] == 0 and result.state.board[11] == 0


def test_sowing_skips_opponent_store() -> None:
    # Arrange: 10 rocks in pocket 5 for player 0 wraps past store 13
    board = [0, 0, 0, 0, 0, 10, 0, 1, 1, 1, 1, 1, 1, 0]
    state = State(tuple(board), 0)

    # Act
    result = play(state, 5)

    # Assert
    assert 13 not in result.sow_path
    assert result.state.board[13] == 0


def test_game_end_sweeps_leftovers() -> None:
    # Arrange: player 0's last rock goes into the store, emptying their side
    board = [0, 0, 0, 0, 0, 1, 20, 2, 2, 2, 2, 2, 2, 15]
    state = State(tuple(board), 0)

    # Act
    result = play(state, 5)

    # Assert
    assert result.state.is_over
    assert result.state.board[13] == 27
    assert not result.extra_turn


def test_previews_flag_free_turns_and_steals() -> None:
    # Arrange: pocket 0 steals (lands in empty pocket 1 facing 5), pocket 3 reaches the store
    board = [1, 0, 3, 3, 3, 3, 0, 3, 3, 3, 3, 5, 3, 0]
    state = State(tuple(board), 0)

    # Act
    previews = {p["pocket"]: p for p in move_previews(state)}

    # Assert
    assert previews[0]["steal"] == 6
    assert previews[3]["extra_turn"]
    assert previews[3]["sow_path"] == [4, 5, 6]


def test_danger_lists_pockets_the_opponent_could_steal() -> None:
    # Arrange: player 1's pocket 7 holds 1 rock, landing in empty pocket 8, which faces pocket 4
    board = [3, 3, 3, 3, 6, 3, 0, 1, 0, 3, 3, 3, 3, 0]
    state = State(tuple(board), 0)

    # Act
    danger = pockets_in_danger(state)

    # Assert
    assert {"pocket": 4, "rocks": 6} in danger


def test_fast_step_matches_traced_play() -> None:
    # Arrange
    rng = random.Random(3)

    for _ in range(300):
        state = new_game(rng.choice((3, 4, 5, 6)), rng.randint(0, 1))
        while not state.is_over:
            pocket = rng.choice(state.legal_moves())

            # Act
            traced = play(state, pocket).state
            fast = apply_move(state, pocket)

            # Assert
            assert traced == fast
            assert sum(fast.board) == sum(state.board)
            state = fast

    assert step(new_game(4).board, 0, 2)[1] == 0


def test_rule_players_use_the_tricks_they_know():
    from playroom.games.pockets.players import RulePlayer

    # Pocket 2 (4 rocks) ends in the store; pocket 0 (1 rock) lands in empty pocket 1, stealing 9.
    board = (1, 0, 4, 0, 0, 0, 0, 2, 2, 2, 2, 9, 2, 0)
    state = State(board, 0)
    assert RulePlayer(free_turns=True).choose(state) == 2
    assert RulePlayer(free_turns=False, steals=True).choose(state) == 0


def test_every_level_builds_and_moves():
    from playroom.games.pockets.definition import LEVELS

    state = new_game()
    for level in LEVELS:
        assert level.build().choose(state) in state.legal_moves(), level.key
