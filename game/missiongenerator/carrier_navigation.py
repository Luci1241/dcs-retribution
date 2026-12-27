from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import timedelta
from typing import Optional, Type, TYPE_CHECKING

from dcs.mapping import Point
from dcs.ships import (
    CV_1143_5,
    CVN_71,
    CVN_72,
    CVN_73,
    CVN_75,
    Forrestal,
    KUZNECOW,
    Stennis,
    VINSON,
)
from dcs.unittype import ShipType
from shapely.geometry import LineString, Point as ShpPoint
from shapely.geometry.base import BaseGeometry

from game.utils import Heading, Speed, knots, meters, mps, nautical_miles

if TYPE_CHECKING:
    from game.theater import ConflictTheater
    from game.theater.landmap import Landmap

TARGET_WOD_KTS = 25.0
MIN_CARRIER_SPEED_KTS = 5.0
MAX_CARRIER_SPEED_KTS = 27.0

# Port-side angled landing deck offsets (degrees counter-clockwise from BRC).
_NIMITZ_CARRIERS: tuple[Type[ShipType], ...] = (
    Stennis,
    CVN_71,
    CVN_72,
    CVN_73,
    CVN_75,
    VINSON,
)
_KUZNETSOV_CARRIERS: tuple[Type[ShipType], ...] = (KUZNECOW, CV_1143_5)


@dataclass(frozen=True)
class CarrierRecoveryLeg:
    brc: Heading
    speed: Speed
    destination: Point
    deck_angle_deg: float
    distance_m: float


def angled_deck_offset_degrees(carrier_type: Optional[Type[ShipType]]) -> float:
    """Return the port-side angled landing deck offset in degrees for a carrier class."""
    if carrier_type is None:
        return 0.0
    if carrier_type is Forrestal:
        return 10.5
    if carrier_type in _NIMITZ_CARRIERS:
        return 9.0
    if carrier_type in _KUZNETSOV_CARRIERS:
        return 7.0
    return 0.0


def _clamp_speed_kts(speed_kts: float) -> float:
    return max(MIN_CARRIER_SPEED_KTS, min(MAX_CARRIER_SPEED_KTS, speed_kts))


def compute_recovery_heading_and_speed(
    wind_direction_to_deg: float,
    wind_speed_mps: float,
    deck_angle_deg: float,
    *,
    target_wod_kts: float = TARGET_WOD_KTS,
) -> tuple[Heading, Speed]:
    """Compute realistic carrier BRC and speed for wind down the angled deck.

    DCS ``wind.direction`` is the direction the wind blows *toward*, so the
    ambient wind blows *from* ``wind_direction_to_deg + 180``.
    """
    wind_from = Heading.from_degrees(wind_direction_to_deg).opposite
    wind_kts = max(0.0, mps(wind_speed_mps).knots)

    if deck_angle_deg <= 0.0 or wind_kts <= 0.05:
        speed_kts = _clamp_speed_kts(target_wod_kts - wind_kts)
        return wind_from, knots(speed_kts)

    alpha = math.radians(deck_angle_deg)
    sin_a = math.sin(alpha)
    cos_a = math.cos(alpha)
    min_wind_for_zero_xwind = target_wod_kts * sin_a

    if wind_kts >= min_wind_for_zero_xwind:
        # Exact zero-crosswind solution with combined WOD == target_wod_kts
        # along the angled deck centerline (FB = BRC - deck_angle_deg).
        disc = max(0.0, wind_kts * wind_kts - min_wind_for_zero_xwind**2)
        speed_kts = _clamp_speed_kts(target_wod_kts * cos_a - math.sqrt(disc))
        sin_beta = max(-1.0, min(1.0, (speed_kts * sin_a) / wind_kts))
        beta_deg = math.degrees(math.asin(sin_beta))
    else:
        # Light wind: place the breeze 90 deg to port of the angled deck to
        # cancel as much deck-angle crosswind as physically possible.
        speed_kts = _clamp_speed_kts(target_wod_kts / cos_a)
        beta_deg = 90.0

    brc = Heading.from_degrees(wind_from.degrees + deck_angle_deg + beta_deg)
    return brc, knots(speed_kts)


def speed_for_fallback_course(
    brc: Heading,
    wind_direction_to_deg: float,
    wind_speed_mps: float,
    deck_angle_deg: float,
    *,
    target_wod_kts: float = TARGET_WOD_KTS,
) -> Speed:
    """Compute carrier speed to maximize along-deck WOD on a constrained course."""
    wind_from = Heading.from_degrees(wind_direction_to_deg).opposite
    wind_kts = max(0.0, mps(wind_speed_mps).knots)
    fb_deg = brc.degrees - deck_angle_deg
    rel_wind_rad = math.radians(wind_from.degrees - fb_deg)
    wind_along_fb = wind_kts * math.cos(rel_wind_rad)
    cos_a = max(0.5, math.cos(math.radians(deck_angle_deg)))
    speed_kts = _clamp_speed_kts((target_wod_kts - wind_along_fb) / cos_a)
    return knots(speed_kts)


def point_hazard_clearance_m(point: Point, landmap: Landmap) -> float:
    """Return distance (meters) from a point to the nearest land, exclusion, or sea border."""
    return _geom_hazard_clearance_m(ShpPoint(point.x, point.y), landmap)


def _geom_hazard_clearance_m(geom: BaseGeometry, landmap: Landmap) -> float:
    distances: list[float] = []
    if not landmap.inclusion_zones.is_empty:
        distances.append(float(geom.distance(landmap.inclusion_zones)))
    if not landmap.exclusion_zones.is_empty:
        distances.append(float(geom.distance(landmap.exclusion_zones)))
    if not landmap.sea_zones.is_empty:
        distances.append(float(geom.distance(landmap.sea_zones.boundary)))
    return min(distances) if distances else math.inf


def is_leg_in_open_water(
    start: Point,
    end: Point,
    theater: ConflictTheater,
    min_clearance_m: float = 0.0,
) -> bool:
    """Return True iff the entire segment ``start -> end`` stays in open water.

    When ``theater.landmap`` is available, checks strict containment in
    ``sea_zones``, non-intersection with ``inclusion_zones`` and
    ``exclusion_zones``, and coastline/island/border standoff clearance.
    If ``start`` already sits inside ``min_clearance_m`` (for example, a carrier
    spawned close to shore in a tight strait), requires the leg to stay at least
    as clear as the start point (never steaming closer to shore).
    """
    landmap = getattr(theater, "landmap", None)
    if landmap is None:
        dist_m = start.distance_to_point(end)
        steps = max(10, int(dist_m / 2000.0) + 1)
        heading = start.heading_between_point(end)
        for i in range(1, steps + 1):
            sample = start.point_from_heading(heading, dist_m * (i / steps))
            if not theater.is_in_sea(sample):
                return False
        return True

    line = LineString([(start.x, start.y), (end.x, end.y)])
    if not landmap.sea_zones.contains(line):
        return False
    if not landmap.inclusion_zones.is_empty and landmap.inclusion_zones.intersects(
        line
    ):
        return False
    if not landmap.exclusion_zones.is_empty and landmap.exclusion_zones.intersects(
        line
    ):
        return False

    if min_clearance_m <= 0.0:
        return True

    start_clearance = _geom_hazard_clearance_m(ShpPoint(start.x, start.y), landmap)
    if start_clearance >= min_clearance_m:
        return _geom_hazard_clearance_m(line, landmap) >= min_clearance_m

    # Carrier already started closer than desired standoff: never steam closer
    # to land/islands/border than where we started, and end further clear.
    hard_floor = max(250.0, start_clearance * 0.9)
    if _geom_hazard_clearance_m(line, landmap) < hard_floor:
        return False
    end_clearance = _geom_hazard_clearance_m(ShpPoint(end.x, end.y), landmap)
    return end_clearance >= min(min_clearance_m, start_clearance)


def _heading_search_offsets() -> list[int]:
    offsets = [0]
    for deg in range(5, 180, 5):
        offsets.append(deg)
        offsets.append(-deg)
    offsets.append(180)
    return offsets


def plan_carrier_recovery_leg(
    start: Point,
    wind_direction_to_deg: float,
    wind_speed_mps: float,
    theater: ConflictTheater,
    carrier_type: Optional[Type[ShipType]],
    mission_duration: timedelta,
    *,
    min_standoff_nm: float = 10.0,
    realistic_heading: bool = True,
) -> Optional[CarrierRecoveryLeg]:
    """Plan a collision-free carrier recovery steam leg over the mission window.

    Tries the ideal recovery heading first (angled-deck WOD when
    ``realistic_heading`` is True, or straight-into-wind otherwise), then falls
    back symmetrically to the nearest open-water heading so carriers never steam
    onto land, islands, shoals, or out of map bounds.
    """
    deck_angle = angled_deck_offset_degrees(carrier_type) if realistic_heading else 0.0
    ideal_brc, ideal_speed = compute_recovery_heading_and_speed(
        wind_direction_to_deg, wind_speed_mps, deck_angle
    )

    window_s = max(1800.0, mission_duration.total_seconds() * 1.25)
    max_leg_m = nautical_miles(55).meters
    min_full_leg_m = nautical_miles(10).meters

    standoff_m = max(0.0, nautical_miles(min_standoff_nm).meters)
    standoff_tiers: list[float] = [standoff_m]
    for fallback_nm in (5.0, 2.0, 1.0, 0.25):
        fb_m = nautical_miles(fallback_nm).meters
        if fb_m < standoff_m:
            standoff_tiers.append(fb_m)
    if standoff_tiers[-1] > 0.0:
        standoff_tiers.append(0.0)

    offsets = _heading_search_offsets()

    # Pass 1 & 2: Full mission-window leg length, relaxing standoff only if needed.
    # Always compute leg distance from the candidate heading's actual speed so a
    # faster crosswind/downwind fallback leg still covers the full mission window.
    for clearance_m in standoff_tiers:
        for offset in offsets:
            brc = Heading.from_degrees(ideal_brc.degrees + offset)
            speed = (
                ideal_speed
                if offset == 0
                else speed_for_fallback_course(
                    brc, wind_direction_to_deg, wind_speed_mps, deck_angle
                )
            )
            leg_m = max(
                min_full_leg_m,
                min(max_leg_m, speed.meters_per_second * window_s),
            )
            dest = start.point_from_heading(brc.degrees, leg_m)
            if is_leg_in_open_water(start, dest, theater, clearance_m):
                return CarrierRecoveryLeg(
                    brc=brc,
                    speed=speed,
                    destination=dest,
                    deck_angle_deg=deck_angle,
                    distance_m=leg_m,
                )

    # Pass 3: Tight straits / bays — shorten leg length while keeping 100% open water.
    for frac in (0.65, 0.4, 0.25):
        for clearance_m in (min(standoff_m, meters(500).meters), 0.0):
            for offset in offsets:
                brc = Heading.from_degrees(ideal_brc.degrees + offset)
                speed = (
                    ideal_speed
                    if offset == 0
                    else speed_for_fallback_course(
                        brc, wind_direction_to_deg, wind_speed_mps, deck_angle
                    )
                )
                leg_m = max(
                    nautical_miles(3).meters,
                    min(max_leg_m, speed.meters_per_second * window_s) * frac,
                )
                dest = start.point_from_heading(brc.degrees, leg_m)
                if is_leg_in_open_water(start, dest, theater, clearance_m):
                    return CarrierRecoveryLeg(
                        brc=brc,
                        speed=speed,
                        destination=dest,
                        deck_angle_deg=deck_angle,
                        distance_m=leg_m,
                    )

    return None
