"""Spark Valley's map: thirty towns on a wobbly grid, joined by power lines.

The map is the same every game (so you can learn it). It is made by a short
recipe rather than typed out: jitter a 6 x 5 grid with a fixed seed, then add
lines shortest first, skipping a line that would cross another or that two
towns are already joined well enough without. Each line costs about its length.
"""

from __future__ import annotations

import heapq
import math
import random
from dataclasses import dataclass

WIDTH, HEIGHT = 1000, 720
GRID_COLUMNS, GRID_ROWS = 6, 5
MAX_LINE_LENGTH = 260.0  # towns further apart than this are never joined directly
DETOUR_LIMIT = 1.45  # skip a line if the lines so far already join the towns within this x its length
COST_PER_PIXEL = 1 / 15  # a line 150 pixels long costs 10
MIN_LINE_COST = 2

TOWN_NAMES = (
    "Pinewick", "Larkspur", "Cobble", "Marlow", "Thistle", "Brindle",
    "Ferndale", "Quarry", "Maple Bay", "Owlsford", "Harrow", "Tinsel",
    "Gorse", "Kestrel", "Bramble", "Saltmere", "Dunmore", "Willow",
    "Copperton", "Fenwick", "Ravenhill", "Sandgate", "Hollin", "Windle",
    "Ashby", "Greystone", "Nettle", "Plover", "Rushden", "Stonecross",
)  # fmt: skip

# Four colour regions, only for the look of the map.
REGION_COLUMNS = (0, 0, 1, 1, 2, 2)


@dataclass(frozen=True)
class Valley:
    """Where the towns are and which lines join them."""

    names: tuple[str, ...]
    xy: tuple[tuple[float, float], ...]
    lines: tuple[tuple[int, int, int], ...]  # town, town, cost
    neighbours: tuple[tuple[tuple[int, int], ...], ...]  # per town: (other town, cost)


def _jittered_grid(rng: random.Random) -> list[tuple[float, float]]:
    cell_width = WIDTH / GRID_COLUMNS
    cell_height = HEIGHT / GRID_ROWS
    towns = []
    for row in range(GRID_ROWS):
        for column in range(GRID_COLUMNS):
            x = (column + 0.5) * cell_width + rng.uniform(-0.28, 0.28) * cell_width
            y = (row + 0.5) * cell_height + rng.uniform(-0.28, 0.28) * cell_height
            towns.append((round(x, 1), round(y, 1)))
    return towns


def _cross(origin: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    return (a[0] - origin[0]) * (b[1] - origin[1]) - (a[1] - origin[1]) * (b[0] - origin[0])


def _segments_cross(p1, p2, p3, p4) -> bool:
    """True if segment p1-p2 properly crosses p3-p4 (touching ends doesn't count)."""
    d1, d2 = _cross(p3, p4, p1), _cross(p3, p4, p2)
    d3, d4 = _cross(p1, p2, p3), _cross(p1, p2, p4)
    return d1 * d2 < 0 and d3 * d4 < 0


def _shortest_length(neighbours: list[list[tuple[int, float]]], start: int, goal: int) -> float:
    """Dijkstra over the lines added so far, by pixel length (inf if not joined)."""
    best = {start: 0.0}
    queue = [(0.0, start)]
    while queue:
        length, town = heapq.heappop(queue)
        if town == goal:
            return length
        if length > best.get(town, math.inf):
            continue
        for other, line_length in neighbours[town]:
            if length + line_length < best.get(other, math.inf):
                best[other] = length + line_length
                heapq.heappush(queue, (length + line_length, other))
    return math.inf


def _build_valley() -> Valley:
    xy = _jittered_grid(random.Random(11))
    count = len(xy)
    candidates = sorted(
        (math.dist(xy[a], xy[b]), a, b)
        for a in range(count)
        for b in range(a + 1, count)
        if math.dist(xy[a], xy[b]) <= MAX_LINE_LENGTH
    )
    kept: list[tuple[int, int, float]] = []
    neighbours: list[list[tuple[int, float]]] = [[] for _ in range(count)]
    for length, a, b in candidates:
        if any(_segments_cross(xy[a], xy[b], xy[c], xy[d]) for c, d, _ in kept if len({a, b, c, d}) == 4):
            continue
        if _shortest_length(neighbours, a, b) <= DETOUR_LIMIT * length:
            continue
        kept.append((a, b, length))
        neighbours[a].append((b, length))
        neighbours[b].append((a, length))
    lines = tuple((a, b, max(MIN_LINE_COST, round(length * COST_PER_PIXEL))) for a, b, length in kept)
    costed: list[list[tuple[int, int]]] = [[] for _ in range(count)]
    for a, b, cost in lines:
        costed[a].append((b, cost))
        costed[b].append((a, cost))
    return Valley(
        names=TOWN_NAMES[:count],
        xy=tuple(xy),
        lines=lines,
        neighbours=tuple(tuple(row) for row in costed),
    )


VALLEY = _build_valley()
TOWNS = len(VALLEY.xy)


def region_of(town: int) -> int:
    """Which colour region a town sits in (0-2, left to right): decoration only."""
    return REGION_COLUMNS[town % GRID_COLUMNS]


def cheapest_costs(sources: set[int]) -> list[int]:
    """Cost to reach every town from the nearest of `sources` (0 for a source itself).

    Dijkstra over line costs. With no sources, everything costs 0: your first
    town can go anywhere.
    """
    infinity = 10**9
    if not sources:
        return [0] * TOWNS
    cost = [infinity] * TOWNS
    queue = []
    for source in sources:
        cost[source] = 0
        queue.append((0, source))
    heapq.heapify(queue)
    while queue:
        so_far, town = heapq.heappop(queue)
        if so_far > cost[town]:
            continue
        for other, line_cost in VALLEY.neighbours[town]:
            if so_far + line_cost < cost[other]:
                cost[other] = so_far + line_cost
                heapq.heappush(queue, (cost[other], other))
    return cost
