from __future__ import annotations

from typing import Optional, TYPE_CHECKING

from dcs import Point
from shapely.geometry import MultiPolygon, Point as ShapelyPoint

from game.flightplan.corridor import enemy_control_point_buffer, segment_exposure_score

if TYPE_CHECKING:
    from game.coalition import Coalition


class RefuelZoneGeometry:
    def __init__(
        self,
        package_home: Point,
        join: Point,
        coalition: Coalition,
        enemy_cp_poly: Optional[MultiPolygon] = None,
    ) -> None:
        self.package_home = package_home
        self.join = join
        self.coalition = coalition
        self._enemy_cp_poly = enemy_cp_poly

    def _candidate_points(self) -> list[tuple[float, Point]]:
        distance = self.package_home.distance_to_point(self.join)
        if distance <= 0:
            return [(0.75, self.package_home)]
        heading = self.package_home.heading_between_point(self.join)
        candidates: list[tuple[float, Point]] = []
        for frac in (0.75, 0.60, 0.45, 0.30, 0.20):
            candidates.append(
                (frac, self.package_home.point_from_heading(heading, distance * frac))
            )
        for offset in (-30.0, 30.0, -60.0, 60.0, -90.0, 90.0):
            candidates.append(
                (
                    0.50,
                    self.package_home.point_from_heading(
                        heading + offset, distance * 0.50
                    ),
                )
            )
        for offset in (-45.0, 45.0):
            candidates.append(
                (
                    0.35,
                    self.package_home.point_from_heading(
                        heading + offset, distance * 0.35
                    ),
                )
            )
        return candidates

    def find_best_refuel_point(self) -> Point:
        """Select a safe refuel track point with 3-tier fallbacks for giant SAM rings.

        Tier 1: Outside both threat_zone and enemy CP buffer.
        Tier 2: Outside enemy CP buffer only (SM-6 / SA-5 fallback).
        Tier 3: Original 0.75 * (home -> join) midpoint.
        """
        threat_zone = self.coalition.opponent.threat_zone.all
        enemy_cp_poly = (
            enemy_control_point_buffer(self.coalition, exclude_near=self.package_home)
            if self._enemy_cp_poly is None
            else self._enemy_cp_poly
        )
        candidates = self._candidate_points()
        default_point = candidates[0][1]

        def score(entry: tuple[float, Point]) -> tuple[float, float]:
            frac, pt = entry
            exposure = segment_exposure_score(
                self.package_home,
                pt,
                self.coalition,
                enemy_cp_poly,
                threat_zone=threat_zone,
            )
            # Prefer low exposure from home, breaking ties toward the original 0.75 leg.
            return (exposure, abs(frac - 0.75))

        tier1 = [
            entry
            for entry in candidates
            if (
                threat_zone.is_empty
                or not threat_zone.intersects(ShapelyPoint(entry[1].x, entry[1].y))
            )
            and (
                enemy_cp_poly.is_empty
                or not enemy_cp_poly.intersects(ShapelyPoint(entry[1].x, entry[1].y))
            )
        ]
        if tier1:
            return min(tier1, key=score)[1]

        tier2 = [
            entry
            for entry in candidates
            if enemy_cp_poly.is_empty
            or not enemy_cp_poly.intersects(ShapelyPoint(entry[1].x, entry[1].y))
        ]
        if tier2:
            return min(tier2, key=score)[1]

        return default_point
