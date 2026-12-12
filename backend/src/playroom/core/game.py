"""The contract every game in the playroom implements.

Two parts, kept apart on purpose:

`Rules` is the game itself: what a position is, which moves are legal, what a
move does, who won, and how good a position looks. Search, computer players
and the ladder only ever talk to this, so they work for every game. In
reinforcement-learning terms it is a perfect *model* of the environment
(Sutton & Barto §8.1): deterministic, known, and free to query.

`GameDefinition` wraps the rules for the web: how positions and moves travel
as JSON, what the screen needs to animate a move, the kids' helpers, and the
difficulty levels. The server builds one set of routes per definition.

Adding a game = write one `Rules` class + one `GameDefinition` and register it
in `playroom.games`. See docs/ADDING_A_GAME.md.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

DRAW = -1  # what `winner` returns for a tie


class Rules[State: Hashable, Move](Protocol):
    """A two-player game.

    Players are 0 and 1. `apply` is deterministic, except in a game with dice
    (Number Doors), where a roll is random. Search assumes both players see
    everything and nothing is left to chance; a game with dice or hidden cards
    (Number Pairs) can't use it and brings its own players. States must be immutable and hashable: search keeps
    a table of positions it has already scored.
    """

    def to_move(self, state: State) -> int:
        """Whose turn it is. May be the same player twice in a row (free turns)."""
        ...

    def legal_moves(self, state: State) -> Sequence[Move]:
        """Every move the player to move may make. Empty once the game is over.

        Put the most promising moves first if you can (captures, free turns):
        alpha-beta search prunes far more when good moves come early.
        """
        ...

    def apply(self, state: State, move: Move) -> State:
        """The position after `move`. Never changes `state` itself."""
        ...

    def winner(self, state: State) -> int | None:
        """0 or 1 for the winner, DRAW for a tie, None while the game goes on."""
        ...

    def score(self, state: State, player: int) -> float:
        """How good the position looks for `player`: positive is good, 0 is even.

        A hand-written guess (material, rocks in the store...). Search uses it
        where it stops looking ahead, and to prefer bigger wins.
        """
        ...


@dataclass(frozen=True)
class Level:
    """One difficulty level: a key the browser sends, and how to build the player.

    Names, faces and blurbs live in the frontend; this side only knows how
    the level plays.
    """

    key: str
    how_it_plays: str
    build: Callable[[], Any]  # () -> a player with .choose(state) -> move


@dataclass(frozen=True)
class GameDefinition[State, Move]:
    """Everything the web server needs to offer a game.

    Attributes:
        key: URL name, e.g. "checkers" -> /api/checkers/...
        title: shown in logs and the API listing.
        rules: the game itself.
        levels: computer opponents, weakest first.
        new_game: options from the browser (dict) -> starting position.
        state_from_json / state_to_json: positions over the wire. state_to_json
            should include what the screen needs: legal moves, winner...
        move_from_json / move_to_json: moves over the wire.
        describe_move: (state, move) -> what happened, for the animation.
            Must include "state": the new position as JSON.
        helpers: state -> hints for children (good moves, pieces in danger).
        hint_seconds: thinking time for the Hint button.
        hint_player: builds the player behind the Hint button. By default a
            deep search for `hint_seconds`; a game with dice, which search
            can't plan through, brings its own.
    """

    key: str
    title: str
    rules: Rules[State, Move]
    levels: Sequence[Level]
    new_game: Callable[[dict], State]
    state_from_json: Callable[[dict], State]
    state_to_json: Callable[[State], dict]
    move_from_json: Callable[[Any], Move]
    move_to_json: Callable[[Move], Any]
    describe_move: Callable[[State, Move], dict]
    helpers: Callable[[State], dict]
    hint_seconds: float = 0.6
    hint_player: Callable[[], Any] | None = None
    opening_plies: int = 2  # random moves before each ladder game; 0 where dice vary games already
    # Checks a human's move. By default "is it in legal_moves?"; a game whose moves
    # can't all be listed (Saltwind's trade offers: any cards for any cards) brings its own.
    is_legal: Callable[[State, Move], bool] | None = None
    # A game whose computer players come in styles: "lion:builder" is the Lion level
    # wearing the "builder" style. Called as styled_player(level_key, style_key).
    styled_player: Callable[[str, str], Any] | None = None

    def allows(self, state: State, move: Move) -> bool:
        """May the player to move play `move` here?"""
        if self.is_legal is not None:
            return self.is_legal(state, move)
        return move in self.rules.legal_moves(state)

    def level(self, key: str) -> Level:
        """Look up a level by key; ValueError if there is no such level."""
        for level in self.levels:
            if level.key == key:
                return level
        base, _, style = key.partition(":")
        if style and self.styled_player is not None:
            plain = self.level(base)
            build_styled = self.styled_player
            return Level(key, f"{plain.how_it_plays} ({style})", lambda: build_styled(base, style))
        raise ValueError(f"{self.key} has no level {key!r}")
