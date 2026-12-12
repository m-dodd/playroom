"""Every game on the shelf. To add one, import its GAME here (docs/ADDING_A_GAME.md)."""

from __future__ import annotations

from playroom.core.game import GameDefinition
from playroom.games.checkers.definition import GAME as CHECKERS
from playroom.games.four_in_a_row.definition import GAME as FOUR_IN_A_ROW
from playroom.games.fox_and_geese.definition import GAME as FOX_AND_GEESE
from playroom.games.number_doors.definition import GAME as NUMBER_DOORS
from playroom.games.number_pairs.definition import GAME as NUMBER_PAIRS
from playroom.games.pockets.definition import GAME as POCKETS
from playroom.games.saltwind.definition import GAME as SALTWIND
from playroom.games.spark_valley.definition import GAME as SPARK_VALLEY

GAMES: dict[str, GameDefinition] = {
    game.key: game
    for game in (
        POCKETS,
        CHECKERS,
        FOUR_IN_A_ROW,
        NUMBER_DOORS,
        NUMBER_PAIRS,
        FOX_AND_GEESE,
        SALTWIND,
        SPARK_VALLEY,
    )
}
