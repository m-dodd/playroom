"""Spark Valley's computer players: one rule-based player with skills switched on level by level.

Search can't plan through a many-seat auction, so the players follow the rules
good players use. They value a station by the extra towns it lets them light
(and run on cheap fuel), bid up to that worth and no further, buy only the fuel
they will burn, and wire the cheapest towns up to what their stations can light.

They only look at what a person at the table could see: everyone's stations,
towns and money, and the markets. The weaker levels slip (a random move),
misjudge what a station is worth, and wire too much or too little.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from itertools import combinations

from playroom.games.spark_valley.board import VALLEY
from playroom.games.spark_valley.rules import (
    AUCTION,
    FUEL,
    FUEL_KINDS,
    STATIONS,
    WIND,
    WIRING,
    Move,
    State,
    buyable,
    fuel_price,
    fuel_room,
    legal_moves,
    slot_price,
    station_capacity,
    towns_of,
    wiring_costs,
)

DEFAULT_FUEL_PRICE = 6  # when the market has none to price
MONEY_PER_EXTRA_TOWN = 25  # how much cash it takes to expect one more town this round


@dataclass(frozen=True)
class Skill:
    """What a level knows. Weaker levels slip more and judge stations worse."""

    slip: float = 0.0  # chance a decision is a random legal move or "end turn"
    worth_noise: float = 0.0  # random money added when judging a station: high = poor judge
    bid_factor: float = 1.0  # bids up to this share of a station's worth (1.0 = the full worth)
    growth: int = 1  # towns it will wire beyond what its stations can light
    fuel_smart: bool = True  # buys the cheapest fuel that lights its towns, not just any
    positional: bool = False  # likes towns with cheap lines onward; ends the wiring turn early if broke
    leader_aware: bool = False  # outbids the leader for a station the leader needs
    # How a station is valued (money per town lit, per town of room to grow, per fuel dollar).
    lit_value: float = 8.0
    room_value: float = 2.5
    fuel_weight: float = 1.3
    rich_above: int = 80  # cash beyond this has nothing better to do than buy stations and towns
    rich_share: float = 0.3  # share of the surplus cash a station is worth on top of its other worth
    surplus_step: int = 20  # each this much surplus cash lets a player wire one more town
    reserve: int = 8  # cash kept back from bidding, on top of the fuel bill


SKILLS: dict[str, Skill] = {
    "chick": Skill(slip=0.65, worth_noise=10, bid_factor=1.5, growth=3, fuel_smart=False),
    "bunny": Skill(slip=0.45, worth_noise=8, bid_factor=1.35, growth=2, fuel_smart=False),
    "turtle": Skill(slip=0.3, worth_noise=6, bid_factor=1.2, growth=2),
    "kitty": Skill(slip=0.18, worth_noise=5, bid_factor=1.1),
    "puppy": Skill(slip=0.08, worth_noise=4, bid_factor=1.05),
    "fox": Skill(slip=0.0, worth_noise=3),
    "owl": Skill(worth_noise=2, positional=True),
    # Measured 2026-12-11 with `spark-ladder --games 800` (a level's win share at a table with
    # three of the level below; 0.25 = no better, +-0.015): bunny 0.47, turtle 0.45, kitty 0.44,
    # puppy 0.48, fox 0.42, owl 0.31, lion 0.46, dragon 0.34. Lion and Dragon use values found by
    # letting the player play itself: a hill-climb on win share against the level below. Lion
    # values a town lit higher and spends cash beyond 61 at once; Dragon's second round of the
    # search counts fuel bills heavier, takes less of the surplus cash as worth, and bids a
    # little above worth.
    "lion": Skill(worth_noise=1, positional=True, leader_aware=True, lit_value=10.4, rich_above=61),
    "dragon": Skill(
        positional=True,
        leader_aware=True,
        lit_value=10.4,
        rich_above=61,
        rich_share=0.2,
        fuel_weight=1.97,
        bid_factor=1.14,
    ),
}


def _typical_fuel_price(state: State, fuel: int) -> int:
    return fuel_price(state, fuel, 1) or DEFAULT_FUEL_PRICE


class GridPlayer:
    """Chooses a move for whichever seat is to move, from what that seat could see."""

    def __init__(self, skill: Skill, seed: int | None = None) -> None:
        self.skill = skill
        self.rng = random.Random(seed)

    def choose(self, state: State) -> Move:
        """The move this player makes in `state`."""
        if state.phase == AUCTION:
            return self._auction_move(state)
        if state.phase == FUEL:
            return self._fuel_move(state)
        if state.phase == WIRING:
            return self._wiring_move(state)
        raise ValueError("the game is over")

    # ---------------------------------------------------------------- the auction

    def station_worth(self, state: State, seat: int, number: int) -> float:
        """What a station is worth to a seat, in money: towns lit, room to grow, fuel bills."""
        fuel, burn, _ = STATIONS[number]
        owned = state.stations[seat]
        after = sorted((*owned, number))[-3:]
        towns = len(towns_of(state, seat))
        want = max(towns + self.skill.growth + 1 + self._surplus_towns(state, seat), 2)
        before_cap, after_cap = station_capacity(owned), station_capacity(tuple(after))
        lit_gain = min(after_cap, want) - min(before_cap, want)
        room_gain = min(after_cap, 8) - min(before_cap, 8)
        fuel_bill = 0 if fuel == WIND else burn * _typical_fuel_price(state, fuel)
        wind_bonus = 3 if fuel == WIND else 0
        noise = self.rng.uniform(-1, 1) * self.skill.worth_noise
        rich_bonus = (
            self.skill.rich_share * max(0, state.money[seat] - self.skill.rich_above) if lit_gain > 0 else 0
        )
        skill = self.skill
        return (
            skill.lit_value * lit_gain + skill.room_value * room_gain - skill.fuel_weight * fuel_bill
            + wind_bonus + rich_bonus + noise
        )  # fmt: skip

    def _surplus_towns(self, state: State, seat: int) -> int:
        """Extra towns the seat can afford to chase because it holds more cash than it can use."""
        return max(0, (state.money[seat] - self.skill.rich_above) // self.skill.surplus_step)

    def _auction_move(self, state: State) -> Move:
        if state.station == 0:
            return self._pick_station(state)
        return self._bid_or_fold(state)

    def _pick_station(self, state: State) -> Move:
        seat = state.to_move
        moves = legal_moves(state)
        picks = [m for m in moves if m[0] == "pick"]
        if not picks:
            return ("pass",)
        must_buy = ("pass",) not in moves
        if self.rng.random() < self.skill.slip:
            return self.rng.choice(moves)
        scored = [(self.station_worth(state, seat, m[1]) - m[1], m) for m in picks]
        affordable = [
            (net, m)
            for net, m in scored
            if state.money[seat] - m[1] >= self._reserve(state, seat) or must_buy
        ]
        best_net, best_move = max(affordable or scored, key=lambda pair: pair[0])
        if best_net <= 0 and not must_buy:
            return ("pass",)
        return best_move

    def _max_bid(self, state: State, seat: int) -> int:
        worth = self.station_worth(state, seat, state.station) * self.skill.bid_factor
        if self.skill.leader_aware and seat != self._leader(state):
            worth += 2 if state.bidder == self._leader(state) else 0
        return int(min(worth, state.money[seat] - self._reserve(state, seat)))

    def _reserve(self, state: State, seat: int) -> int:
        """Cash kept back from bidding: enough fuel for the towns it already has."""
        if not self.skill.fuel_smart:
            return self.skill.reserve
        towns = len(towns_of(state, seat))
        missing = self._fuel_plan(state, seat, min(towns, station_capacity(state.stations[seat])))
        bill = sum(_typical_fuel_price(state, kind) * missing[kind] for kind in range(FUEL_KINDS))
        return self.skill.reserve + bill

    def _leader(self, state: State) -> int:
        return max(range(state.players), key=lambda s: (len(towns_of(state, s)), state.money[s]))

    def _bid_or_fold(self, state: State) -> Move:
        seat = state.to_move
        if self.rng.random() < self.skill.slip * 0.5:
            return self.rng.choice(legal_moves(state))
        ceiling = self._max_bid(state, seat)
        if state.bid >= ceiling:
            return ("fold",)
        step = 1 + (self.rng.random() < 0.5)
        return ("bid", min(ceiling, state.bid + step))

    # ---------------------------------------------------------------- fuel

    def _fuel_target(self, state: State, seat: int) -> int:
        """How many towns it plans to light this pay day, counting towns it expects to wire."""
        towns = len(towns_of(state, seat))
        expected_new = min(self.skill.growth + 1, state.money[seat] // MONEY_PER_EXTRA_TOWN)
        return min(station_capacity(state.stations[seat]), towns + expected_new)

    def _fuel_plan(self, state: State, seat: int, target: int) -> list[int]:
        """Units still to buy of each fuel, for the cheapest set of stations that lights `target` towns."""
        best: tuple[int, int, list[int]] | None = None
        owned = state.stations[seat]
        for size in range(len(owned) + 1):
            for chosen in combinations(owned, size):
                need = [0] * FUEL_KINDS
                for number in chosen:
                    kind, burn, _ = STATIONS[number]
                    if kind != WIND:
                        need[kind] += burn
                missing = [max(0, need[k] - state.fuel[seat][k]) for k in range(FUEL_KINDS)]
                cost = sum(_typical_fuel_price(state, k) * missing[k] for k in range(FUEL_KINDS))
                if not self.skill.fuel_smart:
                    cost = 0  # doesn't compare prices: takes the first plan that lights the most
                lit = min(target, station_capacity(chosen))
                if best is None or (-lit, cost) < best[:2]:
                    best = (-lit, cost, missing)
        return best[2] if best else [0] * FUEL_KINDS

    def _fuel_move(self, state: State) -> Move:
        seat = state.to_move
        if self.rng.random() < self.skill.slip * 0.6:
            return ("done",)
        legal = set(legal_moves(state))
        missing = self._fuel_plan(state, seat, self._fuel_target(state, seat))
        for kind in sorted(range(FUEL_KINDS), key=lambda k: -missing[k]):
            for count in range(min(missing[kind], fuel_room(state, seat, kind)), 0, -1):
                if ("buy", kind, count) in legal:
                    return ("buy", kind, count)
        return ("done",)

    # ---------------------------------------------------------------- wiring

    def _town_score(self, state: State, seat: int, town: int, cost: int) -> float:
        """Lower is better: the price, less a bonus for open towns one cheap line away."""
        score = float(cost)
        if self.skill.positional:
            nearby = sum(
                1
                for other, line in VALLEY.neighbours[town]
                if line <= 9 and slot_price(state, other) is not None
            )
            score -= 1.5 * nearby
        return score

    def _wiring_move(self, state: State) -> Move:
        seat = state.to_move
        towns = len(towns_of(state, seat))
        limit = station_capacity(state.stations[seat]) + self.skill.growth + self._surplus_towns(state, seat)
        options = {t: c for t, c in wiring_costs(state, seat).items() if c <= state.money[seat]}
        if self.rng.random() < self.skill.slip:
            return self.rng.choice([("city", t) for t in options] + [("done",)])
        if towns >= limit or not options:
            return ("done",)
        best = min(options, key=lambda t: self._town_score(state, seat, t, options[t]))
        return ("city", best)


def dragon_hint(state: State) -> Move:
    """The move behind the Hint button: what the strongest level would do here."""
    return GridPlayer(SKILLS["dragon"], seed=0).choose(state)


__all__ = ["SKILLS", "GridPlayer", "Skill", "buyable", "dragon_hint"]
