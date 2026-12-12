# How the Playroom fits together

The Playroom is a few board games behind one front door. Everything a game
has in common is written once and shared. Each game adds only what makes it
different: its rules, its board, and its own fun moments.

```
backend/src/playroom/          Python (FastAPI). Knows the rules and plays the computer.
  core/                        shared by every game
    game.py                    the Rules contract, Level, GameDefinition
    search.py                  alpha-beta search that works for any game
    players.py                 RandomPlayer, SloppyPlayer, SearchPlayer, DeepSearchPlayer
    web.py                     makes /api/<game>/... routes from a GameDefinition
  games/
    __init__.py                GAMES: every game the server offers
    pockets/                   rules, rule players, value net + training, definition
    checkers/                  rules, rule players, definition
    four_in_a_row/             rules (bitboards), rule players, definition
    number_doors/              rules with dice, chance-counting players, definition
    number_pairs/              memory game: number-fact decks, memory players, definition
    fox_and_geese/             one fox, 13 geese: rules (bitmasks), rule players, definition

    saltwind/                  island board, rules for 3-4 seats, rule-based players, its own ladder
    spark_valley/              valley map, auction + fuel + wiring rules for 3-4 seats, rule-based players, its own ladder
  server.py                    one web server for all games; serves the built frontend
  ladder.py                    playroom-ladder: do the levels really get harder?

frontend/src/                  Svelte 5. Draws the games and runs the turns.
  App.svelte                   the shelf: who's playing, pick a game; started games wait in the background
  games/registry.ts            the games on the shelf
  shared/                      shared by every game
    match.svelte.ts            Match: whose turn, the computer, undo, hint, stickers, results
    GameScreen.svelte          everything around a board: buttons, name tags, banners...
    Menu.svelte                the menu, fitted to one screen: Play at the top; stickers and rules in a Popup
    profiles.svelte.ts         the players (name, avatar) and who sits in each seat
    stats.svelte.ts            each player's results, per game
    PlayersPage.svelte         the players and stats page; ProfileEditor, SeatPicker
    Session.svelte             one game's menu + game, kept alive while you're elsewhere
    Effects.svelte             big moments: steals and captures, free turns, crowns, stickers
    ...                        settings, stickers, opponents ladder, sound, confetti
  games/pockets/               Board, Pocket, themes, settings, opponents, Game, Home
  games/checkers/              Board, themes, settings, opponents, Game, Home
  games/four/                  Board, themes, settings, opponents, Game, Home
  games/doors/                 Board, Die, themes, settings, opponents, Game, Home
  games/saltwind/              Board (SVG island), Table (its own turn loop), Seats, Cards, TradeSheet, Game, Home
```

## The one idea: a contract

Search does not know what a board looks like. It only needs five questions
answered, and every game answers them the same way
([core/game.py](../backend/src/playroom/core/game.py)):

| Question | Method |
|---|---|
| Whose turn is it? | `to_move(state)` |
| What can they do? | `legal_moves(state)` |
| What happens if they do it? | `apply(state, move)` |
| Is it over, and who won? | `winner(state)` |
| Who looks to be ahead? | `score(state, player)` |

Anything that answers those five gets, for free: a computer opponent at any
depth, a "think for 2 seconds" opponent, a Hint button, and the ladder that
measures them. Pockets answers them for mancala; checkers for checkers; Four in
a Row for itself. This
is the same trick as a `Protocol` (or an interface, in other languages): code
written against the contract works with every game that keeps it.

Number Doors bends the contract once: it has dice, so `apply` is random when
the move is a roll. Search can't plan through dice, so it can't use the shared
search players. It brings its own players, which work out the chances exactly
(9 doors are open or closed only 512 ways), and its own Hint player
(`GameDefinition.hint_player`). The screen marks rolls as moves undo can't take
back (`MatchConfig.undoable`), so a child can't roll again until the dice are kind.

Number Pairs bends it the other way: hidden cards. The server keeps no game in
memory, so the position the browser sends holds every card, face down ones
too; the screen simply never draws a face-down card. Players may only use what
they have seen, which the position records (`last_seen`: the flip when each card
was last face up). That is also how the animals differ: each remembers the last
N flips. Search would peek at every card, so this game has its own players, and
no undo (taking back a card you have seen would be cheating).

Saltwind bends it further. It has up to four seats, hidden cards, and many
small moves a turn (roll, build, trade, end), so:

- `winner` and `to_move` are seat numbers 0-3, and `to_move` moves round the
  table mid-turn (throwing cards away after a 7, answering a trade offer).
- A trade offer can be any cards for any cards: too many moves to list. The
  definition passes `is_legal`, and the server checks a human's move with it
  (`GameDefinition.allows`) instead of looking it up in `legal_moves`.
- Its screen runs its own turn loop (`games/saltwind/table.svelte.ts`) in place
  of the two-seat `Match`, and reuses the shared menu (`soloOnly`), settings,
  rules pop-up, result card, stickers and stats.

Spark Valley is built the same way (its own turn loop, `is_legal` for bids above
the listed ones, its own ladder script). Everything on the table is public, so
nothing is hidden; the dice are replaced by an auction. Its position JSON
carries the map (`valley`) so the screen needs no geometry of its own.

## One move, start to finish

1. The child taps a square. The game's `Game.svelte` works out which move
   that means and calls `match.pick(move)`.
2. `Match` sends the position and the move to `POST /api/<game>/move`.
3. `core/web.py` checks the move is legal, applies it, and returns
   `describe_move`: the new position plus what happened (a capture, a crown,
   a free turn), so the screen can animate it.
4. `Game.svelte` animates it (`animate` in its Match config), then `Match`
   decides what is next: the game is over, the computer moves, or the child
   moves again.
5. For the computer, `Match` calls `POST /api/<game>/computer` with the
   chosen level. The server builds that level's player once and asks it to
   `choose(state)`.

The server keeps no games. The browser sends the whole position every time,
so the server can restart, or serve two children at once, and nothing breaks.

## Why games keep running in the background

`App.svelte` keeps every game you have opened mounted, and only hides the
ones you are not looking at. A hidden game is told it is `paused`, and
`Match` stops at its next quiet moment (`pausableSleep`). So "Back to my
game" picks up exactly where you left off, mid-animation included.

Because several games can be on the page at once, a game never looks up
squares with a page-wide selector; `shared/geometry.ts` searches only inside
the game's own box.

## Opponents: a ladder, measured

Each game has nine animals, Chick to Dragon, sharing one picker and one sticker
per animal. The backend levels are built from the shared players:

- `RandomPlayer`: any legal move.
- Game rule players: one trick each (Pockets: free turns, steals, guarding).
- `SloppyPlayer`: another player that makes random moves some of the time.
- `SearchPlayer`: looks N moves ahead. Pockets gives it a trained neural net
  as its judge of positions; checkers and Four in a Row use the hand-written `score`.
- Number Doors has its own players (dice): they differ mostly in how often they
  miss a sum, because choosing well barely matters next to the dice.
- Number Pairs has its own players too (hidden cards): they differ in how many
  of the last flips they remember.
- `DeepSearchPlayer`: searches deeper and deeper until its time runs out.

`playroom-ladder <game>` plays each level against the one below and prints
the score (1.00 = wins every game). The goal is about 0.6-0.8 at every step,
so each new animal is beatable but takes some learning (Number Doors' dice keep
its steps nearer 0.55). The numbers are in each game's `definition.py`.

## What lives where

| If you want to... | Look in |
|---|---|
| change a rule | `backend/src/playroom/games/<game>/rules.py` (and its tests) |
| make a level easier or harder | `games/<game>/definition.py` `LEVELS`, then run the ladder |
| change what every game screen has | `frontend/src/shared/GameScreen.svelte` |
| change how turns, undo or stickers work | `frontend/src/shared/match.svelte.ts` |
| change what is counted for each player | `frontend/src/shared/stats.svelte.ts` (recorded by `Match.finish`) |
| add a board colour or piece set | `frontend/src/games/<game>/themes.ts` |
| add a sticker | `frontend/src/games/<game>/opponents.svelte.ts`, and `earn('key', mover)` where it happens |
| add a game | [ADDING_A_GAME.md](ADDING_A_GAME.md) |
| learn how the Pockets AI was trained | [learn/](learn/README.md) |
