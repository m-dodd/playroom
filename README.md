# Pockets 🪨

A mancala game (Kalah rules) for one or two players, with computer opponents
from Easy to Perfect, lots of boards and lots of rocks.

## Play

**Windows:** double-click `Pockets.bat`.
**Mac/Linux:** run `./start.sh`.

The first start builds the game (about a minute). After that it opens straight
into your browser at http://127.0.0.1:8765. Close the black window to stop.

You need [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org) installed.

## How to play

- Pick a pocket on your side (the bottom row). Its rocks are dropped one at a
  time into the next pockets, going counter-clockwise around the board.
- Your store is the big pocket on your right. Rocks in it are your points.
- Last rock lands in your store: **free turn!**
- Last rock lands in an empty pocket on your side: **capture** it plus every
  rock in the pocket across from it.
- When one side runs out of rocks, each player keeps the rocks left on their
  own side. Most rocks wins.

Buttons in the game: Menu, New game, Undo, Hint (shows the move the Dragon would play),
⚙️ Settings, sound on/off.

- **Menu** keeps your game: it waits behind the menu, and "Back to my game" picks it up again.
  "New game" (or "Play!") starts over.
- **⚙️ Settings** changes helpers, speed, sound, board and rocks right away, mid-game. The game
  waits while it is open. Opponent, players and rocks per pocket are set from the menu.

## Helpers and fun (each can be turned off)

- **Arrows** show which way the rocks travel.
- **Good moves** puts a star on pockets that earn a free turn and a 💥 on steals.
- **Danger** puts ⚠️ on your pockets that could be stolen right now.
- **Where it lands**: point at a pocket to see each rock's drop numbered.
- **Fun effects**: a character runs across the screen on every steal (dinosaur,
  pirate, shark, alien... picked to suit the board), a rocket for free turns,
  sparkles in the stores, and Bunny/Fox/Owl/Dragon react in speech bubbles.
- **Sticker book**: 12 stickers to earn (beat each opponent, giant steal, three
  free turns in a row, comeback win...). Kept on this computer.

Whose turn it is shows in the player's colour (blue bottom, pink top): their
row glows, the other row fades, and a banner pops up when the turn changes.

## The opponents

| Level | Who | How it plays |
|-------|-----|--------------|
| Easy | Bunny 🐰 | The value net after only 300 games of self-play, picking moves with some randomness |
| Medium | Fox 🦊 | The fully trained value net, looking one move ahead |
| Hard | Owl 🦉 | The trained net plus a 4-move look-ahead search |
| Perfect | Dragon 🐉 | Alpha-beta search, 1.5 seconds per move |

Easy to Hard are **reinforcement learning**: a small neural network
(numpy, about 2.5k weights) learns "how good is this position?" by playing
itself thousands of times, with TD(lambda) updates in the style of TD-Gammon.
Saving the network at different points in training gives weaker and stronger
players.

Perfect is a **search**, not RL. In a game where both players can see
everything, looking ahead with alpha-beta is the most direct way to play best
moves. It searches deeper each move until its time runs out, and late in the
game it sees all the way to the end. (Kalah with 4 rocks has been solved, but
proving best play from the very first move takes huge endgame databases; this
Dragon is "practically perfect", not proven perfect.)

## Learn how the AI was trained

A short course that walks through the reinforcement-learning code, chapter by
chapter, mapped to Sutton & Barto: [docs/learn/](docs/learn/README.md).

## Developers

```
backend/    Python: rules (game.py), value net (net.py), opponents (agents.py),
            self-play training (train.py), web server (server.py)
frontend/   Svelte 5 + Vite app, served by the Python server once built
```

- Run the API alone: `uv run --project backend pockets`
- Frontend with hot reload: `cd frontend; npm run dev` (proxies `/api` to 8765)
- Retrain the net: `uv run --project backend pockets-train --games 30000`
  (about 15 minutes; writes `backend/src/pockets/weights/early.npz` and `final.npz`)
- Check the levels really get harder: `uv run --project backend pockets-ladder`
- Tests: `cd backend; uv run pytest`
- After changing the frontend, rebuild with `cd frontend; npm run build`
  (the launcher only builds when `frontend/dist` is missing)
