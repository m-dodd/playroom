"""Number Doors as the web server sees it: levels, JSON, what a roll did, helpers."""

from __future__ import annotations

from playroom.core.game import GameDefinition, Level
from playroom.games.number_doors.players import (
    AnyWayPlayer,
    BigDoorPlayer,
    FewestDoorsPlayer,
    KeepGoingPlayer,
    LowScorePlayer,
    WinPlayer,
    keep_going_chance,
    win_chance,
)
from playroom.games.number_doors.rules import (
    BOX_SIZES,
    GIVE_UP,
    ROLL,
    RULES,
    Move,
    State,
    door_choices,
    door_numbers,
    end_turn,
    legal_moves,
    mask_of,
    new_game,
    open_doors,
    random_dice,
    roll,
    roll_chances,
    score,
    uses_one_die,
    ways_to_make,
    winner,
)

# Weakest first. Score of each against the one before it (1.00 = wins every
# game), measured 2026-12-08 with `playroom-ladder doors --games 6000`:
#   bunny 0.60, turtle 0.58, kitty 0.56, puppy 0.57, fox 0.57, owl 0.58,
#   lion 0.56, dragon 0.53; dragon against chick 0.97.
# Dice keep every step gentle: perfect choices beat "biggest door first" only
# 52-48. Missing a sum that could be made is what loses games, so that is what
# the levels mostly differ in (see players.py).
LEVELS = [
    Level("chick", "any way; misses 80% of sums", lambda: AnyWayPlayer(0.8)),
    Level("bunny", "biggest door; misses 60%", lambda: BigDoorPlayer(0.6)),
    Level("turtle", "biggest door; misses 45%", lambda: BigDoorPlayer(0.45)),
    Level("kitty", "fewest doors; misses 33%", lambda: FewestDoorsPlayer(0.33)),
    Level("puppy", "best chance the next roll works; misses 23%", lambda: KeepGoingPlayer(0.23)),
    Level("fox", "lowest score on average; misses 15%", lambda: LowScorePlayer(0.15)),
    Level("owl", "lowest score on average; misses 8%", lambda: LowScorePlayer(0.08)),
    Level("lion", "best chance to win; misses 3%", lambda: WinPlayer(0.03)),
    Level("dragon", "best chance to win; never misses", lambda: WinPlayer()),
]


def _new_game(options: dict) -> State:
    """Options: first_player (0 or 1), box ("little" 1-6 or "classic" 1-9)."""
    first_player = int(options.get("first_player", 0))
    if first_player not in (0, 1):
        raise ValueError("first_player must be 0 or 1")
    box = options.get("box", "classic")
    if box not in BOX_SIZES:
        raise ValueError(f"box must be one of {sorted(BOX_SIZES)}")
    return new_game(first_player, BOX_SIZES[box])


def _state_from_json(data: dict) -> State:
    """{"closed": [[doors], [doors]], "to_move", "dice", "finished", "doors"} -> State."""
    doors = int(data.get("doors", 9))
    if doors not in BOX_SIZES.values():
        raise ValueError("a box has 6 or 9 doors")
    closed = tuple(mask_of(tuple(int(door) for door in player_doors)) for player_doors in data["closed"])
    dice = tuple(int(face) for face in data.get("dice", []))
    finished = tuple(bool(done) for done in data.get("finished", [False, False]))
    to_move = int(data["to_move"])
    if (
        len(closed) != 2
        or any(mask >> doors for mask in closed)
        or len(finished) != 2
        or to_move not in (0, 1)
        or len(dice) > 2
        or any(not 1 <= face <= 6 for face in dice)
    ):
        raise ValueError("two players' doors, up to two dice of 1-6, and to_move 0 or 1")
    return State((closed[0], closed[1]), to_move, dice, (finished[0], finished[1]), doors)


def _state_to_json(state: State) -> dict:
    """State -> JSON, with scores, the ways to make the roll, and the result."""
    result = winner(state)
    return {
        "closed": [door_numbers(mask) for mask in state.closed],
        "to_move": state.to_move,
        "dice": list(state.dice),
        "finished": list(state.finished),
        "doors": state.doors,
        "scores": [score(state, 0), score(state, 1)],
        "one_die": uses_one_die(state.closed[state.to_move], state.doors),
        "is_over": result is not None,
        "winner": result,
        "legal_moves": [list(move) for move in legal_moves(state)],
    }


def _describe_move(state: State, move: Move) -> dict:
    """What a move did, for the animation. Every move gives the same fields:

    dice       the dice in play (just rolled, for a roll)
    stuck      a roll no doors could make: the turn is over
    opened     the doors just opened
    gave_up    the player said they couldn't see a way...
    missed     ...and these were the ways they could have made it
    all_open   every one of the mover's doors is open
    turn_over  the mover's turn has ended
    """
    dice, opened, missed = state.dice, [], []
    if move == ROLL:
        dice = random_dice(state)
        after = roll(state, dice)
    elif move == GIVE_UP:
        missed = [list(way) for way in door_choices(state)]
        after = end_turn(state)
    else:
        opened = list(move)
        after = open_doors(state, move)
    return {
        "state": _state_to_json(after),
        "dice": list(dice),
        "stuck": move == ROLL and not after.dice,
        "opened": opened,
        "gave_up": move == GIVE_UP,
        "missed": missed,
        "all_open": after.closed[state.to_move] == 0,
        "turn_over": after.finished != state.finished,
    }


def _helpers(state: State) -> dict:
    """What a child can learn from: which rolls work, and how each choice leaves the next roll.

    rolls:       every total the dice can show, how likely it is, and whether
                 the doors still closed can make it
    keep_going:  for each way to make the roll (in legal_moves order, which
                 ends with giving up), the chance the next roll can still be
                 made afterwards
    win_chance:  the mover's chance to win, playing perfectly from here
    """
    if winner(state) is not None:
        return {"rolls": [], "keep_going": [], "win_chance": None}
    closed = state.closed[state.to_move]
    rolls = [
        {"total": total, "chance": chance, "can": bool(ways_to_make(total, closed))}
        for total, chance in roll_chances(uses_one_die(closed, state.doors))
    ]
    choices = door_choices(state) if state.dice else []
    keep_going = [keep_going_chance(closed & ~mask_of(way), state.doors) for way in choices]
    return {"rolls": rolls, "keep_going": keep_going, "win_chance": win_chance(state)}


GAME = GameDefinition(
    key="doors",
    title="Number Doors",
    rules=RULES,
    levels=LEVELS,
    new_game=_new_game,
    state_from_json=_state_from_json,
    state_to_json=_state_to_json,
    move_from_json=lambda move: tuple(sorted(int(door) for door in move)),
    move_to_json=list,
    describe_move=_describe_move,
    helpers=_helpers,
    hint_player=WinPlayer,
    opening_plies=0,  # the dice make every game different already
)
