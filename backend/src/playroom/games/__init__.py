"""Every game on the shelf. To add one, import its GAME here (docs/ADDING_A_GAME.md)."""

from __future__ import annotations

from playroom.core.game import GameDefinition
from playroom.games.checkers.definition import GAME as CHECKERS
from playroom.games.pockets.definition import GAME as POCKETS

GAMES: dict[str, GameDefinition] = {game.key: game for game in (POCKETS, CHECKERS)}
