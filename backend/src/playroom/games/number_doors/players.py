"""Number Doors' computer players.

Dice rule out the shared search, but the game is small: 9 doors can only be
open or closed 512 ways. So the strong players work out the chances exactly,
by dynamic programming over every set of closed doors (Sutton & Barto ch. 4:
the dice are the environment's moves, and a value is an average over them).

Skill at choosing doors matters surprisingly little: perfect play beats
"biggest door first" only 52-48. What matters most is spotting a way to make
the roll at all, which is the adding this game teaches. So every player can
also miss a way (`miss_rate`): it says it can't see one, and its turn ends.
Weaker animals miss more, most of all when the roll needs two or three doors.

    AnyWayPlayer        any way to make the roll
    BigDoorPlayer       opens the biggest door it can; big doors are hard to open later
    FewestDoorsPlayer   opens as few doors as it can, biggest first
    KeepGoingPlayer     picks the doors that give the best chance the next roll works
    LowScorePlayer      plays for the lowest score on average, all the way to the end
    WinPlayer           plays for the best chance to win: first, it keeps its score low
                        in the way that is hardest to beat; second, it only needs to get
                        under the first player's score. Never makes a mistake.
"""

from __future__ import annotations

import random
from functools import cache

from playroom.games.number_doors.rules import (
    GIVE_UP,
    ROLL,
    Move,
    State,
    door_numbers,
    roll_chances,
    score,
    total,
    uses_one_die,
    ways_to_make,
)


class _DoorPicker:
    """Rolls when it has to; otherwise picks among the ways to make the roll (or misses them)."""

    def __init__(self, miss_rate: float = 0.0) -> None:
        """miss_rate: chance of not seeing any way to make a roll that needs two doors or more.

        A roll one door can make (a 7 with the 7 closed) is missed a third as often.
        """
        self.miss_rate = miss_rate

    def choose(self, state: State) -> Move:
        """ROLL, the doors to open, or GIVE_UP."""
        if not state.dice:
            return ROLL
        closed = state.closed[state.to_move]
        ways = ways_to_make(sum(state.dice), closed)
        if self.misses(ways):
            return GIVE_UP
        return tuple(door_numbers(self.pick(state, closed, ways)))

    def misses(self, ways: tuple[int, ...]) -> bool:
        """Whether this time it fails to see any of the ways."""
        easiest = min(way.bit_count() for way in ways)
        chance = self.miss_rate / 3 if easiest == 1 else self.miss_rate
        return random.random() < chance

    def pick(self, state: State, closed: int, ways: tuple[int, ...]) -> int:
        """The way to open doors, as a bitmask."""
        raise NotImplementedError


class AnyWayPlayer(_DoorPicker):
    """Opens any doors that make the roll."""

    def pick(self, state: State, closed: int, ways: tuple[int, ...]) -> int:
        return random.choice(ways)


class BigDoorPlayer(_DoorPicker):
    """Opens the biggest door it can (then as few as it can)."""

    def pick(self, state: State, closed: int, ways: tuple[int, ...]) -> int:
        return max(ways, key=lambda way: (way.bit_length(), -way.bit_count()))


class FewestDoorsPlayer(_DoorPicker):
    """Opens as few doors as it can, the biggest ones first. The usual advice."""

    def pick(self, state: State, closed: int, ways: tuple[int, ...]) -> int:
        return ways[0]  # ways_to_make lists fewest doors first, then the biggest


class KeepGoingPlayer(_DoorPicker):
    """Looks one roll ahead: leaves the doors that are easiest to make a roll with."""

    def pick(self, state: State, closed: int, ways: tuple[int, ...]) -> int:
        return max(ways, key=lambda way: (keep_going_chance(closed & ~way, state.doors), way.bit_length()))


class LowScorePlayer(_DoorPicker):
    """Plays for the lowest score on average, looking all the way to the end of the turn."""

    def pick(self, state: State, closed: int, ways: tuple[int, ...]) -> int:
        return min(ways, key=lambda way: expected_score(closed & ~way, state.doors))


class WinPlayer(_DoorPicker):
    """Plays for the best chance to win against a perfect opponent."""

    def pick(self, state: State, closed: int, ways: tuple[int, ...]) -> int:
        return max(ways, key=lambda way: win_chance_after(state, closed & ~way))


# ---------------------------------------------------------------------------- the chances


def keep_going_chance(closed: int, doors: int) -> float:
    """The chance the next roll can be made with these doors (1.0 if they're all open)."""
    if closed == 0:
        return 1.0
    return sum(
        chance for roll, chance in roll_chances(uses_one_die(closed, doors)) if ways_to_make(roll, closed)
    )


@cache
def expected_score(closed: int, doors: int) -> float:
    """The average final score from here, rolling next, always picking the lowest-average way."""
    if closed == 0:
        return 0.0
    average = 0.0
    for roll, chance in roll_chances(uses_one_die(closed, doors)):
        ways = ways_to_make(roll, closed)
        best = min((expected_score(closed & ~way, doors) for way in ways), default=float(total(closed)))
        average += chance * best
    return average


def _result(my_score: int, target: int) -> float:
    """1 for under the target, 0.5 for level with it, 0 for over."""
    return 1.0 if my_score < target else 0.5 if my_score == target else 0.0


@cache
def second_player_value(closed: int, target: int, doors: int) -> float:
    """The second player's chance to win (a draw counts half), rolling next, needing under `target`."""
    average = 0.0
    for roll, chance in roll_chances(uses_one_die(closed, doors)):
        ways = ways_to_make(roll, closed)
        if not ways:
            average += chance * _result(total(closed), target)
        else:
            average += chance * max(_second_after(closed & ~way, target, doors) for way in ways)
    return average


def _second_after(closed: int, target: int, doors: int) -> float:
    """After opening doors: done if all open or under the target, else roll again."""
    left = total(closed)
    if closed == 0 or left < target:
        return _result(left, target)
    return second_player_value(closed, target, doors)


@cache
def first_player_value(closed: int, doors: int) -> float:
    """The first player's chance to win (a draw counts half) against a perfect second player."""
    if closed == 0:
        return _first_result(0, doors)
    average = 0.0
    for roll, chance in roll_chances(uses_one_die(closed, doors)):
        ways = ways_to_make(roll, closed)
        if not ways:
            average += chance * _first_result(total(closed), doors)
        else:
            average += chance * max(first_player_value(closed & ~way, doors) for way in ways)
    return average


def _first_result(final_score: int, doors: int) -> float:
    """The first player finishes on `final_score`: their chance once the second player has had a go."""
    every_door = (1 << doors) - 1
    return 1.0 - second_player_value(every_door, final_score, doors)


def win_chance_after(state: State, closed_after: int) -> float:
    """The mover's chance to win after leaving `closed_after`, for whichever turn they're on."""
    other = 1 - state.to_move
    if state.finished[other]:
        return _second_after(closed_after, score(state, other), state.doors)
    return first_player_value(closed_after, state.doors)


def win_chance(state: State) -> float:
    """The mover's chance to win right now (a draw counts half), playing perfectly from here."""
    closed = state.closed[state.to_move]
    if state.dice:
        ways = ways_to_make(sum(state.dice), closed)
        return max(win_chance_after(state, closed & ~way) for way in ways)
    other = 1 - state.to_move
    if state.finished[other]:
        return second_player_value(closed, score(state, other), state.doors)
    return first_player_value(closed, state.doors)
