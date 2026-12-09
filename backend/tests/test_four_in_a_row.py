"""Four in a Row rules, one test per rule. Positions are drawn as pictures, top row first:

x = player 0   o = player 1   . = empty
"""

from __future__ import annotations

from playroom.core.game import DRAW
from playroom.core.players import SearchPlayer
from playroom.games.four_in_a_row.definition import GAME, _describe_move, _helpers
from playroom.games.four_in_a_row.players import RulePlayer
from playroom.games.four_in_a_row.rules import (
    RULES,
    drop,
    from_cells,
    legal_moves,
    new_game,
    to_cells,
    winner,
)

DISCS = {"x": 0, "o": 1}


def position(picture: str, to_move: int = 0):
    """Six rows of seven characters -> State."""
    rows = [line.strip() for line in picture.strip().splitlines()]
    assert len(rows) == 6
    return from_cells([DISCS.get(char, -1) for row in rows for char in row.ljust(7, ".")], to_move)


def test_a_disc_falls_to_the_bottom():
    state = drop(new_game(), 3)
    assert to_cells(state)[5 * 7 + 3] == 0
    assert state.to_move == 1


def test_discs_stack_up_a_column():
    state = drop(drop(new_game(), 3), 3)
    cells = to_cells(state)
    assert cells[5 * 7 + 3] == 0
    assert cells[4 * 7 + 3] == 1


def test_a_full_column_cant_be_played():
    state = new_game()
    for _ in range(6):
        state = drop(state, 0)
    assert 0 not in legal_moves(state)
    assert len(legal_moves(state)) == 6


def test_four_across_wins():
    state = position(
        """
        .......
        .......
        .......
        .......
        ooo....
        xxxx...
    """,
        to_move=1,
    )
    assert winner(state) == 0
    assert legal_moves(state) == []


def test_four_up_a_column_wins():
    state = position("""
        .......
        .......
        o......
        o......
        o......
        o.xxx..
    """)
    assert winner(state) == 1


def test_both_diagonals_win():
    rising = position(
        """
        .......
        .......
        ...x...
        ..xo...
        .xoo...
        xooxo..
    """,
        to_move=1,
    )
    falling = position("""
        .......
        .......
        o......
        xo.....
        xxo....
        xxxo...
    """)
    assert winner(rising) == 0
    assert winner(falling) == 1


def test_lines_do_not_wrap_from_one_column_to_the_next():
    # Two discs at the top of column 0 and two at the bottom of column 1 sit next to
    # each other in the bit layout only if the spare bit is missing.
    state = position(
        """
        x......
        x......
        o......
        o......
        o.....o
        xxx...o
    """,
        to_move=1,
    )
    assert winner(state) is None


def test_a_full_board_with_no_line_is_a_draw():
    rows = ["xxoxxox", "ooxooxo", "xxoxxox", "ooxooxo", "xxoxxox", "ooxooxo"]
    state = position("\n".join(rows))
    assert winner(state) == DRAW


def test_floating_discs_are_rejected():
    cells = [-1] * 42
    cells[0] = 0  # top-left with nothing under it
    try:
        from_cells(cells, 0)
    except ValueError:
        return
    raise AssertionError("a floating disc should be refused")


def test_json_round_trip():
    state = drop(drop(drop(new_game(), 3), 2), 3)
    assert GAME.state_from_json(GAME.state_to_json(state)) == state


def test_describe_move_says_where_the_disc_lands_and_the_line():
    state = position("""
        .......
        .......
        .......
        .......
        ooo....
        xxx....
    """)
    result = _describe_move(state, 3)
    assert result["row"] == 5
    assert result["line"] == [35, 36, 37, 38]
    assert result["state"]["winner"] == 0


def test_helpers_show_wins_blocks_and_traps():
    state = position("""
        .......
        .......
        .......
        .......
        .......
        ooo.xx.
    """)
    helpers = _helpers(state)
    assert helpers["blocks"] == [3]
    assert helpers["wins"] == []


def test_a_trap_is_the_column_under_their_four():
    # o needs the cell above the empty bottom of column 3 to finish o o o across row 2.
    state = position("""
        .......
        .......
        .......
        .......
        ooo....
        xxo.xx.
    """)
    helpers = _helpers(state)
    assert helpers["traps"] == [3]
    assert helpers["blocks"] == []


def test_rule_player_wins_then_blocks():
    can_win = position("""
        .......
        .......
        .......
        oo.....
        oo.....
        xxx....
    """)
    must_block = position("""
        .......
        .......
        .......
        .......
        x......
        ooo.xx.
    """)
    assert RulePlayer(win=True, block=True).choose(can_win) == 3
    assert RulePlayer(win=True, block=True).choose(must_block) == 3


def test_search_takes_the_middle_and_sees_a_win():
    assert SearchPlayer(RULES, 4).choose(new_game()) == 3
    can_win = position("""
        .......
        .......
        .......
        oo.....
        oo.....
        xxx....
    """)
    assert SearchPlayer(RULES, 2).choose(can_win) == 3
