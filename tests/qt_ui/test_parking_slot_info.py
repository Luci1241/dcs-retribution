from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

from game.theater.controlpoint import OffMapSpawn, ParkingType
from qt_ui.windows.parking_info import (
    ParkingCache,
    compute_parking_breakdown,
)


def _slot(
    *,
    airplanes: bool = True,
    helicopter: bool = False,
    large: bool = False,
    shelter: bool = False,
) -> Any:
    return SimpleNamespace(
        airplanes=airplanes,
        helicopter=helicopter,
        large=large,
        shelter=shelter,
    )


def test_airfield_parking_breakdown_and_cache_hits() -> None:
    scan_calls = {"count": 0}

    def _free_slots(_dcs_type: Any) -> list[Any]:
        scan_calls["count"] += 1
        return [object(), object(), object()]

    slots = [
        _slot(airplanes=True, large=True),
        _slot(airplanes=True, large=True),
        _slot(airplanes=True, large=False, shelter=True),
        _slot(airplanes=True, large=False, shelter=True),
        _slot(airplanes=True, large=False, shelter=False),
        _slot(airplanes=False, helicopter=True),
        _slot(airplanes=True, helicopter=True),
    ]

    def _total_parking(pt: ParkingType) -> int:
        if (
            pt.include_fixed_wing
            and pt.include_fixed_wing_stol
            and pt.include_rotary_wing
        ):
            return 10
        if pt.include_fixed_wing_stol and not pt.include_fixed_wing:
            return 2
        if pt.include_rotary_wing and not pt.include_fixed_wing:
            return 1
        return 7

    cp = SimpleNamespace(
        name="Al Dhafra",
        is_fleet=False,
        parking_slots=slots,
        airport=SimpleNamespace(free_parking_slots=_free_slots),
        allocated_aircraft=lambda _pt: SimpleNamespace(total_present=4, total_value=6),
        total_aircraft_parking=_total_parking,
    )
    ac = SimpleNamespace(variant_id="F-16C", dcs_unit_type=object())
    cache: ParkingCache = {}

    info = compute_parking_breakdown(cast(Any, cp), aircraft=cast(Any, ac), cache=cache)
    assert info.total_capacity == 10
    assert info.current_aircraft == 4
    assert info.projected_aircraft == 6
    assert info.free_current == 6
    assert info.free_projected == 4
    assert info.large_slots == 2
    assert info.fighter_slots == 3
    assert info.shelter_slots == 2
    assert info.helicopter_slots == 2  # 1 helo-only slot + 1 extra helipad
    assert info.mixed_slots == 1
    assert info.ground_spawns == 2
    assert info.compatible_slots == 3
    assert "Large: 2" in info.format_breakdown_line()
    assert "Fighter/Std: 3 (2 HAS)" in info.format_breakdown_line()
    assert "Helo: 2" in info.format_breakdown_line()
    assert "proj 6/10" in info.format_flight_creator_label()
    assert "3 compatible slots" in info.format_flight_creator_label()

    # Second call with same cache must not re-run expensive pydcs parking scan.
    info2 = compute_parking_breakdown(
        cast(Any, cp), aircraft=cast(Any, ac), cache=cache
    )
    assert info2 is info
    assert scan_calls["count"] == 1


def test_carrier_and_offmap_parking_breakdown() -> None:
    carrier = SimpleNamespace(
        name="CVN-73",
        is_fleet=True,
        parking_slots=[],
        allocated_aircraft=lambda _pt: SimpleNamespace(
            total_present=24, total_value=24
        ),
        total_aircraft_parking=lambda _pt: 90,
    )
    cv_info = compute_parking_breakdown(cast(Any, carrier))
    assert cv_info.total_capacity == 90
    assert cv_info.helicopter_slots == 0
    assert cv_info.ground_spawns == 0
    assert "24/90 used" in cv_info.format_flight_creator_label()

    offmap = OffMapSpawn.__new__(OffMapSpawn)
    offmap.name = "Off-Map North"
    off_info = compute_parking_breakdown(offmap)
    assert off_info.is_offmap is True
    assert "unlimited" in off_info.format_flight_creator_label().lower()


def test_parking_info_not_imported_in_game_planner_loops() -> None:
    game_dir = Path("game")
    offenders = [
        str(p)
        for p in game_dir.rglob("*.py")
        if "parking_info" in p.read_text(encoding="utf-8")
    ]
    assert offenders == []
