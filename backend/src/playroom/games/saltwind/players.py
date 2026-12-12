"""Saltwind's computer players: one rule-based player, with skills switched on level by level.

Search can't plan through dice, hidden cards and three rivals, so the players
follow the rules good players use, in order: take the best corners at the
start, build towns and villages whenever you can, aim trails at the next good
spot, save up for one thing at a time (the *goal*), trade what the goal doesn't
need for what it does, and hit the leader with the storm.

The players only look at what a person at the table could see: their own hand,
everyone's buildings, how many cards each rival holds, and points on show.
The weaker levels miss spots, waste turns, and skip the clever parts.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace

from playroom.games.saltwind.board import ANY, LAGOON, PIPS, RESOURCES
from playroom.games.saltwind.rules import (
    ANSWER,
    CAPTAIN,
    CHART_COST,
    DISCARD,
    FLEET_MIN,
    FREE_TRAILS,
    HAND_LIMIT,
    MAIN,
    PARTNER,
    ROLL,
    SETUP_TRAIL,
    SETUP_VILLAGE,
    STORM,
    TOWN_COST,
    TOWN_PIECES,
    TRAIL_COST,
    TRAIL_PIECES,
    VILLAGE_COST,
    VILLAGE_PIECES,
    WIN_POINTS,
    Hand,
    Move,
    State,
    board,
    covers,
    is_legal,
    legal_moves,
    longest_trail,
    one_of,
    production,
    public_points,
    subtract,
    town_spots,
    towns,
    trade_rate,
    trail_spots,
    trails,
    village_spots,
    villages,
)

# How much each resource is worth early on. Grain and timber/clay build villages;
# stone and grain build towns; fish only villages and charts.
RESOURCE_WEIGHT = (1.0, 1.0, 0.85, 1.05, 0.95)
NEW_RESOURCE_BONUS = 0.35  # per pip: a resource you don't make yet is worth more
LEADER_DANGER = WIN_POINTS - 2  # don't trade with someone this close to winning


@dataclass(frozen=True)
class Skill:
    """What a level knows. Weaker levels turn off the later skills."""

    spot_noise: float = 0.0  # random pips added when judging a corner: high = picks poor spots
    slip: float = 0.0  # chance a turn's decision is a random build or "end turn"
    bank_trades: bool = True  # trades 4:1 (or at a harbor) for what it needs
    plays_charts: bool = True  # plays captains, bounty, embargo, trailblazers well
    smart_storm: bool = True  # puts the storm on the leader's best tile
    offers: int = 1  # trade offers to the other players per turn
    careful_answers: bool = True  # only takes trades that help it, never helps the leader
    plans: bool = True  # chooses its goal by what's nearest; chases the longest trail
    hand_care: bool = False  # ends its turn holding 7 cards or fewer, so a 7 can't halve its hand


@dataclass(frozen=True)
class Style:
    """A personality: the same skill, pointed at a different way to win.

    Styles only reweight choices the player already makes, so any level can wear
    any style. The level says how well it plays; the style says what it likes.
    """

    weights: tuple[float, ...] = (1.0, 1.0, 1.0, 1.0, 1.0)  # how much it prizes each resource's corners
    town_first: bool = False  # saves for towns whenever it has a village to upgrade
    trail_first: bool = False  # lays a trail whenever it can afford one, longest trail first
    chart_first: bool = False  # buys a chart whenever it can afford one
    storm_hunter: bool = False  # plays every captain it holds and robs whoever is ahead


# Weights run timber, clay, fish, grain, stone.
STYLES = {
    "balanced": Style(),
    "builder": Style(weights=(0.9, 0.9, 0.9, 1.3, 1.4), town_first=True),
    "roadhog": Style(weights=(1.3, 1.3, 0.9, 1.0, 0.9), trail_first=True),
    "hoarder": Style(weights=(0.9, 0.9, 1.3, 1.2, 1.3), chart_first=True),
    "pest": Style(chart_first=True, storm_hunter=True),
}


class IslandPlayer:
    """Chooses one move at a time for whoever is to move."""

    def __init__(self, skill: Skill, seed: int | None = None, style: Style | None = None):
        self.skill = skill
        self.style = style or STYLES["balanced"]
        self.rng = random.Random(seed)

    def choose(self, state: State) -> Move:
        handler = {
            SETUP_VILLAGE: self._setup_village,
            SETUP_TRAIL: self._setup_trail,
            ROLL: self._roll_phase,
            MAIN: self._main_phase,
            DISCARD: self._discard,
            STORM: self._storm,
            FREE_TRAILS: self._free_trail,
            ANSWER: self._answer,
            PARTNER: self._partner,
        }[state.phase]
        return handler(state)

    # ------------------------------------------------------------ judging corners

    def spot_value(self, state: State, player: int, vertex: int) -> float:
        """How good a village here would be: pips, weighted, plus new resources and harbors."""
        shape = board(state)
        making = production(state, player)
        value = 0.0
        for tile in shape.vertex_hexes[vertex]:
            _, _, terrain, number = state.hexes[tile]
            if terrain == LAGOON:
                continue
            pips = PIPS[number] * (0.5 if tile == state.storm else 1.0)
            weight = RESOURCE_WEIGHT[terrain] * self.style.weights[terrain]
            weight += NEW_RESOURCE_BONUS if making[terrain] == 0 else 0.0
            value += pips * weight
            making[terrain] += PIPS[number]
        value += self._harbor_value(state, vertex, making)
        return value + self.rng.gauss(0, self.skill.spot_noise) if self.skill.spot_noise else value

    def _harbor_value(self, state: State, vertex: int, making: list[int]) -> float:
        shape = board(state)
        for edge, kind in state.harbors:
            if vertex in shape.edges[edge]:
                return 1.0 if kind == ANY else 0.25 * making[kind]
        return 0.0

    def _open_corner(self, state: State, vertex: int) -> bool:
        """Empty, with no building next door: a village could go here once a trail arrives."""
        shape = board(state)
        return state.owner[vertex] == -1 and all(
            state.owner[n] == -1 for n in shape.vertex_neighbours[vertex]
        )

    # ------------------------------------------------------------ setup

    def _setup_village(self, state: State) -> Move:
        spots = village_spots(state, state.to_move, setup=True)
        return ("village", max(spots, key=lambda v: self.spot_value(state, state.to_move, v)))

    def _setup_trail(self, state: State) -> Move:
        moves = legal_moves(state)
        return max(moves, key=lambda move: self._trail_promise(state, state.to_move, move[1]))

    def _trail_promise(self, state: State, player: int, edge: int) -> float:
        """The best village spot a trail along `edge` leads to (one or two sides on)."""
        shape = board(state)
        far_ends = [v for v in shape.edges[edge] if state.owner[v] != player]
        best = 0.0
        for end in far_ends:
            if self._open_corner(state, end):
                best = max(best, self.spot_value(state, player, end))
            for beyond in shape.vertex_neighbours[end]:
                if beyond not in shape.edges[edge] and self._open_corner(state, beyond):
                    best = max(best, 0.8 * self.spot_value(state, player, beyond))
        return best

    # ------------------------------------------------------------ the turn

    def _roll_phase(self, state: State) -> Move:
        if self._should_play_captain(state):
            return ("play", "captain")
        return ("roll",)

    def _main_phase(self, state: State) -> Move:
        moves = legal_moves(state)
        if self.skill.slip and self.rng.random() < self.skill.slip:
            return self._slip(moves)
        for choice in self._build_order():
            move = choice(state, moves)
            if move is not None:
                return move
        return ("end",)

    def _build_order(self) -> tuple:
        """What to try, in order. Towns and villages come first for everyone; the style moves the rest."""
        first = (self._build_town, self._build_village, self._play_chart)
        last = (self._trade_with_bank, self._offer_trade, self._shed_cards)
        if self.style.chart_first:
            return (*first, self._buy_chart, self._build_trail, *last)
        return (*first, self._build_trail, self._buy_chart, *last)

    def _shed_cards(self, state: State, moves: list[Move]) -> Move | None:
        """Over 7 cards at the end of a turn: turn some into a chart, or trade 4 into 1."""
        hand = state.hands[state.current]
        if not self.skill.hand_care or sum(hand) <= HAND_LIMIT:
            return None
        if ("buy",) in moves:
            return ("buy",)
        trades = [m for m in moves if m[0] == "bank"]
        if not trades:
            return None
        needs = self._my_needs(state, state.current)
        return max(trades, key=lambda m: (hand[m[1]], needs[m[2]], RESOURCE_WEIGHT[m[2]]))

    def _slip(self, moves: list[Move]) -> Move:
        """A beginner's turn: build something at random, or just stop."""
        simple = [m for m in moves if m[0] in ("trail", "village", "town", "buy", "end")]
        return self.rng.choice(simple)

    def _build_town(self, state: State, moves: list[Move]) -> Move | None:
        spots = [m[1] for m in moves if m[0] == "town"]
        if not spots:
            return None
        shape = board(state)

        def tile_pips(vertex: int) -> int:
            return sum(
                PIPS[state.hexes[t][3]] for t in shape.vertex_hexes[vertex] if state.hexes[t][2] != LAGOON
            )

        return ("town", max(spots, key=tile_pips))

    def _build_village(self, state: State, moves: list[Move]) -> Move | None:
        spots = [m[1] for m in moves if m[0] == "village"]
        if not spots:
            return None
        return ("village", max(spots, key=lambda v: self.spot_value(state, state.current, v)))

    def _build_trail(self, state: State, moves: list[Move]) -> Move | None:
        edges = [m[1] for m in moves if m[0] == "trail"]
        if not edges:
            return None
        player = state.current
        if self.style.trail_first:
            return self._roadhog_trail(state, edges)
        goal = self.goal(state)
        has_spot = bool(village_spots(state, player))
        spare = covers(subtract(state.hands[player], TRAIL_COST), _cost_of(goal))
        chasing_award = self.skill.plans and self._trail_award_in_reach(state)
        if goal != "trail" and has_spot and not spare and not chasing_award:
            return None
        best = max(edges, key=lambda e: self._trail_promise(state, player, e))
        if self._trail_promise(state, player, best) > 0:
            return ("trail", best)
        if chasing_award:
            return ("trail", max(edges, key=lambda e: self._trail_growth(state, player, e)))
        return None

    def _roadhog_trail(self, state: State, edges: list[int]) -> Move:
        """Always lay one: the side that lengthens the longest trail most, then the one leading to the best spot."""
        player = state.current
        return (
            "trail",
            max(
                edges,
                key=lambda e: (self._trail_growth(state, player, e), self._trail_promise(state, player, e)),
            ),
        )

    def _trail_award_in_reach(self, state: State) -> bool:
        """Late in the game, the longest-trail award is 2 points a trail or two away."""
        player = state.current
        if state.trail_holder == player or public_points(state, player) < WIN_POINTS - 4:
            return False
        mine = longest_trail(state, player)
        to_beat = max(longest_trail(state, p) for p in range(state.players) if p != player)
        return max(to_beat + 1, 5) - mine <= 2

    def _trail_growth(self, state: State, player: int, edge: int) -> int:
        """How long the longest trail would be with this side added."""
        trail = state.trail[:edge] + (player,) + state.trail[edge + 1 :]
        return longest_trail(replace(state, trail=trail), player)

    def _buy_chart(self, state: State, moves: list[Move]) -> Move | None:
        if ("buy",) not in moves:
            return None
        hand = state.hands[state.current]
        goal = self.goal(state)
        if self.style.chart_first:
            return ("buy",)
        if goal == "chart" or covers(subtract(hand, CHART_COST), _cost_of(goal)) or sum(hand) > 8:
            return ("buy",)
        return None

    # ------------------------------------------------------------ goals

    def goal(self, state: State) -> str:
        """What to save for: a village, a town, trails toward a spot, or a chart."""
        player = state.current
        options = []
        if villages(state, player) < VILLAGE_PIECES and village_spots(state, player):
            options.append("village")
        if towns(state, player) < TOWN_PIECES and town_spots(state, player):
            options.append("town")
        # Nowhere to build a village: head for one (a trail is cheap, so it competes with a town).
        needs_road = (
            "village" not in options
            and villages(state, player) < VILLAGE_PIECES
            and trails(state, player) < TRAIL_PIECES
        )
        if needs_road and any(self._trail_promise(state, player, e) > 0 for e in trail_spots(state, player)):
            options.append("trail")
        if not options:
            return "chart"
        if self.style.town_first and "town" in options:
            return "town"
        if not self.skill.plans:
            return options[0]
        hand = state.hands[player]
        return min(options, key=lambda goal: _missing(hand, _cost_of(goal)))

    def needs(self, state: State, player: int) -> Hand:
        """Cards still missing for the goal."""
        cost = _cost_of(self.goal(state)) if player == state.current else VILLAGE_COST
        return tuple(max(0, c - h) for c, h in zip(cost, state.hands[player], strict=True))

    # ------------------------------------------------------------ charts

    def _should_play_captain(self, state: State) -> bool:
        player = state.current
        if not self.skill.plays_charts or state.played_chart or not state.charts[player][CAPTAIN]:
            return False
        if self.style.storm_hunter:
            return True
        shape = board(state)
        storm_on_me = any(state.owner[v] == player for v in shape.hex_vertices[state.storm])
        held = state.captains[state.fleet_holder] if state.fleet_holder != -1 else FLEET_MIN - 1
        takes_fleet = state.fleet_holder != player and state.captains[player] + 1 > held
        return storm_on_me or takes_fleet

    def _play_chart(self, state: State, moves: list[Move]) -> Move | None:
        if not self.skill.plays_charts:
            return None
        plays = [m for m in moves if m[0] == "play"]
        if not plays:
            return None
        if ("play", "captain") in plays and self._should_play_captain(state):
            return ("play", "captain")
        if ("play", "trailblazer") in plays and not village_spots(state, state.current):
            return ("play", "trailblazer")
        bounty = [m for m in plays if m[1] == "bounty"]
        if bounty:
            return max(bounty, key=lambda m: self._bounty_value(state, m))
        embargo = [m for m in plays if m[1] == "embargo"]
        if embargo:
            best = max(embargo, key=lambda m: self._embargo_haul(state, m[2]))
            if self._embargo_haul(state, best[2]) >= 2.5:
                return best
        return None

    def _bounty_value(self, state: State, move: Move) -> float:
        needs = list(self.needs(state, state.current))
        value = 0.0
        for resource in move[2:]:
            if needs[resource]:
                needs[resource] -= 1
                value += 2
            value += RESOURCE_WEIGHT[resource]
        return value

    def _embargo_haul(self, state: State, resource: int) -> float:
        """Cards of `resource` the others probably hold: their hand size times their share of making it."""
        haul = 0.0
        for p in range(state.players):
            if p == state.current:
                continue
            making = production(state, p)
            share = making[resource] / max(1, sum(making))
            haul += sum(state.hands[p]) * share
        need_bonus = 1.0 if self.needs(state, state.current)[resource] else 0.0
        return haul + need_bonus

    # ------------------------------------------------------------ trading

    def _trade_with_bank(self, state: State, moves: list[Move]) -> Move | None:
        if not self.skill.bank_trades:
            return None
        player = state.current
        hand = state.hands[player]
        needs = self.needs(state, player)
        if not any(needs):
            return None
        cost = _cost_of(self.goal(state))
        wanted = max(range(RESOURCES), key=lambda r: (needs[r], RESOURCE_WEIGHT[r]))
        for give in sorted(range(RESOURCES), key=lambda r: hand[r] - cost[r], reverse=True):
            rate = trade_rate(state, player, give)
            move = ("bank", give, wanted)
            if hand[give] - cost[give] >= rate and move in moves:
                return move
        return None

    def _offer_trade(self, state: State, moves: list[Move]) -> Move | None:
        if state.offers_made >= self.skill.offers:
            return None
        player = state.current
        hand = state.hands[player]
        needs = self.needs(state, player)
        cost = _cost_of(self.goal(state))
        spare = [r for r in range(RESOURCES) if hand[r] - cost[r] >= 1]
        wanted = [r for r in range(RESOURCES) if needs[r]]
        if not spare or not wanted or sum(needs) > 2:
            return None
        give = max(spare, key=lambda r: hand[r] - cost[r])
        get = max(wanted, key=lambda r: RESOURCE_WEIGHT[r])
        move = ("offer", one_of(give), one_of(get))
        return move if is_legal(state, move) else None

    def _answer(self, state: State) -> Move:
        if ("yes",) not in legal_moves(state):
            return ("no",)
        if not self.skill.careful_answers:
            return ("yes",) if self.rng.random() < 0.5 else ("no",)
        player = state.to_move
        gets, gives = state.offer  # the offerer gives what I get
        before = sum(self._my_needs(state, player))
        after_hand = subtract(tuple(h + g for h, g in zip(state.hands[player], gets, strict=True)), gives)
        after = sum(self._my_needs(state, player, after_hand))
        leader_close = public_points(state, state.current) >= LEADER_DANGER
        return ("yes",) if after < before and not leader_close else ("no",)

    def _my_needs(self, state: State, player: int, hand: Hand | None = None) -> Hand:
        """What I'd be missing for my nearest build, holding `hand`."""
        hand = hand if hand is not None else state.hands[player]
        goals = [VILLAGE_COST, TOWN_COST] if town_spots(state, player) else [VILLAGE_COST, TRAIL_COST]
        best = min(goals, key=lambda cost: _missing(hand, cost))
        return tuple(max(0, c - h) for c, h in zip(best, hand, strict=True))

    def _partner(self, state: State) -> Move:
        partners = [m for m in legal_moves(state) if m[0] == "partner"]
        return min(partners, key=lambda m: public_points(state, m[1]))

    # ------------------------------------------------------------ the storm

    def _discard(self, state: State) -> Move:
        """Throw away what the goal needs least."""
        player = state.to_move
        left = list(state.hands[player])
        cost = _cost_of(self.goal(state)) if player == state.current else VILLAGE_COST
        thrown = [0] * RESOURCES
        for _ in range(state.owed[player]):
            worst = max(
                (r for r in range(RESOURCES) if left[r]),
                key=lambda r: (left[r] - cost[r], -RESOURCE_WEIGHT[r]),
            )
            left[worst] -= 1
            thrown[worst] += 1
        return ("discard", tuple(thrown))

    def _storm(self, state: State) -> Move:
        moves = legal_moves(state)
        if not self.skill.smart_storm:
            shape = board(state)
            not_mine = [
                m for m in moves if all(state.owner[v] != state.current for v in shape.hex_vertices[m[1]])
            ]
            return self.rng.choice(not_mine or moves)
        return max(moves, key=lambda m: self._storm_value(state, m))

    def _storm_value(self, state: State, move: Move) -> float:
        """Hurt the leaders' best tile, never my own, and rob someone with cards."""
        _, tile, victim = move
        shape = board(state)
        _, _, terrain, number = state.hexes[tile]
        pips = PIPS[number] if terrain != LAGOON else 0
        value = 0.0
        hunt = 1.0 if self.style.storm_hunter else 0.0
        lean = 0.3 + 0.7 * hunt  # how much a rival's points sharpen the aim
        for v in shape.hex_vertices[tile]:
            who = state.owner[v]
            if who == -1:
                continue
            size = 2 if state.town[v] else 1
            if who == state.current:
                value -= 3 * pips * size
            else:
                value += pips * size * (1 + lean * public_points(state, who))
        if victim != -1:
            value += (0.5 + hunt) * sum(state.hands[victim]) + (0.5 + 2 * hunt) * public_points(state, victim)
        return value

    def _free_trail(self, state: State) -> Move:
        edges = [m[1] for m in legal_moves(state) if m[0] == "trail"]
        if not edges:
            return ("skip",)
        player = state.current
        return (
            "trail",
            max(
                edges,
                key=lambda e: (self._trail_promise(state, player, e), self._trail_growth(state, player, e)),
            ),
        )


def _cost_of(goal: str) -> Hand:
    return {"village": VILLAGE_COST, "town": TOWN_COST, "trail": TRAIL_COST, "chart": CHART_COST}[goal]


def _missing(hand: Hand, cost: Hand) -> int:
    """Cards short of paying `cost`."""
    return sum(max(0, c - h) for c, h in zip(cost, hand, strict=True))


# Skills by level, weakest first (definition.py builds the levels from these).
SKILLS = {
    "chick": Skill(
        spot_noise=6,
        slip=0.5,
        bank_trades=False,
        plays_charts=False,
        smart_storm=False,
        offers=0,
        careful_answers=False,
        plans=False,
    ),
    "bunny": Skill(
        spot_noise=4,
        slip=0.35,
        bank_trades=False,
        plays_charts=False,
        smart_storm=False,
        offers=0,
        careful_answers=False,
        plans=False,
    ),
    "turtle": Skill(
        spot_noise=3,
        slip=0.25,
        plays_charts=False,
        smart_storm=False,
        offers=0,
        careful_answers=False,
        plans=False,
    ),
    "kitty": Skill(spot_noise=2, slip=0.15, smart_storm=False, offers=0, careful_answers=False, plans=False),
    "puppy": Skill(spot_noise=1.5, slip=0.1, offers=0, plans=False),
    "fox": Skill(spot_noise=1, slip=0.05, plans=False),
    "owl": Skill(spot_noise=0.5, slip=0.02),
    "lion": Skill(spot_noise=0.2),
    "dragon": Skill(offers=2, hand_care=True),
}
