"""Four in a Row: drop a disc into a column; four of yours in a line wins.

The board is 7 columns of 6. Discs fall to the lowest free cell. Four of one
player's discs in a line (across, up and down, or on a diagonal) wins; a full
board with no line is a draw.

Positions are two bitmasks, one per player, so search can look many moves
ahead quickly. Each column takes 7 bits, bottom first: 6 cells and a spare
bit on top that is always empty, so a line can never wrap from the top of one
column into the bottom of the next:

    bit  6 13 20 27 34 41 48   <- spare (always 0)
         5 12 19 26 33 40 47   <- top row
         ...
         0  7 14 21 28 35 42   <- bottom row

Cells over the web are numbered the way the screen draws them: row * 7 +
column, row 0 at the top.
"""

from __future__ import annotations

from dataclasses import dataclass

from playroom.core.game import DRAW

ROWS, COLS = 6, 7
COLUMN_BITS = ROWS + 1
CENTRE_FIRST = (3, 2, 4, 1, 5, 0, 6)  # middle columns are usually best: search tries them first

Move = int  # a column, 0-6


def bit(row_from_bottom: int, column: int) -> int:
    """The bit for one cell."""
    return 1 << (column * COLUMN_BITS + row_from_bottom)


def cell_of(row_from_bottom: int, column: int) -> int:
    """The screen's cell number (row 0 at the top) for a cell."""
    return (ROWS - 1 - row_from_bottom) * COLS + column


COLUMN_MASKS = tuple(sum(bit(row, column) for row in range(ROWS)) for column in range(COLS))
FULL = sum(COLUMN_MASKS)
TOP_CELLS = tuple(bit(ROWS - 1, column) for column in range(COLS))


def _all_lines() -> tuple[int, ...]:
    """Every set of four cells in a row (69 of them), each as a bitmask."""
    lines = []
    for row in range(ROWS):
        for column in range(COLS):
            for row_step, column_step in ((0, 1), (1, 0), (1, 1), (-1, 1)):
                cells = [(row + i * row_step, column + i * column_step) for i in range(4)]
                if all(0 <= r < ROWS and 0 <= c < COLS for r, c in cells):
                    lines.append(sum(bit(r, c) for r, c in cells))
    return tuple(lines)


LINES = _all_lines()


@dataclass(frozen=True)
class State:
    """A position: each player's discs as a bitmask, and whose turn it is."""

    discs: tuple[int, int] = (0, 0)
    to_move: int = 0


def new_game(first_player: int = 0) -> State:
    """An empty board."""
    return State((0, 0), first_player)


def has_four(mask: int) -> bool:
    """Four in a line anywhere in `mask`.

    For each direction, `mask & (mask >> step)` keeps cells whose neighbour is
    also set (pairs); doing it again with twice the step finds pairs of pairs.
    Steps: 1 up a column, 7 across, 6 and 8 the two diagonals.
    """
    for step in (1, COLUMN_BITS, COLUMN_BITS - 1, COLUMN_BITS + 1):
        pairs = mask & (mask >> step)
        if pairs & (pairs >> (2 * step)):
            return True
    return False


def filled(state: State) -> int:
    """Every disc on the board."""
    return state.discs[0] | state.discs[1]


def landing_row(state: State, column: int) -> int:
    """The row (from the bottom) a disc dropped in `column` lands in."""
    return (filled(state) & COLUMN_MASKS[column]).bit_count()


def legal_moves(state: State) -> list[Move]:
    """Columns with room, middle first. None once someone has won."""
    if winner(state) is not None:
        return []
    taken = filled(state)
    return [column for column in CENTRE_FIRST if not taken & TOP_CELLS[column]]


def drop(state: State, column: Move) -> State:
    """The position after the player to move drops a disc in `column`."""
    landing = bit(landing_row(state, column), column)
    discs = list(state.discs)
    discs[state.to_move] |= landing
    return State((discs[0], discs[1]), 1 - state.to_move)


def winner(state: State) -> int | None:
    """0 or 1 for four in a line, DRAW for a full board, None while the game goes on."""
    for player in (0, 1):
        if has_four(state.discs[player]):
            return player
    return DRAW if filled(state) == FULL else None


def winning_cells(state: State) -> list[int]:
    """The cells of every winning line on the board (screen numbering), for the animation."""
    cells: set[int] = set()
    for player in (0, 1):
        for line in LINES:
            if state.discs[player] & line == line:
                cells.update(_cells_of(line))
    return sorted(cells)


def _cells_of(mask: int) -> list[int]:
    """Screen cell numbers of every bit set in `mask`."""
    return [cell_of(row, column) for column in range(COLS) for row in range(ROWS) if mask & bit(row, column)]


def winning_columns(state: State, player: int) -> list[Move]:
    """Columns where `player` would make four right now, if it were their turn."""
    taken = filled(state)
    columns = []
    for column in CENTRE_FIRST:
        if taken & TOP_CELLS[column]:
            continue
        if has_four(state.discs[player] | bit(landing_row(state, column), column)):
            columns.append(column)
    return columns


def to_cells(state: State) -> list[int]:
    """The board as the screen draws it: 42 cells, row 0 at the top, -1 empty."""
    cells = [-1] * (ROWS * COLS)
    for player in (0, 1):
        for cell in _cells_of(state.discs[player]):
            cells[cell] = player
    return cells


def from_cells(cells: list[int], to_move: int) -> State:
    """The reverse of `to_cells`. ValueError if discs float or the counts are off."""
    if len(cells) != ROWS * COLS or any(cell not in (-1, 0, 1) for cell in cells):
        raise ValueError("a board has 42 cells holding -1, 0 or 1")
    discs = [0, 0]
    for column in range(COLS):
        column_cells = [cells[(ROWS - 1 - row) * COLS + column] for row in range(ROWS)]  # bottom first
        height = next((row for row, cell in enumerate(column_cells) if cell == -1), ROWS)
        if any(cell != -1 for cell in column_cells[height:]):
            raise ValueError("a disc can't float above an empty cell")
        for row in range(height):
            discs[column_cells[row]] |= bit(row, column)
    return State((discs[0], discs[1]), to_move)


class FourInARowRules:
    """The game for search, the computer players and the ladder."""

    def to_move(self, state: State) -> int:
        return state.to_move

    def legal_moves(self, state: State) -> list[Move]:
        return legal_moves(state)

    def apply(self, state: State, column: Move) -> State:
        return drop(state, column)

    def winner(self, state: State) -> int | None:
        return winner(state)

    def score(self, state: State, player: int) -> float:
        """Lines still open to me, minus lines still open to them; fuller lines count far more.

        A line with three of mine and an empty cell is a threat: worth 9, where
        one disc is worth 1. The middle column sits on the most lines; each disc
        there earns a little extra too, so search plays there when all else is even.
        """
        mine, theirs = state.discs[player], state.discs[1 - player]
        middle = COLUMN_MASKS[COLS // 2]
        total = 2 * ((mine & middle).bit_count() - (theirs & middle).bit_count())
        for line in LINES:
            if not line & theirs:
                total += (line & mine).bit_count() ** 2
            elif not line & mine:
                total -= (line & theirs).bit_count() ** 2
        return float(total)


RULES = FourInARowRules()
