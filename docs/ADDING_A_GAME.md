# Adding a game

This walks through adding **Four in a Row** (drop discs into columns; four
of yours in a line wins). Any two-player game with no hidden cards fits the
same way. Read [ARCHITECTURE.md](ARCHITECTURE.md) first for the big picture.

Four in a Row is now on the shelf, built from this guide: compare with
`backend/src/playroom/games/four_in_a_row/` and `frontend/src/games/four/`.
The real one keeps the board as two bitmasks rather than a tuple of cells, so
search runs fast enough in Python to look 6+ moves ahead. A game with dice
needs a little more: see [Games with dice](#games-with-dice) at the end.

You write four things: the **rules**, a **definition** that tells the server
about the game, a **board** that draws it, and a **game screen** that turns
taps into moves. Everything else (turns, the computer, undo, hints, menus,
settings, stickers, the result card, the shelf) is shared and already works.

Checkers is the best example to copy from: it is the most recent game and the
smallest.

## 1. The rules (backend)

Make `backend/src/playroom/games/four_in_a_row/` with an empty `__init__.py`
and a `rules.py`. A position must be immutable and hashable (a frozen
dataclass of tuples), because search keeps a table of positions it has seen.

```python
"""Four in a Row: drop a disc into a column; four of yours in a line wins."""

from __future__ import annotations

from dataclasses import dataclass

from playroom.core.game import DRAW

ROWS, COLS = 6, 7
EMPTY = -1  # otherwise a cell holds the player's number, 0 or 1
CENTRE_FIRST = (3, 2, 4, 1, 5, 0, 6)  # middle columns are usually best: try them first


@dataclass(frozen=True)
class State:
    board: tuple[int, ...]  # ROWS * COLS cells, row 0 at the top
    to_move: int = 0


def new_game(first_player: int = 0) -> State:
    return State((EMPTY,) * (ROWS * COLS), first_player)


def _all_lines() -> list[tuple[int, ...]]:
    """Every set of four cells in a row: across, down, and both diagonals."""
    lines = []
    for row in range(ROWS):
        for col in range(COLS):
            for row_step, col_step in ((0, 1), (1, 0), (1, 1), (1, -1)):
                cells = [(row + i * row_step, col + i * col_step) for i in range(4)]
                if all(0 <= r < ROWS and 0 <= c < COLS for r, c in cells):
                    lines.append(tuple(r * COLS + c for r, c in cells))
    return lines


LINES = _all_lines()


class FourInARowRules:
    def to_move(self, state: State) -> int:
        return state.to_move

    def legal_moves(self, state: State) -> list[int]:
        if self.winner(state) is not None:
            return []
        return [col for col in CENTRE_FIRST if state.board[col] == EMPTY]  # top cell free

    def apply(self, state: State, column: int) -> State:
        lowest_free_row = max(row for row in range(ROWS) if state.board[row * COLS + column] == EMPTY)
        board = list(state.board)
        board[lowest_free_row * COLS + column] = state.to_move
        return State(tuple(board), 1 - state.to_move)

    def winner(self, state: State) -> int | None:
        for line in LINES:
            first = state.board[line[0]]
            if first != EMPTY and all(state.board[cell] == first for cell in line):
                return first
        return DRAW if EMPTY not in state.board else None

    def score(self, state: State, player: int) -> float:
        """Lines still open to me, minus lines still open to them (fuller lines count more)."""
        total = 0.0
        for line in LINES:
            cells = [state.board[cell] for cell in line]
            if 1 - player not in cells:
                total += cells.count(player) ** 2
            if player not in cells:
                total -= cells.count(1 - player) ** 2
        return total


RULES = FourInARowRules()
```

Then **tests**, before anything else: `backend/tests/test_four_in_a_row.py`.
One test per rule (a disc falls to the bottom, a full column can't be played,
each kind of line wins, a full board is a draw). Checkers' tests draw positions
as little pictures, which makes them easy to read; copy the `position()` helper.

```
cd backend
uv run pytest tests/test_four_in_a_row.py
```

Already you can check the shared search plays it, in a Python shell:

```python
from playroom.core.players import SearchPlayer
from playroom.games.four_in_a_row.rules import RULES, new_game
SearchPlayer(RULES, 4).choose(new_game())   # most likely 3: the middle
```

## 2. The definition (backend)

`definition.py` tells the web server everything else: the levels, and how
positions and moves travel as JSON. Copy `games/checkers/definition.py` and
change it. The parts:

- **`LEVELS`**: nine levels, weakest first, with the same keys as the other
  games (`chick`, `bunny`, `turtle`, `kitty`, `puppy`, `fox`, `owl`, `lion`,
  `dragon`) so the shared animals and stickers line up. Start with a guess
  (random, `SloppyPlayer` around a `SearchPlayer(RULES, 2)`, then deeper
  searches, then `DeepSearchPlayer(RULES, 1.5)`) and measure in step 4.
- **`_state_to_json`**: must include `to_move`, `is_over` and `winner`
  (every game's screen uses them), plus whatever your board needs, and
  `legal_moves` so the screen knows what can be tapped.
- **`_state_from_json`**: the reverse. Check what arrives (sizes, values)
  and `raise ValueError` if it is wrong; the server turns that into a polite
  error instead of a crash.
- **`_describe_move`**: `{"state": ..., plus what happened}`. For Four in a
  Row, the row the disc landed in (to animate the drop) and the winning line.
- **`_helpers`**: hints for children. For Four in a Row: columns that win
  right now, and columns that would let the other player win.
- **`GAME = GameDefinition(key="four", title="Four in a Row", ...)`**.

Then add it to `backend/src/playroom/games/__init__.py`:

```python
from playroom.games.four_in_a_row.definition import GAME as FOUR_IN_A_ROW

GAMES = {game.key: game for game in (POCKETS, CHECKERS, FOUR_IN_A_ROW)}
```

The server now offers `/api/four/new`, `/move`, `/computer`, `/hint` and
`/helpers`. Nothing else in the backend changes.

## 3. The screen (frontend)

Make `frontend/src/games/four/`. Copy the checkers folder's files and change
them one at a time:

| File | What it is |
|---|---|
| `api.ts` | The JSON shapes from step 2 as TypeScript types, and `gameApi('four')` |
| `settings.svelte.ts` | This game's saved settings (`persistedSettings('four-settings', ...)`) and its helper switches |
| `opponents.svelte.ts` | A blurb for each animal (`ladder([...])`) and this game's sticker book |
| `themes.ts` | Board colours, disc styles |
| `Board.svelte` | Draws the board. Put `data-slot={cell}` on each cell, so effects can find it |
| `Game.svelte` | Turns taps into moves and animates them (below) |
| `Home.svelte` | The menu: the shared `Menu` (with `game="four"`) plus this game's pickers |
| `Rules.svelte` | How to play, as `<li>`s; the menu's "How to play" and the game's ❓ Rules button both show it |

`Game.svelte` is mostly a `Match` and a `GameScreen`:

```svelte
const match = new Match<GameState, Move, MoveResult>({
  game: 'four',                           // for each player's stats
  api, settings, save: saveSettings, opponents: OPPONENTS, book: STICKERS,
  newGameOptions: () => ({}),
  animate,                                // drop the disc, celebrate a win
  onPosition: (state) => (shown = [...state.board]),
  isPaused: () => paused,
  onStatus: (inProgress) => onstatus(inProgress),
  onNewGame: () => onnewgame(),
});

function oncolumn(column: number) {
  if (match.humanTurn && !match.busy && match.state?.legal_moves.includes(column)) match.pick(column);
}
```

```svelte
<GameScreen {match} background={theme.page} {scores} yourTurnText="Your turn! Pick a column 👇"
            title="Four in a Row" {Rules} {settings} save={saveSettings} helpers={HELPERS}
            settingsNote="..." {onmenu}>
  <div bind:this={boardArea}>
    <Board board={shown} {theme} {oncolumn} />
  </div>
</GameScreen>
```

`animate(result, move, mover, isCurrent)` runs after every move, yours or the
computer's. Use `match.sleep(ms)` for pauses (it waits while the game is
paused), `match.showEffect(...)`, `match.showToast(...)`, `match.react(...)`
and `match.earn('sticker-key', mover)` for the fun parts (the sticker goes to
that player; the computer never earns one). `match.lastMove` is the move just
played, for a "last move" helper. Return when it is done; `Match` takes it from
there, including counting the result for each player.

Last, put it on the shelf in `frontend/src/games/registry.ts`:

```ts
{ key: 'four', title: 'Four in a Row', icon: '🔴', blurb: 'Drop your discs. Get four in a line!',
  color: '#7bb8ff', Home: FourHome, Game: FourGame, opponents: FOUR_OPPONENTS, stickers: FOUR_STICKERS },
```

Build and check:

```
cd frontend
npx svelte-check      # types
npm run build
```

## 4. Make the ladder fair

```
uv run --project backend playroom-ladder four --games 200
```

Each line is a level's score against the one below it (1.00 = wins every
game). Aim for 0.6-0.8 at every step. If a step is too big, put a level in
between (a `SloppyPlayer` with a mistake rate between its neighbours' is the
easy way). If it is too small, make the top one look further ahead. Write the
results in a comment above `LEVELS`, and match the blurbs in
`opponents.svelte.ts` to how each level really plays.

## 5. Play it

Run `Playroom.bat` (or `./start.sh`), pick Four in a Row, and play a whole
game against every level you can beat. Then ask a child to try it. They will
find the confusing bits in about a minute.

## Games with dice

Number Doors (`games/number_doors/`, `frontend/src/games/doors/`) shows how:

- `apply` is random for a roll. Keep a deterministic version too (`roll(state,
  dice)`), so `describe_move` can report the dice it rolled and tests can pick them.
- The shared search can't plan through dice: write the game's own players, and
  set `hint_player` on the `GameDefinition`. If the game is small, the best
  player can work out the chances exactly (dynamic programming over positions).
- Set `opening_plies=0`: the ladder's random openings aren't needed, the dice
  already make every game different. Measure with many games (thousands): luck
  is noisy.
- On the screen, pass `undoable` to `Match` so a roll can't be undone.
- Expect gentle ladder steps. Find what skill really wins games and make the
  levels differ in that (in Number Doors: spotting a sum at all).

## Checklist

- [ ] `rules.py` + tests pass
- [ ] `definition.py`, listed in `games/__init__.py`
- [ ] frontend folder, listed in `registry.ts`
- [ ] `ruff check .`, `pytest`, `svelte-check` and `npm run build` are clean
- [ ] ladder measured, numbers written down
- [ ] README: a line for the game, its rules, and its opponents
