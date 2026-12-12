"""Spark Valley's rules: buy power stations, fuel them, wire up towns, light them.

Each round has four parts, in this order:

  1. Auction   The seats take turns (best-connected first) putting a power
               station from the market up for auction. One station per seat.
  2. Fuel      Buy coal, oil, junk and atoms from the fuel market, last place first.
  3. Wiring    Pay to connect new towns to your network, last place first.
  4. Pay day   Burn fuel to light as many of your towns as your stations can;
               you are paid for each lit town. (Automatic: the best choice is made for you.)

Step 2 begins once someone has 7 towns (or the valley is full): a second company
may wire into a town, and the market shows six stations you can all bid on. The
game ends on pay day after someone wires their 13th (4 seats) or 15th (3 seats)
town: the most towns lit wins, then the most money.

A position is a frozen dataclass of tuples so search-free players can hash it.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace
from itertools import combinations

from playroom.games.spark_valley.board import TOWNS, cheapest_costs

# ------------------------------------------------------------------ constants

COAL, OIL, JUNK, ATOM, WIND = range(5)  # WIND: a station that needs no fuel
FUEL_KINDS = 4
FUEL_NAMES = ("coal", "oil", "junk", "atoms")

# station number -> (fuel, fuel burned per run, towns it can light). The number is
# also the opening price. Higher numbers light more towns for less fuel.
STATIONS: dict[int, tuple[int, int, int]] = {
    3: (OIL, 2, 1), 4: (COAL, 2, 1), 5: (JUNK, 2, 1), 6: (JUNK, 1, 1), 7: (OIL, 3, 2),
    8: (COAL, 3, 2), 9: (OIL, 1, 1), 10: (COAL, 2, 2), 11: (ATOM, 1, 2), 12: (OIL, 2, 2),
    13: (WIND, 0, 1), 14: (JUNK, 2, 2), 15: (COAL, 2, 3), 16: (OIL, 2, 3), 17: (ATOM, 1, 2),
    18: (WIND, 0, 2), 19: (JUNK, 2, 3), 20: (COAL, 3, 5), 21: (OIL, 2, 4), 22: (WIND, 0, 2),
    23: (ATOM, 1, 3), 24: (JUNK, 2, 4), 25: (COAL, 2, 5), 26: (OIL, 2, 5), 27: (WIND, 0, 3),
    28: (ATOM, 1, 4), 30: (JUNK, 3, 6), 31: (COAL, 3, 6), 32: (OIL, 3, 6), 33: (WIND, 0, 4),
    34: (ATOM, 1, 5), 35: (OIL, 1, 5), 36: (COAL, 3, 7), 38: (JUNK, 3, 7), 39: (ATOM, 1, 6),
    40: (OIL, 2, 6), 42: (COAL, 2, 6), 44: (WIND, 0, 5), 50: (WIND, 0, 6),
}  # fmt: skip
OPENING_MARKET = (3, 4, 5, 6, 7, 8, 9, 10)
LAST_STATION = 50  # goes at the very bottom of the deck
MAX_STATIONS = 3
FUEL_STORAGE_FACTOR = 2  # a station stores up to twice what one run burns

# Fuel market: prices from dearest to cheapest. Stock fills from the dear end, so
# the next unit you buy costs SLOTS[fuel][stock - 1].
_PLENTY = tuple(price for price in range(8, 0, -1) for _ in range(3))
SLOTS = (_PLENTY, _PLENTY, _PLENTY, (16, 14, 12, 10, 8, 7, 6, 5, 4, 3, 2, 1))
START_STOCK = (24, 18, 6, 2)
# New fuel each pay day: [seats][step] -> per fuel kind.
RESUPPLY = {3: {1: (4, 2, 1, 1), 2: (5, 3, 2, 1)}, 4: {1: (5, 3, 2, 1), 2: (6, 4, 3, 2)}}

START_MONEY = 50
# Pay for lighting 0, 1, 2... towns.
INCOME = (10, 22, 33, 44, 54, 64, 73, 82, 90, 98, 105, 112, 118, 124, 129, 134, 138, 142, 145, 148, 150)
FIRST_WIRE_PRICE = 10
SECOND_WIRE_PRICE = 15
STEP_TWO_TOWNS = 7
END_TOWNS = {3: 15, 4: 13}
MARKET_BUYABLE = {1: 4, 2: 6}  # stations you can pick, by step
MAX_ROUNDS = 40  # safety net: a game that drags on ends on pay day

AUCTION, FUEL, WIRING, OVER = "auction", "fuel", "wiring", "over"

Move = tuple  # ("pick", n) ("pass",) ("bid", n) ("fold",) ("buy", fuel, n) ("city", town) ("done",)


@dataclass(frozen=True)
class State:
    """Everything about one game. Seat 0 is the human at the screen."""

    players: int
    owners: tuple[tuple[int, ...], ...]  # per town: the seats wired into it
    money: tuple[int, ...]
    stations: tuple[tuple[int, ...], ...]  # per seat: station numbers
    fuel: tuple[tuple[int, ...], ...]  # per seat: units of each fuel held
    market: tuple[int, ...]  # station numbers, lowest first
    deck: tuple[int, ...]
    stock: tuple[int, ...]  # fuel units in the market
    step: int
    round: int
    order: tuple[int, ...]  # seats, first place first
    phase: str
    to_move: int
    # auction
    done: tuple[bool, ...]  # this round: bought or passed
    sold_any: bool
    station: int  # up for bidding, or 0
    bid: int
    bidder: int
    ring: tuple[int, ...]  # seats still in this bidding, in turn order from the chooser
    # fuel and wiring phases: how far down the reverse order we are
    turn_index: int
    # pay day
    lit: tuple[int, ...]  # towns each seat lit last pay day
    winner: int | None = None


# ------------------------------------------------------------------ small helpers


def _with(items: tuple, index: int, value) -> tuple:
    """A copy of `items` with one entry replaced."""
    return items[:index] + (value,) + items[index + 1 :]


def towns_of(state: State, seat: int) -> list[int]:
    """The towns a seat is wired into."""
    return [town for town, owners in enumerate(state.owners) if seat in owners]


def station_capacity(station_numbers: tuple[int, ...]) -> int:
    """How many towns these stations could light in one pay day, at most."""
    return sum(STATIONS[number][2] for number in station_numbers)


def fuel_room(state: State, seat: int, fuel: int) -> int:
    """How many more units of `fuel` this seat's stations can store."""
    return max(0, _storage(state, seat, fuel) - state.fuel[seat][fuel])


def fuel_price(state: State, fuel: int, count: int = 1) -> int | None:
    """What `count` units cost from the market now (None if there aren't that many)."""
    stock = state.stock[fuel]
    if count > stock or count < 1:
        return None
    return sum(SLOTS[fuel][stock - 1 - unit] for unit in range(count))


def buyable(state: State) -> tuple[int, ...]:
    """The stations that can be picked right now."""
    return state.market[: MARKET_BUYABLE[state.step]]


def end_towns(state: State) -> int:
    """How many towns end the game at this table."""
    return END_TOWNS[state.players]


def slot_price(state: State, town: int) -> int | None:
    """What it costs just to take a spot in `town` (None if full)."""
    taken = len(state.owners[town])
    if taken >= state.step:
        return None
    return FIRST_WIRE_PRICE if taken == 0 else SECOND_WIRE_PRICE


def wiring_costs(state: State, seat: int) -> dict[int, int]:
    """Every town this seat could wire into right now, with its total price (spot + lines)."""
    mine = set(towns_of(state, seat))
    lines = cheapest_costs(mine)
    costs = {}
    for town in range(TOWNS):
        spot = slot_price(state, town)
        if spot is not None and town not in mine:
            costs[town] = spot + lines[town]
    return costs


def best_pay_day(stations: tuple[int, ...], fuel: tuple[int, ...], towns: int) -> tuple[int, tuple[int, ...]]:
    """Which stations to run on pay day: (towns lit, fuel burned).

    Tries every subset of the seat's stations; lights the most towns, then
    burns the least fuel. (The player never needs to choose: more lit towns
    is always better, and saved fuel is the only tie-break that matters.)
    """
    best = (-1, 0, (0,) * FUEL_KINDS)
    for size in range(len(stations) + 1):
        for chosen in combinations(stations, size):
            need = [0] * FUEL_KINDS
            for number in chosen:
                kind, burn, _ = STATIONS[number]
                if kind != WIND:
                    need[kind] += burn
            if any(need[kind] > fuel[kind] for kind in range(FUEL_KINDS)):
                continue
            lit = min(towns, station_capacity(chosen))
            candidate = (lit, -sum(need), tuple(need))
            if candidate[:2] > best[:2]:
                best = candidate
    return best[0], best[2]


def turn_order(state_owners, stations: tuple[tuple[int, ...], ...], players: int) -> tuple[int, ...]:
    """First place = most towns, then the highest station number."""

    def key(seat: int):
        towns = sum(seat in owners for owners in state_owners)
        top = max(stations[seat], default=0)
        return (-towns, -top, seat)

    return tuple(sorted(range(players), key=key))


# ------------------------------------------------------------------ new game


def new_game(players: int = 4, first_player: int = 0, seed: int | None = None) -> State:
    """A fresh table. The first round's order starts at `first_player` and goes round."""
    rng = random.Random(seed)
    rest = [number for number in STATIONS if number not in OPENING_MARKET and number != LAST_STATION]
    rng.shuffle(rest)
    order = tuple((first_player + offset) % players for offset in range(players))
    return State(
        players=players,
        owners=((),) * TOWNS,
        money=(START_MONEY,) * players,
        stations=((),) * players,
        fuel=((0,) * FUEL_KINDS,) * players,
        market=OPENING_MARKET,
        deck=(*rest, LAST_STATION),
        stock=START_STOCK,
        step=1,
        round=1,
        order=order,
        phase=AUCTION,
        to_move=order[0],
        done=(False,) * players,
        sold_any=False,
        station=0,
        bid=0,
        bidder=-1,
        ring=(),
        turn_index=0,
        lit=(0,) * players,
    )


# ------------------------------------------------------------------ legal moves


def _auction_moves(state: State) -> list[Move]:
    seat = state.to_move
    if state.station == 0:
        picks = [("pick", number) for number in buyable(state) if number <= state.money[seat]]
        can_pass = state.round > 1 or not picks
        return [*reversed(picks), *([("pass",)] if can_pass else [])]
    low = state.bid + 1
    high = min(state.money[seat], state.bid + 30)
    return [*(("bid", amount) for amount in range(low, high + 1)), ("fold",)]


def _fuel_moves(state: State) -> list[Move]:
    seat = state.to_move
    moves: list[Move] = []
    for fuel in range(FUEL_KINDS):
        most = min(state.stock[fuel], fuel_room(state, seat, fuel))
        for count in range(1, most + 1):
            price = fuel_price(state, fuel, count)
            if price is not None and price <= state.money[seat]:
                moves.append(("buy", fuel, count))
    return [*moves, ("done",)]


def _wiring_moves(state: State) -> list[Move]:
    seat = state.to_move
    affordable = [
        ("city", town)
        for town, cost in sorted(wiring_costs(state, seat).items(), key=lambda t: t[1])
        if cost <= state.money[seat]
    ]
    return [*affordable, ("done",)]


def legal_moves(state: State) -> list[Move]:
    """Every move the seat to move may make (bids are listed up to 30 over the last)."""
    if state.phase == AUCTION:
        return _auction_moves(state)
    if state.phase == FUEL:
        return _fuel_moves(state)
    if state.phase == WIRING:
        return _wiring_moves(state)
    return []


def is_legal(state: State, move: Move) -> bool:
    """Like `move in legal_moves`, but any bid up to your money is fine."""
    if state.phase == AUCTION and state.station and move and move[0] == "bid":
        amount = move[1] if len(move) == 2 else None
        return isinstance(amount, int) and state.bid < amount <= state.money[state.to_move]
    return tuple(move) in {tuple(m) for m in legal_moves(state)}


# ------------------------------------------------------------------ the market


def _draw(market: tuple[int, ...], deck: tuple[int, ...]) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Turn over the top station of the deck into the market (if any is left)."""
    if not deck:
        return market, deck
    return tuple(sorted((*market, deck[0]))), deck[1:]


def _remove_from_market(state: State, number: int) -> State:
    market = tuple(n for n in state.market if n != number)
    market, deck = _draw(market, state.deck)
    return replace(state, market=market, deck=deck)


def _drop_outdated(state: State) -> tuple[State, list[int]]:
    """Stations numbered at or below the biggest network are too small to bother with: gone."""
    most_towns = max(len(towns_of(state, seat)) for seat in range(state.players))
    dropped = []
    while state.market and state.market[0] <= most_towns:
        dropped.append(state.market[0])
        state = _remove_from_market(state, state.market[0])
    return state, dropped


# ------------------------------------------------------------------ the auction


def _next_picker(state: State) -> int | None:
    for seat in state.order:
        if not state.done[seat]:
            return seat
    return None


def _pick(state: State, number: int) -> State:
    seat = state.to_move
    position = state.order.index(seat)
    ring = tuple(
        other
        for other in (*state.order[position:], *state.order[:position])
        if not state.done[other] and (other == seat or state.money[other] > number)
    )
    chosen = replace(state, station=number, bid=number, bidder=seat, ring=ring)
    return _after_bid(chosen, seat)


def _raise(state: State, amount: int) -> State:
    seat = state.to_move
    return _after_bid(replace(state, bid=amount, bidder=seat), seat)


def _fold(state: State) -> State:
    seat = state.to_move
    ring_without = tuple(other for other in state.ring if other != seat)
    return _after_bid(replace(state, ring=ring_without), seat, previous_ring=state.ring)


def _after_bid(state: State, last_actor: int, previous_ring: tuple[int, ...] | None = None) -> State:
    """Who bids next, or the bidding is over. Seats that can't outbid drop out."""
    ring = previous_ring or state.ring
    able = {seat for seat in state.ring if seat == state.bidder or state.money[seat] > state.bid}
    if len(able) <= 1:
        return _win_auction(replace(state, ring=(state.bidder,)))
    start = ring.index(last_actor)
    for offset in range(1, len(ring) + 1):
        candidate = ring[(start + offset) % len(ring)]
        if candidate in able and candidate != state.bidder:
            return replace(state, ring=tuple(seat for seat in ring if seat in able), to_move=candidate)
    return _win_auction(replace(state, ring=(state.bidder,)))


def _give_station(state: State, seat: int, number: int) -> tuple[State, int | None]:
    """The seat takes a station; with a full set of three, the lowest goes. Fuel beyond new storage is lost."""
    owned = tuple(sorted((*state.stations[seat], number)))
    replaced = None
    if len(owned) > MAX_STATIONS:
        replaced, owned = owned[0], owned[1:]
    stations = _with(state.stations, seat, owned)
    interim = replace(state, stations=stations)
    kept = tuple(min(held, _storage(interim, seat, kind)) for kind, held in enumerate(state.fuel[seat]))
    return replace(interim, fuel=_with(state.fuel, seat, kept)), replaced


def _storage(state: State, seat: int, fuel: int) -> int:
    """Most units of `fuel` this seat's stations can hold."""
    return sum(FUEL_STORAGE_FACTOR * STATIONS[n][1] for n in state.stations[seat] if STATIONS[n][0] == fuel)


def _win_auction(state: State) -> State:
    seat, number, price = state.bidder, state.station, state.bid
    state = replace(state, money=_with(state.money, seat, state.money[seat] - price))
    state, _ = _give_station(state, seat, number)
    state = _remove_from_market(state, number)
    state = replace(
        state, done=_with(state.done, seat, True), sold_any=True, station=0, bid=0, bidder=-1, ring=()
    )
    return _next_auction_turn(state)


def _next_auction_turn(state: State) -> State:
    picker = _next_picker(state)
    if picker is not None:
        return replace(state, to_move=picker)
    return _start_fuel(state)


def _pass(state: State) -> State:
    return _next_auction_turn(replace(state, done=_with(state.done, state.to_move, True)))


def _start_fuel(state: State) -> State:
    """Nobody left to pick: if no station sold, the cheapest goes; then fuel is bought, last place first."""
    if not state.sold_any and state.market:
        state = _remove_from_market(state, state.market[0])
    return replace(state, phase=FUEL, turn_index=0, to_move=state.order[-1])


# ------------------------------------------------------------------ fuel and wiring


def _buy_fuel(state: State, fuel: int, count: int) -> State:
    seat = state.to_move
    price = fuel_price(state, fuel, count)
    held = _with(state.fuel[seat], fuel, state.fuel[seat][fuel] + count)
    return replace(
        state,
        money=_with(state.money, seat, state.money[seat] - (price or 0)),
        fuel=_with(state.fuel, seat, held),
        stock=_with(state.stock, fuel, state.stock[fuel] - count),
    )


def _build_town(state: State, town: int) -> State:
    seat = state.to_move
    cost = wiring_costs(state, seat)[town]
    owners = _with(state.owners, town, (*state.owners[town], seat))
    return replace(state, owners=owners, money=_with(state.money, seat, state.money[seat] - cost))


def _finish_turn(state: State) -> State:
    """The seat is done: the next seat in reverse order, or (after fuel) the wiring phase."""
    index = state.turn_index + 1
    if index < state.players:
        return replace(state, turn_index=index, to_move=state.order[-1 - index])
    return replace(state, phase=WIRING, turn_index=0, to_move=state.order[-1])


# ------------------------------------------------------------------ pay day


def _maybe_step_two(state: State) -> State:
    """Step 2 starts when someone reaches 7 towns, or every town is taken (nobody could build)."""
    biggest = max(len(towns_of(state, seat)) for seat in range(state.players))
    full = all(len(owners) >= 1 for owners in state.owners)
    if state.step == 2 or not (biggest >= STEP_TWO_TOWNS or full):
        return state
    market, deck = state.market[1:], state.deck  # the lowest station is retired
    if len(market) > MARKET_BUYABLE[2]:
        deck = (*deck, market[-1])  # the dearest goes to the bottom of the deck
        market = market[: MARKET_BUYABLE[2]]
    return replace(state, step=2, market=market, deck=deck)


def _end_of_game(state: State) -> bool:
    biggest = max(len(towns_of(state, seat)) for seat in range(state.players))
    return biggest >= end_towns(state) or state.round >= MAX_ROUNDS


def _power_everyone(state: State) -> tuple[State, list[int], list[int], list[tuple[int, ...]]]:
    """Each seat lights what it can: burn fuel, collect pay. Returns the new state and what happened."""
    money, fuels = list(state.money), list(state.fuel)
    lit, income, burned = [], [], []
    for seat in range(state.players):
        towns = len(towns_of(state, seat))
        count, used = best_pay_day(state.stations[seat], state.fuel[seat], towns)
        fuels[seat] = tuple(held - spent for held, spent in zip(state.fuel[seat], used, strict=True))
        pay = INCOME[min(count, len(INCOME) - 1)]
        money[seat] += pay
        lit.append(count)
        income.append(pay)
        burned.append(used)
    return replace(state, money=tuple(money), fuel=tuple(fuels), lit=tuple(lit)), lit, income, burned


def _resupply(state: State) -> State:
    per_kind = RESUPPLY[state.players][state.step]
    stock = tuple(min(len(SLOTS[kind]), state.stock[kind] + per_kind[kind]) for kind in range(FUEL_KINDS))
    return replace(state, stock=stock)


def _turn_over_market(state: State) -> State:
    """Step 1: the dearest station goes to the bottom of the deck. Step 2: the cheapest is retired."""
    if not state.market:
        return state
    if state.step == 1 and state.deck:
        top = state.market[-1]
        market = tuple(n for n in state.market if n != top)
        market, deck = _draw(market, state.deck)
        return replace(state, market=market, deck=(*deck, top))
    return _remove_from_market(state, state.market[0])


def _pick_winner(state: State) -> int:
    return max(
        range(state.players), key=lambda s: (state.lit[s], state.money[s], len(towns_of(state, s)), -s)
    )


def _next_round(state: State) -> State:
    order = turn_order(state.owners, state.stations, state.players)
    return replace(
        state,
        round=state.round + 1,
        order=order,
        phase=AUCTION,
        to_move=order[0],
        done=(False,) * state.players,
        sold_any=False,
        station=0,
        bid=0,
        bidder=-1,
        ring=(),
        turn_index=0,
    )


def _pay_day(state: State) -> tuple[State, dict]:
    state, dropped = _drop_outdated(state)
    was_step = state.step
    state = _maybe_step_two(state)
    state, lit, income, burned = _power_everyone(state)
    events = {
        "pay_day": {
            "lit": lit,
            "income": income,
            "burned": [list(b) for b in burned],
            "dropped": dropped,
            "new_step": state.step != was_step,
        }
    }
    if _end_of_game(state):
        winner = _pick_winner(state)
        return replace(state, phase=OVER, winner=winner, to_move=winner), events | {"over": True}
    state = _turn_over_market(_resupply(state))
    return _next_round(state), events


# ------------------------------------------------------------------ the one entry point


def play(state: State, move: Move) -> tuple[State, dict]:
    """Make a move. Returns the new position and what happened (for the screen's log).

    Raises ValueError for a move that isn't allowed.
    """
    move = tuple(move)
    if state.winner is not None or not is_legal(state, move):
        raise ValueError(f"illegal move {move}")
    seat, name = state.to_move, move[0]
    events: dict = {"mover": seat, "move": list(move)}
    if name == "pick":
        return _pick(state, move[1]), events | {"picked": move[1]}
    if name == "bid":
        return _raise(state, move[1]), events | {"bid": move[1]}
    if name == "fold":
        return _fold(state), events | {"folded": True}
    if name == "pass":
        return _pass(state), events | {"passed": True}
    if name == "buy":
        price = fuel_price(state, move[1], move[2])
        return _buy_fuel(state, move[1], move[2]), events | {"fuel": [move[1], move[2], price]}
    if name == "city":
        cost = wiring_costs(state, seat)[move[1]]
        return _build_town(state, move[1]), events | {"built": move[1], "cost": cost}
    return _done(state, events)


def _done(state: State, events: dict) -> tuple[State, dict]:
    """The seat ends its fuel or wiring turn; the last seat's wiring turn triggers pay day."""
    if state.phase == WIRING and state.turn_index + 1 >= state.players:
        after, pay = _pay_day(state)
        return after, events | {"done": True} | pay
    return _finish_turn(state), events | {"done": True}


def apply(state: State, move: Move) -> State:
    """The position after `move` (Rules contract)."""
    return play(state, move)[0]


# ------------------------------------------------------------------ the Rules contract


class SparkValleyRules:
    """The contract the shared tools expect, for a many-seat game."""

    def to_move(self, state: State) -> int:
        return state.to_move

    def legal_moves(self, state: State) -> list[Move]:
        return legal_moves(state)

    def apply(self, state: State, move: Move) -> State:
        return apply(state, move)

    def winner(self, state: State) -> int | None:
        return state.winner

    def score(self, state: State, player: int) -> float:
        """Towns you could light now, plus a little for cash: a rough 'who's ahead'."""
        towns = len(towns_of(state, player))
        return min(towns, station_capacity(state.stations[player])) + state.money[player] / 100


RULES = SparkValleyRules()
