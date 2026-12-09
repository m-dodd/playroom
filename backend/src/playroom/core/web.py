"""The web API, written once for every game.

For a game with key "checkers" this makes:

    GET  /api/checkers/levels      level keys, weakest first
    POST /api/checkers/new         {options}               -> state
    POST /api/checkers/move        {state, move}           -> what happened (incl. new state)
    POST /api/checkers/computer    {state, level}          -> {move}
    POST /api/checkers/hint        {state}                 -> {move}
    POST /api/checkers/helpers     {state}                 -> kids' hints

The server keeps no game in memory: the browser sends the position with
every request. Simple, and a restart never loses a game.
"""

from __future__ import annotations

from functools import cache
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from playroom.core.game import GameDefinition
from playroom.core.players import DeepSearchPlayer


class NewGameRequest(BaseModel):
    """Options for a fresh game (each game reads the ones it knows)."""

    options: dict[str, Any] = {}


class StateRequest(BaseModel):
    """A position, in the game's own JSON form."""

    state: dict[str, Any]


class MoveRequest(StateRequest):
    """A move a human picked."""

    move: Any


class ComputerRequest(StateRequest):
    """Ask a computer level to pick."""

    level: str


def make_router(game: GameDefinition) -> APIRouter:
    """All of a game's routes, under /api/<game.key>."""
    router = APIRouter(prefix=f"/api/{game.key}", tags=[game.key])

    @cache
    def player_for(level_key: str):
        """Build each level's player once (loading a net is slow), then reuse it."""
        return game.level(level_key).build()

    def read_state(request: StateRequest, must_be_running: bool = True):
        """Browser JSON -> engine state, with a 400 for anything malformed."""
        try:
            state = game.state_from_json(request.state)
        except (KeyError, TypeError, ValueError) as error:
            raise HTTPException(400, f"Bad position: {error}") from error
        if must_be_running and game.rules.winner(state) is not None:
            raise HTTPException(400, "The game is over.")
        return state

    @router.get("/levels")
    def levels() -> list[dict]:
        return [{"key": level.key, "how_it_plays": level.how_it_plays} for level in game.levels]

    @router.post("/new")
    def new(request: NewGameRequest) -> dict:
        try:
            return game.state_to_json(game.new_game(request.options))
        except (TypeError, ValueError) as error:
            raise HTTPException(400, str(error)) from error

    @router.post("/move")
    def move(request: MoveRequest) -> dict:
        state = read_state(request)
        try:
            chosen = game.move_from_json(request.move)
        except (TypeError, ValueError) as error:
            raise HTTPException(400, f"Bad move: {error}") from error
        if chosen not in game.rules.legal_moves(state):
            raise HTTPException(400, "That move isn't allowed right now.")
        return game.describe_move(state, chosen)

    @router.post("/computer")
    def computer(request: ComputerRequest) -> dict:
        state = read_state(request)
        try:
            player = player_for(request.level)
        except ValueError as error:
            raise HTTPException(400, str(error)) from error
        return {"move": game.move_to_json(player.choose(state))}

    @cache
    def hint_player():
        """The game's own hint player, or a deep search."""
        if game.hint_player is not None:
            return game.hint_player()
        return DeepSearchPlayer(game.rules, game.hint_seconds)

    @router.post("/hint")
    def hint(request: StateRequest) -> dict:
        state = read_state(request)
        return {"move": game.move_to_json(hint_player().choose(state))}

    @router.post("/helpers")
    def helpers(request: StateRequest) -> dict:
        return game.helpers(read_state(request, must_be_running=False))

    return router
