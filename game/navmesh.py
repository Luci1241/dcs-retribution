from __future__ import annotations

import heapq
import math
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple, Union

from dcs.mapping import Point
from shapely.geometry import (
    LineString,
    Point as ShapelyPoint,
    Polygon,
    box,
)
from shapely.ops import nearest_points, triangulate
from shapely.strtree import STRtree

from game.theater import ConflictTheater
from game.threatzones import ThreatZones
from game.utils import nautical_miles

_GRID_SCALE = 2_000_000  # 0.5e-6 quantization grid matching previous tolerance

_FastEdge = Tuple[
    "NavMeshPoly",
    bool,  # is_point
    float,  # x1
    float,  # y1
    float,  # x2
    float,  # y2
    float,  # dx
    float,  # dy
    float,  # len_sq
    Optional[Union[LineString, ShapelyPoint]],  # non-2-vertex fallback
]


class NavMeshError(RuntimeError):
    pass


class NavMeshPoly:
    def __init__(self, ident: int, poly: Polygon, threatened: bool) -> None:
        self.ident = ident
        self.poly = poly
        self.threatened = threatened
        self.neighbors: Dict[NavMeshPoly, Union[LineString, ShapelyPoint]] = {}
        self._fast_neighbors: Optional[List[_FastEdge]] = None
        self._fast_neighbors_len: int = -1

    def get_fast_neighbors(self) -> List[_FastEdge]:
        if self._fast_neighbors is None or self._fast_neighbors_len != len(
            self.neighbors
        ):
            self.build_fast_neighbors()
            assert self._fast_neighbors is not None
        return self._fast_neighbors

    def build_fast_neighbors(self) -> None:
        edges: List[_FastEdge] = []
        for neighbor, boundary in self.neighbors.items():
            if isinstance(boundary, ShapelyPoint):
                edges.append(
                    (
                        neighbor,
                        True,
                        float(boundary.x),
                        float(boundary.y),
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        None,
                    )
                )
            elif isinstance(boundary, LineString):
                coords = boundary.coords
                if len(coords) == 2:
                    x1, y1 = float(coords[0][0]), float(coords[0][1])
                    x2, y2 = float(coords[1][0]), float(coords[1][1])
                    dx = x2 - x1
                    dy = y2 - y1
                    len_sq = dx * dx + dy * dy
                    if len_sq == 0.0:
                        edges.append(
                            (neighbor, True, x1, y1, 0.0, 0.0, 0.0, 0.0, 0.0, None)
                        )
                    else:
                        edges.append(
                            (neighbor, False, x1, y1, x2, y2, dx, dy, len_sq, None)
                        )
                else:
                    edges.append(
                        (neighbor, False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, boundary)
                    )
            else:
                edges.append(
                    (neighbor, False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, boundary)
                )
        self._fast_neighbors = edges
        self._fast_neighbors_len = len(self.neighbors)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, NavMeshPoly):
            return False
        return self.ident == other.ident

    def __hash__(self) -> int:
        return self.ident


class NavPoint:
    __slots__ = ("x", "y", "poly", "_qx", "_qy", "_point")

    def __init__(self, point: ShapelyPoint, poly: NavMeshPoly) -> None:
        x = float(point.x)
        y = float(point.y)
        self.x = x
        self.y = y
        self.poly = poly
        self._qx = round(x * _GRID_SCALE)
        self._qy = round(y * _GRID_SCALE)
        self._point: Optional[ShapelyPoint] = point

    @classmethod
    def from_xy(cls, x: float, y: float, poly: NavMeshPoly) -> NavPoint:
        obj = cls.__new__(cls)
        obj.x = x
        obj.y = y
        obj.poly = poly
        obj._qx = round(x * _GRID_SCALE)
        obj._qy = round(y * _GRID_SCALE)
        obj._point = None
        return obj

    @property
    def point(self) -> ShapelyPoint:
        pt = self._point
        if pt is None:
            pt = ShapelyPoint(self.x, self.y)
            self._point = pt
        return pt

    def world_point(self, theater: ConflictTheater) -> Point:
        return Point(self.x, self.y, theater.terrain)

    def __hash__(self) -> int:
        return hash((self.poly.ident, self._qx, self._qy))

    def __eq__(self, other: object) -> bool:
        if self is other:
            return True

        if not isinstance(other, NavPoint):
            return False

        return (
            self.poly.ident == other.poly.ident
            and self._qx == other._qx
            and self._qy == other._qy
        )

    def __str__(self) -> str:
        return f"{self.point} in {self.poly.ident}"


@dataclass(frozen=True, order=True)
class FrontierNode:
    cost: float
    point: NavPoint = field(compare=False)


class NavFrontier:
    def __init__(self) -> None:
        self.nodes: List[FrontierNode] = []

    def push(self, poly: NavPoint, cost: float) -> None:
        heapq.heappush(self.nodes, FrontierNode(cost, poly))

    def pop(self) -> Optional[NavPoint]:
        try:
            return heapq.heappop(self.nodes).point
        except IndexError:
            return None


class NavMesh:
    def __init__(
        self,
        polys: List[NavMeshPoly],
        theater: ConflictTheater,
        bounds: Optional[Polygon] = None,
    ) -> None:
        self.polys = polys
        self.theater = theater
        self._bounds = bounds
        self._strtree: Optional[STRtree] = (
            STRtree([p.poly for p in self.polys]) if self.polys else None
        )
        for p in self.polys:
            p.build_fast_neighbors()

    def localize(self, point: Point) -> Optional[NavMeshPoly]:
        if self._strtree is None:
            return None
        p = ShapelyPoint(point.x, point.y)
        indices = self._strtree.query(p, predicate="intersects")
        if len(indices) == 0:
            return None
        # Return lowest-index match to preserve exact linear-scan tie-breaking.
        return self.polys[int(indices.min())]

    @staticmethod
    def travel_cost(a: NavPoint, b: NavPoint) -> float:
        modifier = 3.0 if a.poly.threatened else 1.0
        return math.hypot(a.x - b.x, a.y - b.y) * modifier

    def travel_heuristic(self, a: NavPoint, b: NavPoint) -> float:
        return self.travel_cost(a, b)

    def reconstruct_path(
        self,
        came_from: Dict[NavPoint, Optional[NavPoint]],
        origin: NavPoint,
        destination: NavPoint,
    ) -> List[Point]:
        current = destination
        path: List[Point] = []
        while current != origin:
            path.append(current.world_point(self.theater))
            previous = came_from[current]
            if previous is None:
                raise NavMeshError(
                    f"Could not reconstruct path to {destination} from {origin}"
                )
            current = previous
        path.append(origin.world_point(self.theater))
        path.reverse()
        return path

    @staticmethod
    def dcs_to_shapely_point(point: Point) -> ShapelyPoint:
        return ShapelyPoint(point.x, point.y)

    def shortest_path(self, origin: Point, destination: Point) -> List[Point]:
        origin_poly = self.localize(origin)
        if origin_poly is None:
            raise NavMeshError(f"Origin point {origin} is outside the navmesh")
        destination_poly = self.localize(destination)
        if destination_poly is None:
            raise NavMeshError(
                f"Destination point {destination} is outside the navmesh"
            )

        return self._shortest_path(
            NavPoint.from_xy(origin.x, origin.y, origin_poly),
            NavPoint.from_xy(destination.x, destination.y, destination_poly),
        )

    def _shortest_path(self, origin: NavPoint, destination: NavPoint) -> List[Point]:
        # Adapted from
        # https://www.redblobgames.com/pathfinding/a-star/implementation.py.
        dest_x = destination.x
        dest_y = destination.y
        dest_poly_ident = destination.poly.ident

        heap: List[Tuple[float, int, float, NavPoint]] = [(0.0, 0, 0.0, origin)]
        seq = 1
        came_from: Dict[NavPoint, Optional[NavPoint]] = {origin: None}
        best_known: Dict[NavPoint, float] = {origin: 0.0}

        heappop = heapq.heappop
        heappush = heapq.heappush
        hypot = math.hypot
        inf = math.inf

        while heap:
            _f, _seq, popped_g, current = heappop(heap)
            if popped_g > best_known.get(current, inf):
                continue

            if current == destination:
                break

            cur_x = current.x
            cur_y = current.y
            cur_poly = current.poly
            cur_modifier = 3.0 if cur_poly.threatened else 1.0

            if cur_poly.ident == dest_poly_ident:
                # Made it to the correct nav poly. Add the leg from the border
                # to the target.
                cost = popped_g + hypot(cur_x - dest_x, cur_y - dest_y) * cur_modifier
                if cost < best_known.get(destination, inf):
                    best_known[destination] = cost
                    heappush(heap, (cost, seq, cost, destination))
                    seq += 1
                    came_from[destination] = current

            previous = came_from[current]
            prev_poly_ident = previous.poly.ident if previous is not None else -1
            if previous is None and current != origin:
                raise RuntimeError

            for (
                neighbor,
                is_point,
                x1,
                y1,
                x2,
                y2,
                dx,
                dy,
                len_sq,
                fallback,
            ) in cur_poly.get_fast_neighbors():
                if neighbor.ident == prev_poly_ident:
                    # Don't backtrack.
                    continue

                if is_point:
                    nx, ny = x1, y1
                elif fallback is None:
                    t = ((cur_x - x1) * dx + (cur_y - y1) * dy) / len_sq
                    if t <= 0.0:
                        nx, ny = x1, y1
                    elif t >= 1.0:
                        nx, ny = x2, y2
                    else:
                        nx = x1 + t * dx
                        ny = y1 + t * dy
                else:
                    _, neighbor_point = nearest_points(current.point, fallback)
                    nx, ny = float(neighbor_point.x), float(neighbor_point.y)

                neighbor_nav = NavPoint.from_xy(nx, ny, neighbor)
                cost = popped_g + hypot(cur_x - nx, cur_y - ny) * cur_modifier
                if cost < best_known.get(neighbor_nav, inf):
                    best_known[neighbor_nav] = cost
                    n_mod = 3.0 if neighbor.threatened else 1.0
                    estimated = cost + hypot(nx - dest_x, ny - dest_y) * n_mod
                    heappush(heap, (estimated, seq, cost, neighbor_nav))
                    seq += 1
                    came_from[neighbor_nav] = current

        return self.reconstruct_path(came_from, origin, destination)

    @staticmethod
    def compute_map_bounds(theater: ConflictTheater) -> Polygon:
        points = []
        for cp in theater.controlpoints:
            points.append(ShapelyPoint(cp.position.x, cp.position.y))
            for tgo in cp.ground_objects:
                points.append(ShapelyPoint(tgo.position.x, tgo.position.y))
        # Needs to be a large enough boundary beyond the known points so that
        # threatened airbases at the map edges have room to retreat from the
        # threat without running off the navmesh.
        return box(*LineString(points).bounds).buffer(
            nautical_miles(200).meters, resolution=1
        )

    def map_bounds(self, theater: ConflictTheater) -> Polygon:
        if theater is self.theater:
            if self._bounds is None:
                self._bounds = self.compute_map_bounds(theater)
            return self._bounds
        return self.compute_map_bounds(theater)

    @staticmethod
    def create_navpolys(
        polys: List[Polygon], threat_zones: ThreatZones
    ) -> List[NavMeshPoly]:
        return [
            NavMeshPoly(i, p, threat_zones.threatened(p)) for i, p in enumerate(polys)
        ]

    @staticmethod
    def associate_neighbors(polys: List[NavMeshPoly]) -> None:
        # Maps (int-truncated) vertex coordinates to polygons sharing that vertex.
        # Checks each unordered candidate pair at most once and builds shared
        # edges directly when exactly 2 vertices match; falls back to GEOS
        # intersection for any other case (including 1-vertex T-junctions).
        points_map: Dict[Tuple[int, int], Set[NavMeshPoly]] = defaultdict(set)
        checked_pairs: Set[Tuple[int, int]] = set()
        poly_coords: Dict[int, List[Tuple[float, float]]] = {}

        for navpoly in polys:
            coords = [
                (float(x), float(y)) for x, y in navpoly.poly.exterior.coords[:-1]
            ]
            poly_coords[navpoly.ident] = coords
            a_id = navpoly.ident
            for x, y in coords:
                point = (int(x), int(y))
                for potential_neighbor in points_map[point]:
                    b_id = potential_neighbor.ident
                    if a_id == b_id:
                        continue
                    pair = (a_id, b_id) if a_id < b_id else (b_id, a_id)
                    if pair in checked_pairs:
                        continue
                    checked_pairs.add(pair)

                    shared: List[Tuple[float, float]] = []
                    other_coords = poly_coords[b_id]
                    for ax, ay in coords:
                        for bx, by in other_coords:
                            if abs(ax - bx) <= 1e-6 and abs(ay - by) <= 1e-6:
                                if not any(
                                    abs(ax - sx) <= 1e-6 and abs(ay - sy) <= 1e-6
                                    for sx, sy in shared
                                ):
                                    shared.append((ax, ay))
                                break

                    boundary: Union[LineString, ShapelyPoint]
                    if len(shared) == 2:
                        boundary = LineString(shared)
                    else:
                        intersection = navpoly.poly.intersection(
                            potential_neighbor.poly
                        )
                        if intersection.is_empty:
                            continue
                        boundary = intersection

                    potential_neighbor.neighbors[navpoly] = boundary
                    navpoly.neighbors[potential_neighbor] = boundary
            for x, y in coords:
                points_map[(int(x), int(y))].add(navpoly)

    @classmethod
    def from_threat_zones(
        cls, threat_zones: ThreatZones, theater: ConflictTheater
    ) -> NavMesh:
        # Simplify the threat poly to reduce the number of nav zones. Increase
        # the size of the zone and then simplify it with the buffer size as the
        # error margin. This will create a simpler poly around the threat zone.
        buffer = nautical_miles(10).meters
        threat_poly = threat_zones.all.buffer(buffer).simplify(buffer)

        # Subtract the threat zones from the whole-map poly to build a navmesh
        # for the *safe* areas. Navigation within threatened regions is always
        # a straight line to the target or out of the threatened region.
        map_bounds = cls.compute_map_bounds(theater)
        bounds = map_bounds.difference(threat_poly)

        # Triangulate the safe-region to build the navmesh.
        navpolys = cls.create_navpolys(triangulate(bounds), threat_zones)
        cls.associate_neighbors(navpolys)
        return NavMesh(navpolys, theater, bounds=map_bounds)
