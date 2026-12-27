from __future__ import annotations

import math
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from dcs.mapping import LatLng, Point
from dcs.ships import CV_1143_5, CVN_73, Forrestal, LHA_Tarawa
from dcs.terrain.persiangulf import PersianGulf
from shapely.geometry import LineString

from game.missiongenerator.carrier_navigation import (
    angled_deck_offset_degrees,
    compute_recovery_heading_and_speed,
    is_leg_in_open_water,
    plan_carrier_recovery_leg,
)
from game.settings import Settings
from game.theater.landmap import load_landmap
from game.utils import knots

PG_LANDMAP_PATH = Path("resources/theaters/persian gulf/landmap.p")


def _wod_components_along_angled_deck(
    brc_deg: float,
    ship_kts: float,
    wind_from_deg: float,
    wind_kts: float,
    deck_angle_deg: float,
) -> tuple[float, float]:
    """Return (along_fb_kts, starboard_crosswind_kts) relative to angled deck centerline."""
    fb_deg = brc_deg - deck_angle_deg
    alpha = math.radians(deck_angle_deg)
    rel_wind = math.radians(wind_from_deg - fb_deg)
    along = ship_kts * math.cos(alpha) + wind_kts * math.cos(rel_wind)
    xwind = ship_kts * math.sin(alpha) + wind_kts * math.sin(rel_wind)
    return along, xwind


@pytest.mark.parametrize(
    ("carrier_cls", "expected_angle"),
    [
        (CVN_73, 9.0),
        (Forrestal, 10.5),
        (CV_1143_5, 7.0),
        (LHA_Tarawa, 0.0),
    ],
)
def test_angled_deck_zero_crosswind_and_25kt_wod(
    carrier_cls: Any, expected_angle: float
) -> None:
    assert angled_deck_offset_degrees(carrier_cls) == expected_angle

    # Wind blowing FROM 000 deg (so DCS wind.direction TO = 180 deg) at 10 kts.
    wind_kts = 10.0
    brc, speed = compute_recovery_heading_and_speed(
        wind_direction_to_deg=180.0,
        wind_speed_mps=knots(wind_kts).meters_per_second,
        deck_angle_deg=expected_angle,
    )

    along, xwind = _wod_components_along_angled_deck(
        brc.degrees, speed.knots, 0.0, wind_kts, expected_angle
    )
    assert along == pytest.approx(25.0, abs=0.15)
    assert xwind == pytest.approx(0.0, abs=0.15)
    if expected_angle > 0:
        assert brc.degrees != pytest.approx(0.0, abs=1.0)
    else:
        assert brc.degrees == pytest.approx(0.0, abs=0.5)


def test_high_wind_clamps_carrier_speed_positive_never_reverse() -> None:
    brc, speed = compute_recovery_heading_and_speed(
        wind_direction_to_deg=90.0,
        wind_speed_mps=knots(35.0).meters_per_second,
        deck_angle_deg=9.0,
    )
    assert speed.knots == pytest.approx(5.0, abs=1e-6)
    assert speed.knots <= 27.0 + 1e-6
    assert 0 <= brc.degrees < 360


def test_persian_gulf_coastal_and_strait_recovery_never_hits_land() -> None:
    landmap = load_landmap(PG_LANDMAP_PATH)
    assert landmap is not None
    terrain = PersianGulf()
    theater = SimpleNamespace(
        landmap=landmap,
        terrain=terrain,
        is_in_sea=lambda pt: (
            bool(landmap.sea_zones.contains(LineString([(pt.x, pt.y), (pt.x, pt.y)])))
        ),
    )

    test_positions = [
        ("Central Gulf", 25.8, 53.5),
        ("Near Abu Musa", 25.85, 55.2),
        ("Strait of Hormuz Narrow", 26.45, 56.45),
        ("Near Qeshm Island", 26.25, 56.25),
        ("Gulf of Oman", 25.5, 57.2),
    ]

    for label, lat, lon in test_positions:
        start = Point.from_latlng(LatLng(lat, lon), terrain)
        for wind_dir in range(0, 360, 45):
            leg = plan_carrier_recovery_leg(
                start=start,
                wind_direction_to_deg=float(wind_dir),
                wind_speed_mps=knots(12.0).meters_per_second,
                theater=cast(Any, theater),
                carrier_type=CVN_73,
                mission_duration=timedelta(minutes=60),
                min_standoff_nm=10.0,
                realistic_heading=True,
            )
            assert (
                leg is not None
            ), f"Expected safe open-water leg for {label} wind={wind_dir}"
            assert 5.0 <= leg.speed.knots <= 27.0
            line = LineString(
                [(start.x, start.y), (leg.destination.x, leg.destination.y)]
            )
            assert landmap.sea_zones.contains(
                line
            ), f"{label} wind={wind_dir}: leg exited sea_zones!"
            assert not landmap.inclusion_zones.intersects(
                line
            ), f"{label} wind={wind_dir}: leg intersected land!"
            assert not landmap.exclusion_zones.intersects(
                line
            ), f"{label} wind={wind_dir}: leg intersected island/exclusion zone!"


def test_persian_gulf_open_water_enforces_configured_standoff() -> None:
    landmap = load_landmap(PG_LANDMAP_PATH)
    assert landmap is not None
    terrain = PersianGulf()
    theater = SimpleNamespace(landmap=landmap, terrain=terrain)

    # Central Persian Gulf has ~50 NM clearance — 10 NM standoff must be strictly upheld.
    start = Point.from_latlng(LatLng(25.8, 53.5), terrain)
    leg = plan_carrier_recovery_leg(
        start=start,
        wind_direction_to_deg=180.0,
        wind_speed_mps=knots(10.0).meters_per_second,
        theater=cast(Any, theater),
        carrier_type=CVN_73,
        mission_duration=timedelta(minutes=60),
        min_standoff_nm=10.0,
        realistic_heading=True,
    )
    assert leg is not None
    assert is_leg_in_open_water(
        start, leg.destination, cast(Any, theater), min_clearance_m=10.0 * 1852.0
    )


def test_carrier_settings_legacy_save_migration() -> None:
    restored = Settings.__new__(Settings)
    restored.__setstate__({})
    assert restored.carrier_min_standoff_nm == 10
    assert restored.carrier_realistic_recovery_heading is True


def test_fast_fallback_course_covers_full_mission_duration_in_strong_onshore_wind() -> (
    None
):
    landmap = load_landmap(PG_LANDMAP_PATH)
    assert landmap is not None
    terrain = PersianGulf()
    theater = SimpleNamespace(landmap=landmap, terrain=terrain)

    # Central-north Persian Gulf with strong 18 kt wind blowing FROM north
    # (ideal into-wind heading is slow ~7 kts north toward Iran, forcing a
    # faster crosswind/downwind fallback leg). The fallback leg MUST scale to
    # its actual faster speed so the carrier doesn't stop mid-mission.
    start = Point.from_latlng(LatLng(26.15, 54.0), terrain)
    mission_duration = timedelta(minutes=60)
    leg = plan_carrier_recovery_leg(
        start=start,
        wind_direction_to_deg=180.0,  # wind FROM 000 deg (north)
        wind_speed_mps=knots(18.0).meters_per_second,
        theater=cast(Any, theater),
        carrier_type=CVN_73,
        mission_duration=mission_duration,
        min_standoff_nm=10.0,
        realistic_heading=True,
    )
    assert leg is not None
    # Distance must be enough for at least the full 60-minute mission at leg.speed.
    assert (
        leg.distance_m
        >= leg.speed.meters_per_second * mission_duration.total_seconds() - 1.0
    )
