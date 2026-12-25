from __future__ import annotations

from typing import Optional, TYPE_CHECKING

import shapely.ops
from dcs import Point
from shapely.geometry import (
    LineString,
    MultiLineString,
    MultiPolygon,
    Point as ShapelyPoint,
    Polygon,
)
from shapely.geometry.base import BaseGeometry

from game.flightplan.corridor import (
    as_multipolygon,
    enemy_control_point_buffer,
    segment_exposure_score,
)
from game.navmesh import NavMeshError
from game.utils import nautical_miles

if TYPE_CHECKING:
    from game.coalition import Coalition


def _sample_geometry_points(geom: BaseGeometry, count: int = 12) -> list[ShapelyPoint]:
    """Sample representative points along a line or polygon boundary."""
    pts: list[ShapelyPoint] = []
    if geom.is_empty:
        return pts
    if isinstance(geom, ShapelyPoint):
        return [geom]

    lines: list[LineString] = []
    if isinstance(geom, LineString):
        lines.append(geom)
    elif isinstance(geom, MultiLineString):
        lines.extend(geom.geoms)
    elif isinstance(geom, (Polygon, MultiPolygon)):
        boundary = geom.boundary
        if isinstance(boundary, LineString):
            lines.append(boundary)
        elif isinstance(boundary, MultiLineString):
            lines.extend(boundary.geoms)

    if not lines:
        return [geom.representative_point()]

    total_len = sum(line.length for line in lines)
    if total_len <= 0:
        return [lines[0].interpolate(0)]

    for line in lines:
        share = max(2, round(count * line.length / total_len))
        for i in range(share):
            frac = i / max(1, share - 1)
            pts.append(line.interpolate(frac, normalized=True))
    return pts


class JoinZoneGeometry:
    """Defines the zones used for finding optimal join point placement.

    The zones themselves are stored in the class rather than just the resulting join
    point so that the zones can be drawn in the map for debugging purposes.
    Join placement stays between 25% and 45% of the home-to-target distance, with
    3-tier fallbacks when large SAM bubbles cover the corridor.
    """

    def __init__(
        self,
        target: Point,
        home: Point,
        ip: Point,
        coalition: Coalition,
        enemy_cp_poly: Optional[MultiPolygon] = None,
        nav_path: Optional[list[Point]] = None,
    ) -> None:
        self._target = target
        self._home_dcs = home
        self._ip_dcs = ip
        self._coalition = coalition
        self._nav_path = nav_path
        self.ip = ShapelyPoint(ip.x, ip.y)
        self.threat_zone = coalition.opponent.threat_zone.all
        self.enemy_cp_poly = (
            enemy_control_point_buffer(coalition, exclude_near=home)
            if enemy_cp_poly is None
            else enemy_cp_poly
        )
        self.home = ShapelyPoint(home.x, home.y)

        total_distance = home.distance_to_point(target)
        min_join_distance = total_distance * 0.25
        max_join_distance = total_distance * 0.45
        self.min_distance_bubble = self.home.buffer(min_join_distance)
        self.max_distance_bubble = self.home.buffer(max_join_distance)
        self.distance_ring = self.max_distance_bubble.difference(
            self.min_distance_bubble
        )

        self.ip_bubble = self.ip.buffer(coalition.doctrine.join_distance.meters)
        ip_distance = ip.distance_to_point(target)
        self.target_bubble = ShapelyPoint(target.x, target.y).buffer(ip_distance)
        min_distance_from_home = nautical_miles(5)
        self.home_bubble = self.home.buffer(min_distance_from_home.meters)

        ip_heading = target.heading_between_point(ip)
        large_distance = nautical_miles(400).meters
        turn_limit = 40
        ip_limit_ccw = ip.point_from_heading(ip_heading - turn_limit, large_distance)
        ip_limit_cw = ip.point_from_heading(ip_heading + turn_limit, large_distance)
        ip_direction_limit_wedge = Polygon(
            [
                (ip.x, ip.y),
                (ip_limit_ccw.x, ip_limit_ccw.y),
                (ip_limit_cw.x, ip_limit_cw.y),
            ]
        )

        wedge_ring = ip_direction_limit_wedge.intersection(
            self.distance_ring
        ).difference(self.home_bubble)
        base_exclusions = shapely.ops.unary_union([self.ip_bubble, self.target_bubble])

        def build_tier(
            extra_exclusions: list[BaseGeometry],
        ) -> tuple[MultiPolygon, MultiPolygon, MultiLineString]:
            excluded = as_multipolygon(
                shapely.ops.unary_union([base_exclusions, *extra_exclusions])
            )
            permissible = as_multipolygon(wedge_ring.difference(excluded))
            preferred_raw = wedge_ring.intersection(excluded.boundary)
            if preferred_raw.is_empty:
                preferred = MultiLineString([])
            elif isinstance(preferred_raw, MultiLineString):
                preferred = preferred_raw
            elif isinstance(preferred_raw, LineString):
                preferred = MultiLineString([preferred_raw])
            else:
                lines = [
                    g
                    for g in getattr(preferred_raw, "geoms", ())
                    if isinstance(g, LineString)
                ]
                preferred = MultiLineString(lines)
            return excluded, permissible, preferred

        # Tier 1: Avoid threat_zone AND enemy CP standoff buffer.
        excluded, permissible, preferred = build_tier(
            [self.threat_zone, self.enemy_cp_poly]
        )
        if preferred.is_empty and permissible.is_empty:
            # Tier 2: Original upstream behavior (ignore enemy CP buffer).
            excluded, permissible, preferred = build_tier([self.threat_zone])
        if preferred.is_empty and permissible.is_empty:
            # Tier 3: Giant SAM fallback (keep JOIN outside enemy CPs at least).
            excluded, permissible, preferred = build_tier([self.enemy_cp_poly])

        self.excluded_zones: MultiPolygon = excluded
        self.permissible_zones: MultiPolygon = permissible
        self.preferred_lines: MultiLineString = preferred

    def _path_aligned_join_point(self) -> Point | None:
        """Pick a JOIN along the home -> IP path that monotonically closes on target."""
        home_to_target = self._home_dcs.distance_to_point(self._target)
        ip_to_target = self._ip_dcs.distance_to_point(self._target)
        min_from_target = ip_to_target + nautical_miles(20).meters
        max_from_target = (
            home_to_target - nautical_miles(15).meters
            if home_to_target > ip_to_target + nautical_miles(35).meters
            else home_to_target
        )
        if min_from_target >= max_from_target:
            return None

        if self._nav_path is not None and len(self._nav_path) >= 2:
            path = self._nav_path
        else:
            nav_mesh = self._coalition.nav_mesh
            path = [self._home_dcs, self._ip_dcs]
            if hasattr(nav_mesh, "shortest_path"):
                try:
                    solved = nav_mesh.shortest_path(self._home_dcs, self._ip_dcs)
                    if len(solved) >= 2:
                        path = solved
                except NavMeshError:
                    pass

        seg_lengths = [a.distance_to_point(b) for a, b in zip(path, path[1:])]
        total_len = sum(seg_lengths)
        if total_len <= 0:
            return None

        def point_at_fraction(frac: float) -> Point:
            dist_left = total_len * frac
            for a, b, seg_len in zip(path, path[1:], seg_lengths):
                if seg_len <= 0:
                    continue
                if dist_left <= seg_len:
                    hdg = a.heading_between_point(b)
                    return a.point_from_heading(hdg, dist_left)
                dist_left -= seg_len
            return path[-1]

        candidates: list[Point] = []
        for frac in (0.55, 0.50, 0.60, 0.45, 0.65, 0.40, 0.70, 0.35):
            pt = point_at_fraction(frac)
            d_tgt = pt.distance_to_point(self._target)
            if d_tgt <= min_from_target or d_tgt >= max_from_target:
                continue
            candidates.append(pt)

        if not candidates:
            return None

        def score(dcs_pt: Point) -> float:
            return segment_exposure_score(
                self._home_dcs,
                dcs_pt,
                self._coalition,
                self.enemy_cp_poly,
                threat_zone=self.threat_zone,
            ) + segment_exposure_score(
                dcs_pt,
                self._ip_dcs,
                self._coalition,
                self.enemy_cp_poly,
                threat_zone=self.threat_zone,
            )

        tier1 = [
            pt
            for pt in candidates
            if (
                self.threat_zone.is_empty
                or not self.threat_zone.intersects(ShapelyPoint(pt.x, pt.y))
            )
            and (
                self.enemy_cp_poly.is_empty
                or not self.enemy_cp_poly.intersects(ShapelyPoint(pt.x, pt.y))
            )
        ]
        if tier1:
            return min(tier1, key=score)

        tier2 = [
            pt
            for pt in candidates
            if self.enemy_cp_poly.is_empty
            or not self.enemy_cp_poly.intersects(ShapelyPoint(pt.x, pt.y))
        ]
        if tier2:
            return min(tier2, key=score)

        return min(candidates, key=score)

    def find_best_join_point(self) -> Point:
        if not self.preferred_lines.is_empty:
            search_geometry: BaseGeometry = self.preferred_lines
        elif not self.permissible_zones.is_empty:
            search_geometry = self.permissible_zones
        else:
            # Tier 4: Path-aligned monotonic JOIN before collapsing onto IP.
            aligned = self._path_aligned_join_point()
            if aligned is not None:
                return aligned
            join = self.ip
            return self._target.new_in_same_map(join.x, join.y)

        nearest_join, _ = shapely.ops.nearest_points(search_geometry, self.ip)
        candidates = [nearest_join, *_sample_geometry_points(search_geometry, count=12)]

        def score(pt: ShapelyPoint) -> float:
            dcs_pt = self._target.new_in_same_map(pt.x, pt.y)
            return segment_exposure_score(
                self._home_dcs,
                dcs_pt,
                self._coalition,
                self.enemy_cp_poly,
                threat_zone=self.threat_zone,
            ) + segment_exposure_score(
                dcs_pt,
                self._ip_dcs,
                self._coalition,
                self.enemy_cp_poly,
                threat_zone=self.threat_zone,
            )

        best = min(candidates, key=score)
        return self._target.new_in_same_map(best.x, best.y)
