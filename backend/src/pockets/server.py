"""Web server: game API plus the built Svelte app, opened in the browser.

uv run pockets            # starts on http://127.0.0.1:8765 and opens it
"""

from __future__ import annotations

import argparse
import threading
import webbrowser
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from pockets.agents import LEVELS, PerfectPlayer, get_player
from pockets.game import BOARD_SIZE, State, move_previews, new_game, play, pockets_in_danger, winner

FRONTEND_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"

app = FastAPI(title="Pockets")


class StateModel(BaseModel):
    """A position as the browser sends and receives it."""

    board: list[int] = Field(min_length=BOARD_SIZE, max_length=BOARD_SIZE)
    to_move: int = Field(ge=0, le=1)

    def to_state(self) -> State:
        """Convert to the engine's immutable state."""
        return State(tuple(self.board), self.to_move)


class NewGameRequest(BaseModel):
    """Options for a fresh game."""

    rocks: int = Field(default=4, ge=1, le=8)
    first_player: int = Field(default=0, ge=0, le=1)


class MoveRequest(BaseModel):
    """A pocket picked by a human."""

    state: StateModel
    pocket: int


class ComputerRequest(BaseModel):
    """Ask the computer to choose."""

    state: StateModel
    level: str


def _state_json(state: State) -> dict:
    """Engine state -> JSON with the game-over details the UI shows."""
    return {
        "board": list(state.board),
        "to_move": state.to_move,
        "is_over": state.is_over,
        "winner": winner(state),
        "legal_moves": state.legal_moves(),
    }


@app.get("/api/levels")
def levels() -> list[dict]:
    """Difficulty levels for the picker."""
    return [{"key": lv.key, "name": lv.name, "blurb": lv.blurb} for lv in LEVELS]


@app.post("/api/new")
def new(request: NewGameRequest) -> dict:
    """Starting position."""
    return _state_json(new_game(request.rocks, request.first_player))


@app.post("/api/move")
def move(request: MoveRequest) -> dict:
    """Play a pocket; returns the new state plus a trace for the animation."""
    state = request.state.to_state()
    if request.pocket not in state.legal_moves():
        raise HTTPException(400, "That pocket can't be played right now.")
    result = play(state, request.pocket)
    return {
        "state": _state_json(result.state),
        "sow_path": result.sow_path,
        "capture": result.capture,
        "extra_turn": result.extra_turn,
        "sweep": result.sweep,
    }


@app.post("/api/computer")
def computer(request: ComputerRequest) -> dict:
    """The computer's choice of pocket at a difficulty level."""
    state = request.state.to_state()
    if state.is_over:
        raise HTTPException(400, "The game is over.")
    try:
        player = get_player(request.level)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    return {"pocket": player.choose(state)}


@app.post("/api/preview")
def preview(request: StateModel) -> dict:
    """What each legal move would do, and which pockets are in danger (kids' helpers)."""
    state = request.to_state()
    return {"moves": move_previews(state), "danger": pockets_in_danger(state)}


@app.post("/api/hint")
def hint(request: StateModel) -> dict:
    """The best move a quick deep search can find, for the hint button."""
    state = request.to_state()
    if state.is_over:
        raise HTTPException(400, "The game is over.")
    return {"pocket": PerfectPlayer(time_budget_seconds=0.6).choose(state)}


def _mount_frontend() -> None:
    """Serve the built Svelte app at /, or a friendly note if it isn't built."""
    if FRONTEND_DIST.exists():
        app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
        return

    @app.get("/", response_class=HTMLResponse)
    def not_built() -> str:
        return "<h1>Pockets</h1><p>Build the game first: <code>cd frontend; npm install; npm run build</code></p>"


_mount_frontend()


def main() -> None:
    """Start the server and open the game in the default browser."""
    parser = argparse.ArgumentParser(description="Play Pockets in your browser.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}"
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    print(f"Pockets is running at {url}  (close this window to stop)")
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
