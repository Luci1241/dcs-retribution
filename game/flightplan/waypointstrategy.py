from __future__ import annotations

import math
from abc import abstractmethod, ABC
from collections.abc import Iterator, Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
from dcs.mapping import heading_between_points
from shapely.geometry import Point, MultiPolygon, Polygon
from shapely.geometry.base import BaseGeometry as Geometry, BaseGeometry
from shapely.ops import nearest_points

from game.utils import Distance, nautical_miles, Heading


def angle_between_points(a: Point, b: Point) -> float:
    return heading_between_points(a.x, a.y, b.x, b.y)


def point_at_heading(p: Point, heading: Heading, distance: Distance) -> Point:
    rad_heading = heading.radians
    return Point(
        p.x + math.cos(rad_heading) * distance.meters,
        p.y + math.sin(rad_heading) * distance.meters,
    )


class Prerequisite(ABC):
    @abstractmethod
    def is_satisfied(self) -> bool: ...

    @abstractmethod
    def describe_debug_info(
        self, to_geojson: Callable[[BaseGeometry], dict[str, Any]]
    ) -> dict[str, Any]: ...


class DistancePrerequisite(Prerequisite):
    def __init__(self, a: Point, b: Point, min_range: Distance) -> None:
        self.a = a
        self.b = b
        self.min_range = min_range

    def is_satisfied(self) -> bool:
        return self.a.distance(self.b) >= self.min_range.meters

    def describe_debug_info(
        self, to_geojson: Callable[[BaseGeometry], dict[str, Any]]
    ) -> dict[str, Any]:
        return {
            "requirement": f"at least {self.min_range} between",
            "satisfied": self.is_satisfied(),
            "subject": to_geojson(self.a),
            "target": to_geojson(self.b),
        }


class SafePrerequisite(Prerequisite):
    def __init__(self, point: Point, threat_zones: MultiPolygon) -> None:
        self.point = point
        self.threat_zones = threat_zones

    def is_satisfied(self) -> bool:
        return not self.threat_zones.intersects(self.point)

    def describe_debug_info(
        self, to_geojson: Callable[[BaseGeometry], dict[str, Any]]
    ) -> dict[str, Any]:
        return {
            "requirement": "is safe",
            "satisfied": self.is_satisfied(),
            "subject": to_geojson(self.point),
        }


class PrerequisiteBuilder:
    def __init__(
        self, subject: Point, threat_zones: MultiPolygon, strategy: WaypointStrategy
    ) -> None:
        self.subject = subject
        self.threat_zones = threat_zones
        self.strategy = strategy

    def is_safe(self) -> None:
        self.strategy.add_prerequisite(
            SafePrerequisite(self.subject, self.threat_zones)
        )

    def min_distance_from(self, target: Point, distance: Distance) -> None:
        self.strategy.add_prerequisite(
            DistancePrerequisite(self.subject, target, distance)
        )


@dataclass(frozen=True)
class ThreatTolerance:
    target: Point
    target_buffer: Distance
    tolerance: Distance


class RequirementBuilder:
    def __init__(self, threat_zones: MultiPolygon, strategy: WaypointStrategy) -> None:
        self.threat_zones = threat_zones
        self.strategy = strategy

    def safe(self) -> None:
        self.strategy.exclude_threat_zone()

    def at_least(self, distance: Distance) -> DistanceRequirementBuilder:
        return DistanceRequirementBuilder(self.strategy, min_distance=distance)

    def at_most(self, distance: Distance) -> DistanceRequirementBuilder:
        return DistanceRequirementBuilder(self.strategy, max_distance=distance)

    def maximum_turn_to(
        self, turn_point: Point, next_point: Point, turn_limit: Heading
    ) -> None:
        large_distance = nautical_miles(400)
        next_heading = Heading.from_degrees(
            angle_between_points(next_point, turn_point)
        )
        limit_ccw = point_at_heading(
            turn_point, next_heading - turn_limit, large_distance
        )
        limit_cw = point_at_heading(
            turn_point, next_heading + turn_limit, large_distance
        )

        allowed_wedge = Polygon([turn_point, limit_ccw, limit_cw])
        self.strategy.exclude(
            f"restrict turn from {turn_point} to {next_point} to {turn_limit}",
            turn_point.buffer(large_distance.meters).difference(allowed_wedge),
        )


class DistanceRequirementBuilder:
    def __init__(
        self,
        strategy: WaypointStrategy,
        min_distance: Distance | None = None,
        max_distance: Distance | None = None,
    ) -> None:
        if min_distance is None and max_distance is None:
            raise ValueError
        self.strategy = strategy
        self.min_distance = min_distance
        self.max_distance = max_distance

    def away_from(self, target: Point, description: str | None = None) -> None:
        if description is None:
            description = str(target)

        if self.min_distance is not None:
            self.strategy.exclude(
                f"at least {self.min_distance} away from {description}",
                target.buffer(self.min_distance.meters),
            )
        if self.max_distance is not None:
            self.strategy.exclude_beyond(
                f"at most {self.max_distance} away from {description}",
                target.buffer(self.max_distance.meters),
            )


@dataclass(frozen=True)
class WaypointDebugInfo:
    description: str
    geometry: BaseGeometry

    def to_geojson(
        self, to_geojson: Callable[[BaseGeometry], dict[str, Any]]
    ) -> dict[str, Any]:
        return {
            "type": "Feature",
            "properties": {
                "description": self.description,
            },
            "geometry": to_geojson(self.geometry),
        }


_MAX_AREA: Polygon = Point(0, 0).buffer(2_000_000)


class WaypointStrategy:
    def __init__(self, threat_zones: MultiPolygon) -> None:
        self.threat_zones = threat_zones
        self._base_threat_zones = threat_zones
        self.prerequisites: list[Prerequisite] = []
        self._max_area = _MAX_AREA
        self._allowed_area: BaseGeometry | None = None
        self._ops: list[tuple[str, str, Any]] = []
        self._ops_evaluated = False
        self._debug_infos: list[WaypointDebugInfo] = []
        self._threat_tolerance: ThreatTolerance | None = None
        self._pending_threat_tolerance: tuple[Point, Distance, Distance] | None = None
        self._threat_zones_resolved = False
        self.point_for_nearest_solution: Point | None = None

    @property
    def allowed_area(self) -> BaseGeometry:
        self._ensure_evaluated()
        assert self._allowed_area is not None
        return self._allowed_area

    @allowed_area.setter
    def allowed_area(self, value: BaseGeometry) -> None:
        self._allowed_area = value
        self._ops.clear()
        self._ops_evaluated = True

    @property
    def debug_infos(self) -> list[WaypointDebugInfo]:
        self._ensure_evaluated(include_debug=True)
        return self._debug_infos

    def _resolve_threat_zones(self) -> MultiPolygon:
        if not self._threat_zones_resolved:
            self._threat_zones_resolved = True
            if self._pending_threat_tolerance is not None:
                target, target_size, wiggle = self._pending_threat_tolerance
                if not self._base_threat_zones.is_empty:
                    min_distance_from_threat_to_target_buffer = target.buffer(
                        target_size.meters
                    ).distance(self._base_threat_zones.boundary)
                    if np.isfinite(min_distance_from_threat_to_target_buffer).all():
                        threat_mask = self._base_threat_zones.buffer(
                            -min_distance_from_threat_to_target_buffer - wiggle.meters
                        )
                        self._threat_tolerance = ThreatTolerance(
                            target, target_size, wiggle
                        )
                        self.threat_zones = self._base_threat_zones.difference(
                            threat_mask
                        )
        return self.threat_zones

    def _ensure_evaluated(self, include_debug: bool = False) -> None:
        if self._ops_evaluated and (not include_debug or self._debug_infos):
            return
        if not self._ops_evaluated:
            area: BaseGeometry = self._max_area
            for op, desc, payload in self._ops:
                if op == "exclude":
                    area = area.difference(payload)
                    if include_debug:
                        self._debug_infos.append(WaypointDebugInfo(desc, payload))
                elif op == "exclude_beyond":
                    area = area.intersection(payload)
                    if include_debug:
                        self._debug_infos.append(
                            WaypointDebugInfo(desc, self._max_area.difference(payload))
                        )
                elif op == "exclude_threat_zone":
                    tz = self._resolve_threat_zones()
                    if (tolerance := self._threat_tolerance) is not None:
                        tz_desc = (
                            f"safe with a {tolerance.tolerance} tolerance to a "
                            f"{tolerance.target_buffer} radius about {tolerance.target}"
                        )
                    else:
                        tz_desc = "safe"
                    area = area.difference(tz)
                    if include_debug:
                        self._debug_infos.append(WaypointDebugInfo(tz_desc, tz))
            self._allowed_area = area
            self._ops_evaluated = True
        elif include_debug and not self._debug_infos:
            for op, desc, payload in self._ops:
                if op == "exclude":
                    self._debug_infos.append(WaypointDebugInfo(desc, payload))
                elif op == "exclude_beyond":
                    self._debug_infos.append(
                        WaypointDebugInfo(desc, self._max_area.difference(payload))
                    )
                elif op == "exclude_threat_zone":
                    tz = self._resolve_threat_zones()
                    if (tolerance := self._threat_tolerance) is not None:
                        tz_desc = (
                            f"safe with a {tolerance.tolerance} tolerance to a "
                            f"{tolerance.target_buffer} radius about {tolerance.target}"
                        )
                    else:
                        tz_desc = "safe"
                    self._debug_infos.append(WaypointDebugInfo(tz_desc, tz))

    def add_prerequisite(self, prerequisite: Prerequisite) -> None:
        self.prerequisites.append(prerequisite)

    def prerequisite(self, subject: Point) -> PrerequisiteBuilder:
        return PrerequisiteBuilder(subject, self._resolve_threat_zones(), self)

    def exclude(self, description: str, geometry: Geometry) -> None:
        self._ops.append(("exclude", description, geometry))
        self._ops_evaluated = False
        self._debug_infos.clear()

    def exclude_beyond(self, description: str, geometry: Geometry) -> None:
        self._ops.append(("exclude_beyond", description, geometry))
        self._ops_evaluated = False
        self._debug_infos.clear()

    def exclude_threat_zone(self) -> None:
        self._ops.append(("exclude_threat_zone", "", None))
        self._ops_evaluated = False
        self._debug_infos.clear()

    def prerequisites_are_satisfied(self) -> bool:
        for prereq in self.prerequisites:
            if not prereq.is_satisfied():
                return False
        return True

    def require(self) -> RequirementBuilder:
        return RequirementBuilder(self._base_threat_zones, self)

    def threat_tolerance(
        self, target: Point, target_size: Distance, wiggle: Distance
    ) -> None:
        if self._base_threat_zones.is_empty:
            return
        self._pending_threat_tolerance = (target, target_size, wiggle)
        self._threat_zones_resolved = False
        self._ops_evaluated = False
        self._debug_infos.clear()

    def nearest(self, point: Point) -> None:
        if self.point_for_nearest_solution is not None:
            raise RuntimeError("WaypointStrategy.nearest() called more than once")
        self.point_for_nearest_solution = point

    def find(self) -> Point | None:
        if self.point_for_nearest_solution is None:
            raise RuntimeError(
                "Must call WaypointStrategy.nearest() before WaypointStrategy.find()"
            )

        if not self.prerequisites_are_satisfied():
            return None

        self._ensure_evaluated()
        assert self._allowed_area is not None
        try:
            return nearest_points(self._allowed_area, self.point_for_nearest_solution)[
                0
            ]
        except ValueError:
            # No solutions.
            return None

    def iter_debug_info(self) -> Iterator[WaypointDebugInfo]:
        self._ensure_evaluated(include_debug=True)
        yield from self._debug_infos
        solution = self.find()
        if solution is None:
            return
        yield WaypointDebugInfo("solution", solution)
