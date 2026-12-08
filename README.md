# Playroom 🧸

Board games for kids, for one or two players. Every game has computer opponents
on a nine-step ladder from Chick to Dragon, helpers that teach the tricks, fun
effects and a sticker book.

| Game | |
|---|---|
| 🪨 **Pockets** | Mancala (Kalah rules). Sow your rocks around the board; free turns and sneaky steals. |
| 👑 **Checkers** | American checkers (official rules). Jump the other pieces and race to get a king. |

## Play

**Windows:** double-click `Playroom.bat`.
**Mac/Linux:** run `./start.sh`.

The first start builds the games (about a minute). After that it opens straight
into your browser at http://127.0.0.1:8765. Pick a game from the shelf. Close
the black window to stop.

You need [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org) installed.

Every game has the same buttons: Menu, New game, Undo, Hint (shows the move the
Dragon would play), ⚙️ Settings, sound on/off.

- **Menu** keeps your game: it waits behind the menu, and "Back to my game" picks it
  up again. "◀ All games" goes back to the shelf; a game you started there shows
  "▶ Game waiting" and is still there when you come back.
- **⚙️ Settings** changes helpers, speed, sound and the look right away, mid-game.
  The game waits while it is open. Opponent and players are set from the menu.

Whose turn it is is easy to see: that player's name tag is big, bright and
pulsing with a hand pointing at it, the board glows in their colour (blue
bottom, pink top), and the other player fades back. A banner also pops up when
the turn changes; the **turn banner** switch turns it off. The **last move**
helper marks the move just played, by either side, in the mover's colour.

## Players

Each child has their own player: a name and an avatar. Pick who's playing on
the shelf (or in a game's menu; in a 2-player game, pick both). Each player has
their own sticker books, their own medals on the opponent ladder, and their own
last-picked opponent per game. **📊 Players and stats** shows, for each player
and game: games, wins, losses, ties, best win streak, stickers, their record
against each computer animal, and against each other player. Players are added,
renamed, given a new avatar or removed there too. A **guest** can play any time;
nothing is counted for guests. Everything is kept in the browser on this
computer (no accounts online).

## The opponents

Easiest first, the same nine animals in every game. Each one wins about 60-80%
of games against the one before it, so children can climb one small step at a
time (measured: Pockets 0.56-0.81 a step, Checkers 0.60-0.81; the numbers are
above `LEVELS` in each game's `definition.py`). Beating one earns its sticker, and the win card offers the next.

| # | Who | Pockets | Checkers |
|---|-----|---------|----------|
| 1 | Chick 🐣 | Any pocket | Any move |
| 2 | Bunny 🐰 | The value net after only 300 games of self-play, with some randomness | The careful player, 70% random moves |
| 3 | Turtle 🐢 | Always takes a free turn | The careful player, 45% random moves |
| 4 | Kitty 🐱 | Free turns, and the biggest steal it can see | The careful player, 20% random moves |
| 5 | Puppy 🐶 | Free turns, steals, and moves its rocks out of danger | Careful: biggest jump, goes for kings, never leaves a piece to be jumped |
| 6 | Fox 🦊 | The trained value net, looking one move ahead | Looks 2 moves ahead |
| 7 | Owl 🦉 | The trained net plus a 2-move look-ahead | Looks 4 moves ahead |
| 8 | Lion 🦁 | The trained net plus a 4-move look-ahead | Looks 6 moves ahead |
| 9 | Dragon 🐉 | Alpha-beta search, 1.5 seconds a move | Alpha-beta search, 2 seconds a move |

The Pockets net is **reinforcement learning**: a small neural network (numpy,
about 2.5k weights) learns "how good is this position?" by playing itself
thousands of times, with TD(lambda) updates in the style of TD-Gammon.
Dragon is a **search**, not RL: in a game where both players see everything,
looking ahead with alpha-beta is the most direct way to play well. It searches
deeper each move until its time runs out. Every game shares the same search.

## Pockets 🪨

- Pick a pocket on your side (the bottom row). Its rocks are dropped one at a
  time into the next pockets, going counter-clockwise around the board.
- Your store is the big pocket on your right. Rocks in it are your points.
- Last rock lands in your store: **free turn!**
- Last rock lands in an empty pocket on your side: **capture** it plus every
  rock in the pocket across from it.
- When one side runs out of rocks, each player keeps the rocks left on their
  own side. Most rocks wins.

Helpers (each can be turned off): **arrows** show which way the rocks travel;
**good moves** stars free turns and marks steals with 💥; **danger** puts ⚠️ on
pockets that could be stolen; **where it lands** numbers each rock's drop;
**last move** rings the pocket just played; **turn banner** shows the big
"Your turn!" sign; **fun effects** send a character (dinosaur, pirate, shark,
alien...) onto the robbed pocket to chomp it and carry the rocks off. 17
stickers to earn.

## Checkers 👑

- Pieces stand on the dark squares only. Each player has 12. The first player
  starts (you, unless you choose otherwise).
- A piece (a "man") moves one square diagonally forward onto an empty square.
- **Jump** an enemy piece next to you, onto the empty square behind it, to
  capture it. If the same piece can jump again, it keeps going.
- If you can jump, you must (switch **Must jump** off in the menu for little ones).
  When there are several jumps, you choose which.
- Reach the far side and your piece is **crowned** king. Kings move and jump
  backwards too. Being crowned ends your turn.
- You win when the other player has no pieces left or can't move. 40 moves each
  with no capture and no man moving is a draw.

To move, tap a glowing piece, then where it goes. For a double jump, tap each
landing square in turn.

Helpers (each can be turned off): **arrows** show which way your men move;
**my jumps** marks pieces that can jump with 💥; **danger** puts ⚠️ on your
pieces that could be jumped; **last move** tints the squares of the move just
played, with a dashed box where it started; **turn banner** shows the big "Your
turn!" sign; **fun effects** send a character to grab captured pieces and drop
a crown on new kings. 17 stickers to earn.

## Learn how it works

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how the suite fits together,
  and where to look to change something.
- [docs/ADDING_A_GAME.md](docs/ADDING_A_GAME.md): add a game, step by step
  (worked example: Four in a Row).
- [docs/learn/](docs/learn/README.md): a short course on how the Pockets AI was
  trained, chapter by chapter, mapped to Sutton & Barto.

## Developers

```
backend/    Python (FastAPI): src/playroom/core = shared rules contract, search, players,
            web routes; src/playroom/games/<game> = each game's rules and levels
frontend/   Svelte 5 + Vite: src/shared = shared screens and turn logic;
            src/games/<game> = each game's board and screen
```

- Run the server alone: `uv run --project backend playroom --no-browser`
- Frontend with hot reload: `cd frontend; npm run dev` (proxies `/api` to 8765)
- Check the levels really get harder: `uv run --project backend playroom-ladder checkers`
  (or `pockets`; `--all` plays every pairing)
- Retrain the Pockets net: `uv run --project backend pockets-train --games 30000`
  (about 15 minutes; writes `backend/src/playroom/games/pockets/weights/`)
- Tests and lint: `cd backend; uv run pytest; uv run ruff check .`
- Types: `cd frontend; npx svelte-check`
- After changing the frontend, rebuild with `cd frontend; npm run build`
  (the launcher only builds when `frontend/dist` is missing)
