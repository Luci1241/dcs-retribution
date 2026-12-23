from __future__ import annotations

from typing import TYPE_CHECKING

import shapely.ops
from dcs import Point
from shapely.geometry import MultiPolygon, Point as ShapelyPoint, Polygon

from game.flightplan.corridor import as_multipolygon, enemy_control_point_buffer
from game.utils import nautical_miles

if TYPE_CHECKING:
    from game.coalition import Coalition
    from game.theater import ConflictTheater


class HoldZoneGeometry:
    """Defines the zones used for finding optimal hold point placement.

    The zones themselves are stored in the class rather than just the resulting hold
    point so that the zones can be drawn in the map for debugging purposes.
    """

    def __init__(
        self,
        target: Point,
        home: Point,
        ip: Point,
        join: Point,
        coalition: Coalition,
        theater: ConflictTheater,
    ) -> None:
        self._target = target
        self._home_dcs = home
        self._hold_distance = coalition.doctrine.hold_distance
        # Hold points are placed one of two ways. Either approach guarantees:
        #
        # * Safe hold point.
        # * Minimum distance to the join point.
        # * Not closer to the target than the join point.
        #
        # 1. As near the join point as possible with a specific distance from the
        #    departure airfield. This prevents loitering directly above the airfield but
        #    also keeps the hold point close to the departure airfield.
        #
        # 2. Alternatively, if the entire home zone is excluded by the above criteria,
        #    as near the departure airfield as possible within a minimum distance from
        #    the join point, with a restricted turn angle at the join point.
        self.threat_zone = coalition.opponent.threat_zone.all
        self.enemy_cp_poly = enemy_control_point_buffer(coalition, exclude_near=home)
        self.home = ShapelyPoint(home.x, home.y)

        self.join = ShapelyPoint(join.x, join.y)
        self.join_bubble = self.join.buffer(coalition.doctrine.push_distance.meters)

        join_to_target_distance = join.distance_to_point(target)
        self.target_bubble = ShapelyPoint(target.x, target.y).buffer(
            join_to_target_distance
        )

        self.home_bubble = self.home.buffer(self._hold_distance.meters)

        join_heading = ip.heading_between_point(join)
        large_distance = nautical_miles(400).meters
        turn_limit = 40
        join_limit_ccw = join.point_from_heading(
            join_heading - turn_limit, large_distance
        )
        join_limit_cw = join.point_from_heading(
            join_heading + turn_limit, large_distance
        )
        join_direction_limit_wedge = Polygon(
            [
                (join.x, join.y),
                (join_limit_ccw.x, join_limit_ccw.y),
                (join_limit_cw.x, join_limit_cw.y),
            ]
        )
        map_wedge = coalition.nav_mesh.map_bounds(theater).intersection(
            join_direction_limit_wedge
        )

        # Tier 1: Avoid threat_zone AND enemy CP standoff buffer.
        excluded_tier1 = as_multipolygon(
            shapely.ops.unary_union(
                [
                    self.join_bubble,
                    self.target_bubble,
                    self.threat_zone,
                    self.enemy_cp_poly,
                ]
            )
        )
        permissible_tier1 = as_multipolygon(
            map_wedge.difference(excluded_tier1).difference(self.home_bubble)
        )
        preferred_tier1 = self.home_bubble.boundary.difference(excluded_tier1)

        if not preferred_tier1.is_empty or not permissible_tier1.is_empty:
            self.excluded_zones: MultiPolygon = excluded_tier1
            self.permissible_zones: MultiPolygon = permissible_tier1
            self.preferred_lines = preferred_tier1
            return

        # Tier 2: Original upstream behavior (ignore enemy CP buffer).
        self.excluded_zones = as_multipolygon(
            shapely.ops.unary_union(
                [self.join_bubble, self.target_bubble, self.threat_zone]
            )
        )
        self.permissible_zones = as_multipolygon(
            map_wedge.difference(self.excluded_zones).difference(self.home_bubble)
        )
        self.preferred_lines = self.home_bubble.boundary.difference(self.excluded_zones)

    def find_best_hold_point(self) -> Point:
        if not self.preferred_lines.is_empty:
            hold, _ = shapely.ops.nearest_points(self.preferred_lines, self.join)
            return self._target.new_in_same_map(hold.x, hold.y)
        if not self.permissible_zones.is_empty:
            hold, _ = shapely.ops.nearest_points(self.permissible_zones, self.home)
            return self._target.new_in_same_map(hold.x, hold.y)

        # Tier 3 (SM-6 / SA-5 crash guard): hold opposite target from home.
        away_heading = self._target.heading_between_point(self._home_dcs)
        return self._home_dcs.point_from_heading(
            away_heading, self._hold_distance.meters
        )
