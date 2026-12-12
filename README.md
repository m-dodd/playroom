# Playroom 🧸

Board games for kids, for one or two players. Every game has computer opponents
on a nine-step ladder from Chick to Dragon, helpers that teach the tricks, fun
effects and a sticker book.

| Game | |
|---|---|
| 🪨 **Pockets** | Mancala (Kalah rules). Sow your rocks around the board; free turns and sneaky steals. |
| 👑 **Checkers** | American checkers (official rules). Jump the other pieces and race to get a king. |
| 🔴 **Four in a Row** | Drop discs into a 7-by-6 grid; first to line up four across, up or on a slant wins. |
| 🚪 **Number Doors** | A dice game for adding up: roll two dice, open doors that add up to the roll, lowest total of closed doors wins. |
| 🔢 **Number Pairs** | A memory game with number facts: turn over two cards, keep a sum and its answer (3 + 4 and 7). Most pairs wins. |
| 🦊 **Fox and Geese** | One fox against thirteen geese. The geese try to trap the fox; the fox tries to catch them, or hold out until sunset. |
| 💡 **Spark Valley** | For grown-ups: run an electric company against 2 or 3 computer players. Bid for power stations, buy fuel, wire up towns and light them. |
| 🏝️ **Saltwind** | For grown-ups: settle an island against 2 or 3 computer players. Roll for resources, build trails, villages and towns, trade, and race to 10 points. |

## Play

**Windows:** double-click `Playroom.bat`.
**Mac/Linux:** run `./start.sh`.

The first start builds the games (about a minute). After that it opens straight
into your browser at http://127.0.0.1:8765. Pick a game from the shelf. Close
the black window to stop.

You need [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org) installed.

Every game has the same buttons: Menu, New game, Undo, Hint (shows the move the
Dragon would play), ⚙️ Settings, ❓ Rules (how to play, mid-game; the computer
waits while it is open), sound on/off.

A game's menu fits on one screen, with **Play** at the top. Who's playing and
the opponent are on the left, the look and the helpers on the right; stickers
(⭐) and the rules (❓) open in a pop-up.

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
time (measured: Pockets 0.56-0.81 a step, Checkers 0.60-0.81, Four in a Row
0.66-0.79; the numbers are
above `LEVELS` in each game's `definition.py`). Number Doors is a dice game, so
its steps are smaller (about 0.55 each): luck evens things out, and even
Dragon loses some games to Chick. Beating one earns its sticker, and the win card offers the next.

| # | Who | Pockets | Checkers | Four in a Row |
|---|-----|---------|----------|---------------|
| 1 | Chick 🐣 | Any pocket | Any move | Any column |
| 2 | Bunny 🐰 | The value net after only 300 games of self-play, with some randomness | The careful player, 70% random moves | Makes four when it can, never blocks |
| 3 | Turtle 🐢 | Always takes a free turn | The careful player, 45% random moves | Makes four and blocks, 35% random moves |
| 4 | Kitty 🐱 | Free turns, and the biggest steal it can see | The careful player, 20% random moves | Makes four, always blocks |
| 5 | Puppy 🐶 | Free turns, steals, and moves its rocks out of danger | Careful: biggest jump, goes for kings, never leaves a piece to be jumped | Careful: makes four, blocks, never opens a trap, likes the middle; 10% random |
| 6 | Fox 🦊 | The trained value net, looking one move ahead | Looks 2 moves ahead | Looks 2 moves ahead, 15% random moves |
| 7 | Owl 🦉 | The trained net plus a 2-move look-ahead | Looks 4 moves ahead | Looks 4 moves ahead, 8% random moves |
| 8 | Lion 🦁 | The trained net plus a 4-move look-ahead | Looks 6 moves ahead | Looks 6 moves ahead |
| 9 | Dragon 🐉 | Alpha-beta search, 1.5 seconds a move | Alpha-beta search, 2 seconds a move | Alpha-beta search, 2 seconds a move |

In Number Doors every animal plays the same way (take the roll, open doors
that add up to it); they differ in how often they miss a roll they could have
made. Chick misses 80% of them, then 60%, 45%, 33%, 23%, 15%, 8%, 3%. Dragon
never misses and picks the doors that give it the best chance to win, worked
out exactly over every roll still to come.

In Number Pairs the animals differ in memory: each remembers the cards turned
over in its last few flips, its own and yours. Chick remembers none, then 2, 3,
4, 5, 7, 10 and 15 flips; Dragon remembers every card. (Remembering just one
card is no better than none: one card can't make a pair.) Each step wins
0.63-0.81 against the one before.

In Fox and Geese each animal plays whichever side you don't, and plays the
geese a step better than the fox. The geese are the harder side: geese that
don't look ahead lose to almost any fox, even one that moves at random. So
the levels climb mostly through their geese: Bunny's geese look 2 moves ahead
with 25% random moves, Turtle's 2, then 3, 3, 4 and 6 moves ahead, while the
fox follows a step behind. Lion and Dragon search for 1 and 2 seconds a move.
Each step wins 0.59-0.79 against the one before, except the last: Dragon is
no better than Lion (0.47). More thinking time doesn't help here; the search
already plays as well as its rough idea of a good position allows. A better
Dragon needs a learned judge of positions, like the Pockets net.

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

## Four in a Row 🔴

- Take turns dropping a disc into a column. It falls to the lowest empty spot.
- Four of your discs in a line wins: across, up, or on a slant.
- A full board with no four is a tie.

Tap a column (or anywhere above it) to drop. Helpers (each can be turned off):
**my wins** puts ⭐ over a column that makes four; **block!** puts 🛡️ over a
column the other player would win in; **traps** puts ⚠️ over a column that
would let them win right on top of your disc; **last move** rings the disc just
dropped; **turn banner**; **fun effects** cheer a block and a four.

## Number Doors 🚪

- Each player has a row of doors: 1 to 9 (or 1 to 6 for little ones).
- Roll two dice. Open doors that add up to the roll: 8 could be 8, or 5 + 3,
  or 1 + 3 + 4. Then roll again.
- When your 7, 8 and 9 are open, you roll one die instead of two.
- If no closed doors add up to the roll, your turn is over. Add up your closed
  doors: that is your score.
- Then the other player has a go. Lowest score wins; open every door and you
  score 0. The second player stops as soon as they are lower.

Tap doors until they add up to the roll (when only one choice fits, it opens by
itself). Tap **I'm stuck** when nothing adds up: your turn ends. If a way was
there after all, the game shows it ("2 + 6 = 8 would have worked!").
Helpers (each can be turned off): **ways** shows a chip for every way to make
the roll; **chances** adds, on each way, the chance your next roll works;
**good rolls** shows bars for the totals your closed doors can still make, tall
for the likely ones (7 is the most likely); **turn banner**; **fun effects**.

## Number Pairs 🔢

- The cards lie face down. On your turn, turn over two.
- A pair is a question and its answer: 3 + 4 and 7, or four dots and 4. Keep
  it, and go again.
- Not a pair? They turn back, and it is the other player's turn.
- When the cards are gone, most pairs wins.

Pick the cards in the menu: **count** (dots, 1 to 10), **add** (to 12), **add
to 20**, **take away**, **times** tables; and 6, 8 or 10 pairs. A miss says why
("3 + 4 = 7, not 9"). There is no undo: taking back a card you have seen would
be cheating. Helpers: **seen it** puts 👀 on cards someone has turned over
before (where, never what); **say the answer** tells you the answer to the sum
you just turned over (off at first: working it out is the point); **turn
banner**; **fun effects**. The cards lay themselves out to be as big as the
screen allows: two long rows on a laptop.

## Fox and Geese 🦊

A very old game, played on the 33 points of a cross.

- One player is the fox; the other moves all 13 geese.
- Geese step one point down or sideways along a line, never back up.
- The fox steps any way, or jumps a goose next to it onto the empty point
  beyond and catches it. If it can jump again, it must.
- The geese win by trapping the fox so it can't move.
- The fox wins by catching 5 geese, or if the geese can't move, or when the
  sun sets: the geese have 70 moves. A bar above the board shows the sun going
  down.

The sunset keeps games short (geese could otherwise shuffle sideways forever)
and sets the balance: with strong play on both sides the fox wins 83% of games
with a 50-move sunset, 58% with 65 and 38% with 80, so 70 is about even.
Against weak play the fox has it easy, so children usually start as the fox.

Pick your side in the menu, and the animals: fox and geese, wolf and sheep,
cat and mice, shark and fish, dinosaur and eggs. Helpers: **jumps** shows 💥
where the fox can land and ⚠️ on geese in danger; **ways out** counts how many
ways the fox can still go (red at 1); **last move**; **turn banner**; **fun
effects**.

## Spark Valley 💡

A medium-length strategy game, for grown-ups (or a grown-up and a helper): you
against two or three computer players at the level you pick. A game is 9-12
rounds, about 30 minutes. An original game in the power-company genre: its own
map, stations and rules, built for this playroom.

- **The valley**: 30 towns joined by power lines. Each line has a price.
- **A round**: 1) **auction** power stations (first place picks first; the
  others outbid, or fold); 2) **buy fuel** (coal, oil, junk, atoms; the price of
  the next unit rises as the market runs low); 3) **wire** towns (10 each, plus
  the lines from your nearest town); 4) **pay day**: stations burn fuel to light
  towns, and you are paid for towns lit. Last place buys fuel and wires first.
- **Step 2** starts when someone wires 7 towns (or the valley is full): a town
  holds two companies, and six stations are on sale.
- **The end**: pay day after someone wires 13 towns (15 with two rivals). The
  company that lit the most towns wins, then the most money.

Helpers: **prices** on towns you could wire; **best station** stars the buy the
Dragon likes; **turn banner**; **fun effects**. Hint plays Dragon's move. Undo
takes back fuel and wiring, never an auction move.

The computer players are rules, not search: they value a station by the towns it
would let them light and its fuel bill, bid up to that worth, and wire the
cheapest towns. Lion and Dragon use values found by letting the player play
itself (hill-climbing win share), a trick worth trying on Saltwind too.
Ladder: `uv run --project backend spark-ladder --games 600`.

**Clippy 📎** is the tenth opponent and the odd one out: no rules at all. A small
neural net (`games/spark_valley/clippy_model.py`: plain linear + ReLU layers,
written in PyTorch so it is easy to read) scores every legal move from plain
facts (what a station burns, what a town costs, how much money he has). He
learned by playing thousands of games against himself and the animals, using PPO
(`clippy_train.py`, run with `uv run --project backend --extra train clippy-train`).
The game plays him with a numpy copy of the weights, so the server doesn't need torch.

## Saltwind 🏝️

A longer strategy game, for grown-ups (or a grown-up and a helper): you
against two or three computer players, all at the level you pick. A game
takes about 30-45 minutes.

- **The island**: 19 tiles. Pine woods make timber 🌲, clay banks clay 🧱,
  fishing coves fish 🐟, grain terraces grain 🌾, sea cliffs stone 🪨; the
  lagoon 🐚 makes nothing. "Wild coast" deals a new coastline every game.
- **Start**: everyone places a village and a trail, round the table and back.
  The second village pays one card for each tile beside it.
- **A turn**: roll two dice; every tile with that number pays its card to each
  village on its corners (two to a town). Then build, buy, trade and play a
  chart, in any order, and end the turn.
- **Costs**: trail 🌲🧱; village 🌲🧱🐟🌾 (1 point, on your trail, never next to
  another building); town 🌾🌾🪨🪨🪨 (2 points, upgrades a village); chart
  🐟🌾🪨.
- **A 7 brings the storm**: anyone holding more than 7 cards throws half away;
  the roller moves the storm onto a tile (it stops paying) and steals a card
  from someone beside it.
- **Charts**: captain ⚓ (move the storm, steal), trailblazer 🥾 (two free
  trails), bounty 🎁 (two cards from the bank), embargo 🚫 (everyone hands over
  one resource), treasure 💎 (a secret point). One a turn, not the turn you
  buy it.
- **Trading**: the bank swaps 4 for 1, a harbor 3 for 1 or 2 for 1. Offer any
  cards to the table: each player says yes or no, and you pick a partner.
- **Awards**: longest trail (5+) and grand fleet (3+ captains), 2 points each.
  First to 10 points on their own turn wins.

Helpers: **best spots** stars the three best open corners; **dots** under each
number (more dots, rolled more often); **odds** on each tile; **turn banner**;
**fun effects**. Hint plays Dragon's move. Undo takes back a build or a bank
trade, never a roll, a chart or a trade with someone else.

The computer players are rules, not search: dice, hidden cards and three
rivals are too much to look ahead through. One player with skills switched
on level by level (`games/saltwind/players.py`): Chick settles anywhere,
wastes half its turns and never trades; Turtle trades with the bank; Kitty
plays its charts; Puppy aims the storm at the leader; Fox trades with the
table and won't feed the leader; Owl saves for the nearest build and chases
the longest trail; Lion never slips. Each level is measured at a table with
three of the level below (`uv run --project backend saltwind-ladder`).
A level no better than the others wins a quarter of the games (0.25).
Measured 2026-12-09: Bunny 0.34, Turtle 0.72, Kitty 0.49, Puppy 0.38, Fox
0.46, Owl 0.38, Lion 0.27, Dragon 0.24. Trading with the bank is the biggest
single skill. At the top the rules run out: Owl, Lion and Dragon play nearly
alike. A stronger Dragon needs a learned judge of positions, as Pockets has
(a good next project).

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
- Saltwind's ladder (four seats, so its own script):
  `uv run --project backend saltwind-ladder --games 600`
- Spark Valley's ladder (four seats, so its own script):
  `uv run --project backend spark-ladder --games 600`
- Retrain the Pockets net: `uv run --project backend pockets-train --games 30000`
  (about 15 minutes; writes `backend/src/playroom/games/pockets/weights/`)
- Tests and lint: `cd backend; uv run pytest; uv run ruff check .`
- Types: `cd frontend; npx svelte-check`
- After changing the frontend, rebuild with `cd frontend; npm run build`
  (the launcher only builds when `frontend/dist` is missing)
