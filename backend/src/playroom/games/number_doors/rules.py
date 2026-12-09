"""Number Doors: roll the dice, open doors that add up to the roll.

Each player has their own row of doors, numbered 1 to 9 (or 1 to 6 in the
little box). Players take one long turn each:

    roll        two dice; one die once every door above 6 is open (the
                little box always uses one die)
    open        open any doors still closed that add up to the roll:
                a 7 could be the 7, or 3 + 4, or 1 + 2 + 4
    again       roll again, and keep going...
    stuck       ...until the roll can't be made. Your turn is over; your
                score is the doors still closed, added up
    I'm stuck   a player who can't see a way may say so, and that ends
                their turn too (the screen then shows the way they missed)
    all open    opening every door scores 0, the best there is
    win         the lower score wins; the same score is a draw. The second
                player wins the moment they get below the first player's
                score, so they don't have to keep rolling

Dice make this the one game here with luck in it: `apply` is random when the
move is a roll. Search can't plan through dice, so the computer players for
this game work out chances instead (see players.py).
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from functools import cache

from playroom.core.game import DRAW

ROLL: tuple[int, ...] = ()  # the move "roll the dice"
GIVE_UP: tuple[int, ...] = (0,)  # the move "I can't see a way"; any other move is the doors to open
BOX_SIZES = {"little": 6, "classic": 9}
ONE_DIE_ABOVE = 6  # with no door above 6 still closed, roll one die

Move = tuple[int, ...]


@dataclass(frozen=True)
class State:
    """A position.

    closed:    each player's doors still closed, as a bitmask (bit d-1 = door d)
    to_move:   whose turn it is
    dice:      the roll waiting to be used; () = the player must roll
    finished:  whose turn is over
    doors:     how many doors in each box (6 or 9)
    """

    closed: tuple[int, int]
    to_move: int
    dice: tuple[int, ...] = ()
    finished: tuple[bool, bool] = (False, False)
    doors: int = 9


def new_game(first_player: int = 0, doors: int = 9) -> State:
    """Every door closed; the first player rolls."""
    every_door = (1 << doors) - 1
    return State((every_door, every_door), first_player, (), (False, False), doors)


# ---------------------------------------------------------------------------- counting


def door_numbers(mask: int) -> list[int]:
    """The doors in a bitmask, smallest first."""
    return [bit + 1 for bit in range(mask.bit_length()) if mask >> bit & 1]


def total(mask: int) -> int:
    """The doors in a bitmask, added up: a player's score while their turn lasts."""
    return sum(door_numbers(mask))


def uses_one_die(closed: int, doors: int) -> bool:
    """One die for the little box, or once every door above 6 is open."""
    return doors <= ONE_DIE_ABOVE or closed >> ONE_DIE_ABOVE == 0


@cache
def roll_chances(one_die: bool) -> tuple[tuple[int, float], ...]:
    """Every total the dice can show, and how likely it is.

    Two dice make 7 six ways out of 36 and 2 or 12 only one way each: the
    middle numbers come up far more often.
    """
    if one_die:
        return tuple((face, 1 / 6) for face in range(1, 7))
    ways = {}
    for first in range(1, 7):
        for second in range(1, 7):
            ways[first + second] = ways.get(first + second, 0) + 1
    return tuple((roll, count / 36) for roll, count in sorted(ways.items()))


@cache
def ways_to_make(target: int, closed: int) -> tuple[int, ...]:
    """Every set of closed doors that adds up to `target`, as bitmasks.

    Fewest doors first, then the ones using the biggest door: the order a
    good player would think of them in.
    """
    found = []

    def search(remaining: int, smallest_door: int, chosen: int) -> None:
        if remaining == 0:
            found.append(chosen)
            return
        for door in range(smallest_door, remaining + 1):
            if closed >> (door - 1) & 1:
                search(remaining - door, door + 1, chosen | 1 << (door - 1))

    search(target, 1, 0)
    return tuple(sorted(found, key=lambda mask: (mask.bit_count(), -mask.bit_length())))


def mask_of(doors: Move) -> int:
    """Door numbers -> bitmask."""
    mask = 0
    for door in doors:
        mask |= 1 << (door - 1)
    return mask


# ---------------------------------------------------------------------------- playing


def score(state: State, player: int) -> int:
    """Doors still closed, added up. Lower is better."""
    return total(state.closed[player])


def legal_moves(state: State) -> list[Move]:
    """Roll; or a way to open doors for the roll, or give up. Empty once the game is over."""
    if winner(state) is not None:
        return []
    if not state.dice:
        return [ROLL]
    return [*door_choices(state), GIVE_UP]


def door_choices(state: State) -> list[Move]:
    """Every way to make the roll with the mover's closed doors."""
    closed = state.closed[state.to_move]
    return [tuple(door_numbers(way)) for way in ways_to_make(sum(state.dice), closed)]


def random_dice(state: State) -> tuple[int, ...]:
    """A fair roll for the player to move: one die or two."""
    count = 1 if uses_one_die(state.closed[state.to_move], state.doors) else 2
    return tuple(random.randint(1, 6) for _ in range(count))


def apply(state: State, move: Move) -> State:
    """Roll (randomly), open doors, or give up."""
    if move == ROLL:
        return roll(state, random_dice(state))
    if move == GIVE_UP:
        return end_turn(state)
    return open_doors(state, move)


def roll(state: State, dice: tuple[int, ...]) -> State:
    """These dice come up. If no doors add up to them, the turn is over."""
    closed = state.closed[state.to_move]
    if not ways_to_make(sum(dice), closed):
        return end_turn(state)
    return State(state.closed, state.to_move, dice, state.finished, state.doors)


def open_doors(state: State, doors: Move) -> State:
    """Open these doors. All open, or below the first player's score as second: turn over."""
    player = state.to_move
    closed = list(state.closed)
    closed[player] &= ~mask_of(doors)
    after = State((closed[0], closed[1]), player, (), state.finished, state.doors)
    other = 1 - player
    beat_them = after.finished[other] and score(after, player) < score(after, other)
    if closed[player] == 0 or beat_them:
        return end_turn(after)
    return after


def end_turn(state: State) -> State:
    """This player's turn is over: the other player's starts, if they haven't had it."""
    finished = list(state.finished)
    finished[state.to_move] = True
    other = 1 - state.to_move
    next_player = state.to_move if finished[other] else other
    return State(state.closed, next_player, (), (finished[0], finished[1]), state.doors)


def winner(state: State) -> int | None:
    """The lower score once both turns are over; DRAW if they're the same."""
    if not all(state.finished):
        return None
    first, second = score(state, 0), score(state, 1)
    return DRAW if first == second else 0 if first < second else 1


class NumberDoorsRules:
    """The game for the computer players and the ladder. `apply` is random for a roll."""

    def to_move(self, state: State) -> int:
        return state.to_move

    def legal_moves(self, state: State) -> list[Move]:
        return legal_moves(state)

    def apply(self, state: State, move: Move) -> State:
        return apply(state, move)

    def winner(self, state: State) -> int | None:
        return winner(state)

    def score(self, state: State, player: int) -> float:
        """How far ahead `player` is: the other player's doors minus mine."""
        return float(score(state, 1 - player) - score(state, player))


RULES = NumberDoorsRules()
