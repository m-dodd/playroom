"""Checkers rules (American checkers / English draughts, tournament rules).

The board is 8x8 and only the dark squares are used. Squares are numbered
row * 8 + column, row 0 at the top:

    row 0   .  r  .  r  .  r  .  r      Red (player 1) starts on rows 0-2
    row 1   r  .  r  .  r  .  r  .
    row 2   .  r  .  r  .  r  .  r
    row 3   .  .  .  .  .  .  .  .
    row 4   .  .  .  .  .  .  .  .
    row 5   b  .  b  .  b  .  b  .      Black (player 0) starts on rows 5-7
    row 6   .  b  .  b  .  b  .  b      and moves first, up the board
    row 7   b  .  b  .  b  .  b  .

A dark square has (row + column) odd, so each player has one in their
near-left corner. The rules, as the code below applies them:

    move        a man steps one square diagonally forward; a king steps one
                square diagonally either way (kings do not fly)
    jump        jump an adjacent enemy piece onto the empty square beyond it,
                and keep jumping with the same piece while it can; men jump
                forward only, kings both ways
    must jump   if any jump is possible you must jump (an option children can
                switch off); with several, you choose which
    crown       a man reaching the far row becomes a king, and that ends the move
    win         the other player has no pieces left or no legal move
    draw        40 moves each (80 plies) with no capture and no man moving
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import pairwise

SIZE = 8
EMPTY = 0
# A piece is +1/+2 for Black (player 0), -1/-2 for Red (player 1): the sign is
# the owner, the size says man (1) or king (2).
MAN, KING = 1, 2
DRAW_PLIES = 80

Move = tuple[int, ...]  # the squares the piece visits: (from, to) or (from, landing, landing, ...)


@dataclass(frozen=True)
class State:
    """A position: the 64 squares, whose turn, the draw counter, and the must-jump option.

    The option is part of the position so the server (which keeps no games in
    memory) always knows which rules are in force.
    """

    board: tuple[int, ...]
    to_move: int
    quiet_plies: int = 0  # plies since the last capture or man move (draw rule)
    must_jump: bool = True


# ---------------------------------------------------------------------------- small helpers


def is_dark(square: int) -> bool:
    """Only dark squares are played on."""
    row, col = divmod(square, SIZE)
    return (row + col) % 2 == 1


def owner(piece: int) -> int | None:
    """0 for Black, 1 for Red, None for an empty square."""
    if piece == EMPTY:
        return None
    return 0 if piece > 0 else 1


def is_king(piece: int) -> bool:
    """Kings are stored as +2 / -2."""
    return abs(piece) == KING


def man_of(player: int) -> int:
    """The value of a man for `player`: +1 Black, -1 Red."""
    return MAN if player == 0 else -MAN


def crown_row(player: int) -> int:
    """The far row, where a man becomes a king: the top for Black, the bottom for Red."""
    return 0 if player == 0 else SIZE - 1


def directions(piece: int) -> tuple[tuple[int, int], ...]:
    """Diagonal (row, column) steps a piece may take: forward only for men."""
    if is_king(piece):
        return ((-1, -1), (-1, 1), (1, -1), (1, 1))
    forward = -1 if piece > 0 else 1  # Black moves up the board, Red down
    return ((forward, -1), (forward, 1))


def neighbour(square: int, d_row: int, d_col: int) -> int | None:
    """The square (d_row, d_col) away, or None off the board."""
    row, col = divmod(square, SIZE)
    row, col = row + d_row, col + d_col
    if 0 <= row < SIZE and 0 <= col < SIZE:
        return row * SIZE + col
    return None


# ---------------------------------------------------------------------------- setup


def new_game(first_player: int = 0, must_jump: bool = True) -> State:
    """Twelve men each on the dark squares of their first three rows."""
    board = [EMPTY] * (SIZE * SIZE)
    for square in range(SIZE * SIZE):
        row = square // SIZE
        if is_dark(square) and row <= 2:
            board[square] = man_of(1)
        elif is_dark(square) and row >= 5:
            board[square] = man_of(0)
    return State(tuple(board), first_player, 0, must_jump)


# ---------------------------------------------------------------------------- legal moves


def legal_moves(state: State) -> tuple[Move, ...]:
    """Every move the player to move may make, jumps first."""
    return _legal_moves(state.board, state.to_move, state.must_jump)


@lru_cache(maxsize=200_000)
def _legal_moves(board: tuple[int, ...], player: int, must_jump: bool) -> tuple[Move, ...]:
    """Cached: search asks for the same position's moves again and again."""
    my_squares = [square for square, piece in enumerate(board) if owner(piece) == player]
    jumps = [path for square in my_squares for path in jump_paths(board, square)]
    if jumps and must_jump:
        return tuple(jumps)
    steps = [step for square in my_squares for step in step_moves(board, square)]
    return tuple(jumps + steps)


def step_moves(board: tuple[int, ...], square: int) -> list[Move]:
    """One-square diagonal moves onto empty squares."""
    moves = []
    for d_row, d_col in directions(board[square]):
        target = neighbour(square, d_row, d_col)
        if target is not None and board[target] == EMPTY:
            moves.append((square, target))
    return moves


def jump_paths(board: tuple[int, ...], start: int) -> list[Move]:
    """Every complete jump sequence for the piece on `start`.

    A depth-first search: jump once, then from the landing square try every
    further jump. A sequence ends when no jump is left or when a man is
    crowned (crowning ends the move). Jumped pieces come off the board as we
    go, so no piece can be jumped twice.
    """
    piece = board[start]
    paths: list[Move] = []

    def extend(position: tuple[int, ...], square: int, path: Move) -> None:
        jumped_any = False
        for d_row, d_col in directions(piece):
            over = neighbour(square, d_row, d_col)
            land = neighbour(square, 2 * d_row, 2 * d_col)
            if over is None or land is None:
                continue
            if owner(position[over]) not in (None, owner(piece)) and position[land] == EMPTY:
                jumped_any = True
                after = list(position)
                after[square], after[over], after[land] = EMPTY, EMPTY, piece
                if not is_king(piece) and land // SIZE == crown_row(owner(piece)):
                    paths.append((*path, land))  # crowned: the move stops here
                else:
                    extend(tuple(after), land, (*path, land))
        if not jumped_any and len(path) > 1:
            paths.append(path)

    extend(board, start, (start,))
    return paths


def is_jump(move: Move) -> bool:
    """Jumps move two rows at a time."""
    return abs(move[1] // SIZE - move[0] // SIZE) == 2


def jumped_squares(move: Move) -> list[int]:
    """The squares of the pieces a jump captures (the midpoints of each hop)."""
    if not is_jump(move):
        return []
    return [(here + there) // 2 for here, there in pairwise(move)]


# ---------------------------------------------------------------------------- making a move


def apply_move(state: State, move: Move) -> State:
    """The position after `move` (which must be legal)."""
    board = list(state.board)
    piece = board[move[0]]
    board[move[0]] = EMPTY
    for square in jumped_squares(move):
        board[square] = EMPTY
    final = move[-1]
    board[final] = piece
    if not is_king(piece) and final // SIZE == crown_row(state.to_move):
        board[final] = piece * KING  # crowned: +1 -> +2, -1 -> -2
    progress = is_jump(move) or not is_king(piece)
    quiet = 0 if progress else state.quiet_plies + 1
    return State(tuple(board), 1 - state.to_move, quiet, state.must_jump)


def was_crowned(state: State, move: Move) -> bool:
    """Did this move crown a man?"""
    piece = state.board[move[0]]
    return not is_king(piece) and move[-1] // SIZE == crown_row(state.to_move)


# ---------------------------------------------------------------------------- end of game


def winner(state: State) -> int | None:
    """0 or 1 for the winner, -1 for a draw, None while the game goes on."""
    if not legal_moves(state):
        return 1 - state.to_move  # no pieces, or all blocked: the player to move loses
    if state.quiet_plies >= DRAW_PLIES:
        return -1
    return None


# ---------------------------------------------------------------------------- the Rules contract


class CheckersRules:
    """Checkers through the playroom's `Rules` contract (playroom.core.game)."""

    def to_move(self, state: State) -> int:
        """Turns always alternate in checkers (a multi-jump is one move)."""
        return state.to_move

    def legal_moves(self, state: State) -> tuple[Move, ...]:
        """Jumps first: they are forced (usually) and the most interesting."""
        return legal_moves(state)

    def apply(self, state: State, move: Move) -> State:
        """Move, capture, crown, pass the turn."""
        return apply_move(state, move)

    def winner(self, state: State) -> int | None:
        """No moves loses; 80 quiet plies draws."""
        return winner(state)

    def score(self, state: State, player: int) -> float:
        """Material plus a little positional sense, in points for `player`.

        A man is worth 100 and a king 160. Men gain 3 per row advanced (they
        are on their way to a crown) and 8 for guarding their own back row
        (it stops the other side crowning).
        """
        total = 0.0
        for square, piece in enumerate(state.board):
            if piece == EMPTY:
                continue
            row = square // SIZE
            piece_owner = owner(piece)
            if is_king(piece):
                value = 160.0
            else:
                rows_advanced = (SIZE - 1 - row) if piece_owner == 0 else row
                back_row_guard = 8.0 if rows_advanced == 0 else 0.0
                value = 100.0 + 3.0 * rows_advanced + back_row_guard
            total += value if piece_owner == player else -value
        return total


RULES = CheckersRules()
