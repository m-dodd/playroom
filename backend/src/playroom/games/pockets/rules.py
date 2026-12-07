"""Pockets (Kalah) rules: the one place the game's rules live.

Board layout (14 slots), counter-clockwise sowing:

    index:   12 11 10  9  8  7
        13                       6
              0  1  2  3  4  5

Player 0 owns pockets 0-5 and store 6. Player 1 owns pockets 7-12 and store 13.
"""

from __future__ import annotations

from dataclasses import dataclass, field

POCKETS_PER_SIDE = 6
BOARD_SIZE = 2 * POCKETS_PER_SIDE + 2
STORE = (POCKETS_PER_SIDE, BOARD_SIZE - 1)  # store index for player 0 and 1


def pocket_range(player: int) -> range:
    """Board indices of a player's six pockets."""
    start = 0 if player == 0 else POCKETS_PER_SIDE + 1
    return range(start, start + POCKETS_PER_SIDE)


def opposite_pocket(index: int) -> int:
    """The pocket straight across the board (0 <-> 12, 5 <-> 7)."""
    return 2 * POCKETS_PER_SIDE - index


@dataclass(frozen=True)
class State:
    """A position: rock counts on all 14 slots and whose turn it is."""

    board: tuple[int, ...]
    to_move: int

    @property
    def is_over(self) -> bool:
        """The game ends once either side has no rocks left in its pockets."""
        return any(all(self.board[i] == 0 for i in pocket_range(p)) for p in (0, 1))

    def legal_moves(self) -> list[int]:
        """Pockets the player to move may pick (any non-empty pocket of theirs)."""
        if self.is_over:
            return []
        return [i for i in pocket_range(self.to_move) if self.board[i] > 0]

    def score(self, player: int) -> int:
        """Rocks in a player's store."""
        return self.board[STORE[player]]


@dataclass
class MoveResult:
    """Everything the frontend needs to animate one move."""

    state: State
    sow_path: list[int] = field(default_factory=list)
    capture: dict | None = None
    extra_turn: bool = False
    sweep: list[dict] = field(default_factory=list)


def new_game(rocks_per_pocket: int = 4, first_player: int = 0) -> State:
    """Starting position with the same number of rocks in every pocket."""
    board = [rocks_per_pocket] * BOARD_SIZE
    board[STORE[0]] = 0
    board[STORE[1]] = 0
    return State(tuple(board), first_player)


def play(state: State, pocket: int) -> MoveResult:
    """Apply one move and report how it happened.

    Rules: sow one rock per slot counter-clockwise, skipping the opponent's
    store. Ending in your own store gives another turn. Ending in an empty
    pocket of your own captures that rock plus everything opposite (if the
    opposite pocket has any). When a side runs dry, each player banks the
    rocks left on their own side.
    """
    if pocket not in state.legal_moves():
        raise ValueError(f"pocket {pocket} is not a legal move")

    player = state.to_move
    board = list(state.board)
    sow_path = _sow(board, player, pocket)
    last = sow_path[-1]

    capture = _capture_if_any(board, player, last)
    extra_turn = last == STORE[player]
    next_player = player if extra_turn else 1 - player

    sweep = _sweep_if_over(board)
    return MoveResult(
        state=State(tuple(board), next_player),
        sow_path=sow_path,
        capture=capture,
        extra_turn=extra_turn and not sweep,
        sweep=sweep,
    )


def apply_move(state: State, pocket: int) -> State:
    """Next state only, no animation trace."""
    board, next_player = step(state.board, state.to_move, pocket)
    return State(board, next_player)


def step(board_in: tuple[int, ...], player: int, pocket: int) -> tuple[tuple[int, ...], int]:
    """The environment's transition function: (state, action) -> next state (course chapter 2).

    In RL terms this is a known, deterministic model: one action leads to
    exactly one next state, and the agent may call it on any position to see
    what a move would do without playing it. Training picks moves that way.

    Same rules as `play`, without building a trace. Kept fused on purpose:
    the perfect opponent calls this millions of times per move.

    Args:
        board_in: the 14 slot counts.
        player: who is moving (0 or 1).
        pocket: the pocket picked (must be a legal move).

    Returns:
        (next board, next player). next player == player means a free turn:
        turns do not always alternate, which the sign rule in training must respect.
    """
    board = list(board_in)

    # 1. Sow: one rock into each following slot, counter-clockwise, skipping the opponent's store.
    rocks = board[pocket]
    board[pocket] = 0
    skip = STORE[1 - player]
    index = pocket
    while rocks:
        index = (index + 1) % BOARD_SIZE
        if index == skip:
            continue
        board[index] += 1
        rocks -= 1
    # `index` is now where the last rock landed.

    # 2. Capture: last rock alone in my own pocket (it was empty) and rocks across -> take both.
    own_side = range(POCKETS_PER_SIDE) if player == 0 else range(7, 13)
    if index in own_side and board[index] == 1:
        across = opposite_pocket(index)
        if board[across]:
            board[STORE[player]] += board[across] + 1
            board[across] = 0
            board[index] = 0

    # 3. Game over: a side is empty, so each player banks what is left on their own side.
    if sum(board[0:6]) == 0 or sum(board[7:13]) == 0:
        board[6] += sum(board[0:6])
        board[13] += sum(board[7:13])
        for i in range(6):
            board[i] = 0
            board[7 + i] = 0

    # 4. Whose turn: last rock in my own store means I go again.
    next_player = player if index == STORE[player] else 1 - player
    return tuple(board), next_player


def board_is_over(board: tuple[int, ...]) -> bool:
    """The end-of-episode test: every rock is in a store.

    After `step`, a finished game has had its leftovers swept into the stores,
    so "stores hold everything" is a one-line, loop-free check.
    """
    return board[6] + board[13] == sum(board)


def _sow(board: list[int], player: int, pocket: int) -> list[int]:
    """Pick up a pocket and drop rocks one by one; returns every slot dropped into."""
    rocks = board[pocket]
    board[pocket] = 0
    skip = STORE[1 - player]
    path = []
    index = pocket
    while rocks:
        index = (index + 1) % BOARD_SIZE
        if index == skip:
            continue
        board[index] += 1
        rocks -= 1
        path.append(index)
    return path


def _capture_if_any(board: list[int], player: int, last: int) -> dict | None:
    """Capture when the last rock lands alone in your own pocket facing rocks."""
    if last not in pocket_range(player) or board[last] != 1:
        return None
    across = opposite_pocket(last)
    if board[across] == 0:
        return None
    taken = board[across] + 1
    board[STORE[player]] += taken
    board[across] = 0
    board[last] = 0
    return {"pocket": last, "opposite": across, "rocks": taken, "store": STORE[player]}


def _sweep_if_over(board: list[int]) -> list[dict]:
    """When one side is empty, move each side's leftovers into its owner's store."""
    if not any(all(board[i] == 0 for i in pocket_range(p)) for p in (0, 1)):
        return []
    sweep = []
    for player in (0, 1):
        for i in pocket_range(player):
            if board[i]:
                sweep.append({"pocket": i, "rocks": board[i], "store": STORE[player]})
                board[STORE[player]] += board[i]
                board[i] = 0
    return sweep


def move_previews(state: State) -> list[dict]:
    """What every legal move would do, for the kids' helpers (stars and landing preview).

    Returns one entry per legal pocket: the slots its rocks drop into, whether
    it earns a free turn, and how many rocks it would steal (0 if none).
    """
    previews = []
    for pocket in state.legal_moves():
        result = play(state, pocket)
        previews.append(
            {
                "pocket": pocket,
                "sow_path": result.sow_path,
                "extra_turn": result.extra_turn,
                "steal": result.capture["rocks"] if result.capture else 0,
            }
        )
    return previews


def pockets_in_danger(state: State) -> list[dict]:
    """The mover's pockets the opponent could steal if it were their turn right now.

    A hint for children ("move these rocks before they get taken"), not a
    full look-ahead: the mover's own move will change the board first.
    """
    if state.is_over:
        return []
    opponent_view = State(state.board, 1 - state.to_move)
    danger: dict[int, int] = {}
    for pocket in opponent_view.legal_moves():
        capture = play(opponent_view, pocket).capture
        if capture:
            target = capture["opposite"]
            danger[target] = state.board[target]
    return [{"pocket": p, "rocks": rocks} for p, rocks in sorted(danger.items())]


def winner(state: State) -> int | None:
    """0 or 1 for the winner, -1 for a tie, None while the game is still going."""
    if not state.is_over:
        return None
    margin = state.score(0) - state.score(1)
    return 0 if margin > 0 else 1 if margin < 0 else -1


def ordered_moves(board: tuple[int, ...], player: int) -> list[int]:
    """Legal pockets, free-turn moves first (they make alpha-beta prune far more)."""
    start = 0 if player == 0 else 7
    store = STORE[player]
    moves = [i for i in range(start, start + 6) if board[i]]
    moves.sort(key=lambda i: 0 if i + board[i] == store else 1)
    return moves


class PocketsRules:
    """Pockets seen through the playroom's `Rules` contract (playroom.core.game).

    A thin adapter over the functions above: search, players and the ladder
    use this; the web layer and training use the functions directly.
    """

    def to_move(self, state: State) -> int:
        """Whose turn: after a free turn, the same player again."""
        return state.to_move

    def legal_moves(self, state: State) -> list[int]:
        """Non-empty pockets of the mover, free-turn moves first."""
        if board_is_over(state.board):
            return []
        return ordered_moves(state.board, state.to_move)

    def apply(self, state: State, move: int) -> State:
        """Sow the pocket (fast path, no animation trace)."""
        return apply_move(state, move)

    def winner(self, state: State) -> int | None:
        """0, 1, DRAW (-1) or None while rocks are still in play."""
        return winner(state)

    def score(self, state: State, player: int) -> float:
        """Store difference: the rocks you have banked minus theirs."""
        return float(state.board[STORE[player]] - state.board[STORE[1 - player]])


RULES = PocketsRules()
