# Pockets 🪨

A mancala game (Kalah rules) for one or two players, with computer opponents
on a nine-step ladder from Chick to Dragon, lots of boards and lots of rocks.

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
- **Fun effects**: on every steal a character (dinosaur, pirate, shark, alien...
  picked to suit the board) runs, drops, swoops or pops up onto the robbed
  pocket, chomps it, and carries the rocks to the store. A rocket for free
  turns, sparkles in the stores, and the opponent reacts in speech bubbles.
- **Sticker book**: 17 stickers to earn (beat each of the nine opponents, giant
  steal, three free turns in a row, comeback win...). Kept on this computer.

Whose turn it is shows in the player's colour (blue bottom, pink top): their
row glows, the other row fades, and a banner pops up when the turn changes.

## The opponents

Easiest first. Each one wins about 60-80% of games against the one before it,
so children can climb one small step at a time. Beating one earns its sticker,
and the win card offers the next.

| # | Who | How it plays |
|---|-----|--------------|
| 1 | Chick 🐣 | Any pocket |
| 2 | Bunny 🐰 | The value net after only 300 games of self-play, with some randomness |
| 3 | Turtle 🐢 | Always takes a free turn; otherwise any pocket |
| 4 | Kitty 🐱 | Free turns, and the biggest steal it can see |
| 5 | Puppy 🐶 | Free turns, steals, and moves its rocks out of danger |
| 6 | Fox 🦊 | The fully trained value net, looking one move ahead |
| 7 | Owl 🦉 | The trained net plus a 2-move look-ahead search |
| 8 | Lion 🦁 | The trained net plus a 4-move look-ahead search |
| 9 | Dragon 🐉 | Alpha-beta search, 1.5 seconds per move |

Turtle, Kitty and Puppy are simple rule players: each knows one more of the
tricks the helpers teach. Bunny and Fox to Lion are **reinforcement learning**: a small neural network
(numpy, about 2.5k weights) learns "how good is this position?" by playing
itself thousands of times, with TD(lambda) updates in the style of TD-Gammon.
Saving the network at different points in training gives weaker and stronger
players.

Dragon is a **search**, not RL. In a game where both players can see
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
