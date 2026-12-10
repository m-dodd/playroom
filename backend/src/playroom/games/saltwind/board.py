"""The island: hex tiles, the corners where villages stand, the sides where trails run.

Tiles are pointy-topped hexagons in axial coordinates (q, r), as in Red Blob
Games' hex grid guide. A corner shared by three tiles is one *vertex*; a side
shared by two tiles is one *edge*. Vertices and edges get ids by sorting, so
the same island always has the same ids, and the browser only ever sends the
tiles: everything here is rebuilt from them (and cached).

A new island is dealt by `deal_island`: a shape (round, or a wild coastline
grown at random), the terrain, the numbers and the harbors.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from functools import cache

# Terrain: the first five make the resource with the same number.
TIMBER, CLAY, FISH, GRAIN, STONE = range(5)
LAGOON = 5  # makes nothing; the storm starts here
RESOURCES = 5
ANY = 5  # a harbor kind: trade any 3 of a kind for 1

TERRAIN_BAG = [TIMBER] * 4 + [GRAIN] * 4 + [FISH] * 4 + [CLAY] * 3 + [STONE] * 3 + [LAGOON]
NUMBER_BAG = [2, 3, 3, 4, 4, 5, 5, 6, 6, 8, 8, 9, 9, 10, 10, 11, 11, 12]
HARBOR_BAG = [ANY] * 4 + [TIMBER, CLAY, FISH, GRAIN, STONE]
SHAPES = ("round", "wild")

# Ways to roll each total with two dice (out of 36): how often a tile pays.
PIPS = {2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 0, 8: 5, 9: 4, 10: 3, 11: 2, 12: 1}

AXIAL_NEIGHBOURS = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))
SQRT3 = math.sqrt(3)


@dataclass(frozen=True)
class Board:
    """The fixed shape of an island: what touches what. Never changes in a game."""

    hex_xy: tuple[tuple[float, float], ...]  # centre of each tile (tile radius 1)
    hex_vertices: tuple[tuple[int, ...], ...]  # the six corners of each tile, clockwise from the top
    hex_neighbours: tuple[tuple[int, ...], ...]  # tiles sharing a side
    vertex_xy: tuple[tuple[float, float], ...]
    vertex_hexes: tuple[tuple[int, ...], ...]  # the 1-3 tiles meeting at a corner
    vertex_neighbours: tuple[tuple[int, ...], ...]  # corners one side away
    vertex_edges: tuple[tuple[int, ...], ...]  # sides that end at a corner
    edges: tuple[tuple[int, int], ...]  # each side's two corners
    edge_hexes: tuple[tuple[int, ...], ...]  # the 1-2 tiles along a side
    coast: tuple[int, ...]  # sides with sea on one side, in order round the island

    def edge_between(self, vertex: int, other: int) -> int:
        """The side joining two neighbouring corners."""
        for edge in self.vertex_edges[vertex]:
            if other in self.edges[edge]:
                return edge
        raise ValueError(f"vertices {vertex} and {other} are not neighbours")


def hex_center(q: int, r: int) -> tuple[float, float]:
    """Pixel centre of a pointy-topped tile of radius 1."""
    return SQRT3 * (q + r / 2), 1.5 * r


def _corner(center: tuple[float, float], index: int) -> tuple[float, float]:
    """Corner `index` (0 = top, then clockwise) of the tile at `center`."""
    angle = math.radians(60 * index - 90)
    return center[0] + math.cos(angle), center[1] + math.sin(angle)


def _key(point: tuple[float, float]) -> tuple[int, int]:
    """A corner's position, rounded so the three tiles sharing it agree."""
    return round(point[0] * 1000), round(point[1] * 1000)


@cache
def build_board(coords: tuple[tuple[int, int], ...]) -> Board:
    """Work out every corner and side of the island whose tiles are `coords`."""
    centers = [hex_center(q, r) for q, r in coords]
    corner_points = {_key(_corner(c, i)): _corner(c, i) for c in centers for i in range(6)}
    vertex_keys = sorted(corner_points, key=lambda k: (k[1], k[0]))  # top to bottom, left to right
    vertex_id = {key: index for index, key in enumerate(vertex_keys)}
    hex_vertices = tuple(tuple(vertex_id[_key(_corner(c, i))] for i in range(6)) for c in centers)

    edge_set = {
        tuple(sorted((corners[i], corners[(i + 1) % 6]))) for corners in hex_vertices for i in range(6)
    }
    edges = tuple(sorted(edge_set))
    edge_id = {edge: index for index, edge in enumerate(edges)}

    vertex_count = len(vertex_keys)
    vertex_hexes = [[] for _ in range(vertex_count)]
    edge_hexes = [[] for _ in edges]
    for tile, corners in enumerate(hex_vertices):
        for i in range(6):
            vertex_hexes[corners[i]].append(tile)
            edge_hexes[edge_id[tuple(sorted((corners[i], corners[(i + 1) % 6])))]].append(tile)

    vertex_edges = [[] for _ in range(vertex_count)]
    vertex_neighbours = [[] for _ in range(vertex_count)]
    for index, (first, second) in enumerate(edges):
        vertex_edges[first].append(index)
        vertex_edges[second].append(index)
        vertex_neighbours[first].append(second)
        vertex_neighbours[second].append(first)

    index_of = {coord: index for index, coord in enumerate(coords)}
    hex_neighbours = tuple(
        tuple(index_of[(q + dq, r + dr)] for dq, dr in AXIAL_NEIGHBOURS if (q + dq, r + dr) in index_of)
        for q, r in coords
    )
    coast = _coast_in_order(edges, edge_hexes, [corner_points[k] for k in vertex_keys])
    return Board(
        hex_xy=tuple(centers),
        hex_vertices=hex_vertices,
        hex_neighbours=hex_neighbours,
        vertex_xy=tuple(corner_points[k] for k in vertex_keys),
        vertex_hexes=tuple(tuple(v) for v in vertex_hexes),
        vertex_neighbours=tuple(tuple(v) for v in vertex_neighbours),
        vertex_edges=tuple(tuple(v) for v in vertex_edges),
        edges=edges,
        edge_hexes=tuple(tuple(e) for e in edge_hexes),
        coast=coast,
    )


def _coast_in_order(edges, edge_hexes, vertex_xy) -> tuple[int, ...]:
    """Sides with sea on one side, sorted by the angle round the island's middle."""
    coast = [index for index, tiles in enumerate(edge_hexes) if len(tiles) == 1]
    middle_x = sum(x for x, _ in vertex_xy) / len(vertex_xy)
    middle_y = sum(y for _, y in vertex_xy) / len(vertex_xy)

    def angle(edge: int) -> float:
        first, second = edges[edge]
        x = (vertex_xy[first][0] + vertex_xy[second][0]) / 2
        y = (vertex_xy[first][1] + vertex_xy[second][1]) / 2
        return math.atan2(y - middle_y, x - middle_x)

    return tuple(sorted(coast, key=angle))


# ---------------------------------------------------------------- dealing an island


def island_shape(shape: str, rng: random.Random) -> list[tuple[int, int]]:
    """Where the 19 tiles go: a round island, or a wild coastline grown from the middle."""
    if shape == "round":
        return [(q, r) for q in range(-2, 3) for r in range(-2, 3) if abs(q + r) <= 2]
    if shape != "wild":
        raise ValueError(f"unknown island shape {shape!r}")
    land = {(0, 0)}
    while len(land) < len(TERRAIN_BAG):
        shore = {
            (q + dq, r + dr) for q, r in land for dq, dr in AXIAL_NEIGHBOURS if (q + dq, r + dr) not in land
        }
        # Sea with lots of land round it fills first: a solid island with a ragged edge, not a string.
        candidates = sorted(shore)
        weights = [_land_around(spot, land) ** 3 for spot in candidates]
        land.add(rng.choices(candidates, weights)[0])
    return sorted(land)


def _land_around(spot: tuple[int, int], land: set[tuple[int, int]]) -> int:
    """How many of a spot's six neighbours are land."""
    q, r = spot
    return sum((q + dq, r + dr) in land for dq, dr in AXIAL_NEIGHBOURS)


def deal_island(
    shape: str, rng: random.Random
) -> tuple[tuple[tuple[int, int, int, int], ...], tuple[tuple[int, int], ...]]:
    """A fresh island: tiles as (q, r, terrain, number) and harbors as (edge, kind)."""
    coords = tuple(island_shape(shape, rng))
    board = build_board(coords)
    terrain = TERRAIN_BAG[:]
    rng.shuffle(terrain)
    numbers = _deal_numbers(board, terrain, rng)
    hexes = tuple((q, r, terrain[i], numbers[i]) for i, (q, r) in enumerate(coords))
    return hexes, _deal_harbors(board, rng)


def _deal_numbers(board: Board, terrain: list[int], rng: random.Random) -> list[int]:
    """Numbers on every tile but the lagoon, with no two red numbers (6, 8) side by side."""
    while True:
        bag = NUMBER_BAG[:]
        rng.shuffle(bag)
        numbers = [0 if kind == LAGOON else bag.pop() for kind in terrain]
        if not any(
            numbers[tile] in (6, 8) and numbers[other] in (6, 8)
            for tile in range(len(numbers))
            for other in board.hex_neighbours[tile]
        ):
            return numbers


def _deal_harbors(board: Board, rng: random.Random) -> tuple[tuple[int, int], ...]:
    """Nine harbors spread evenly round the coast, never two on the same corner."""
    kinds = HARBOR_BAG[:]
    rng.shuffle(kinds)
    coast = board.coast
    step = len(coast) / len(kinds)
    start = rng.random() * step
    harbors: list[tuple[int, int]] = []
    used_corners: set[int] = set()
    for i, kind in enumerate(kinds):
        index = int(start + i * step)
        for offset in range(len(coast)):
            edge = coast[(index + offset) % len(coast)]
            if not used_corners & set(board.edges[edge]):
                harbors.append((edge, kind))
                used_corners |= set(board.edges[edge])
                break
    return tuple(sorted(harbors))
