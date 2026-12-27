from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, TYPE_CHECKING

from game.theater.controlpoint import ControlPoint, OffMapSpawn, ParkingType

if TYPE_CHECKING:
    from game.dcs.aircrafttype import AircraftType


@dataclass(frozen=True)
class ParkingSlotBreakdown:
    """UI-only snapshot of a control point's parking capacity and usage.

    Computed lazily on UI inspection and cached per dialog instance so
    ``pydcs`` parking scans never run inside hot per-turn planner loops.
    """

    base_name: str
    is_offmap: bool
    total_capacity: int
    current_aircraft: int
    projected_aircraft: int
    large_slots: int
    fighter_slots: int
    shelter_slots: int
    helicopter_slots: int
    mixed_slots: int
    ground_spawns: int
    compatible_slots: Optional[int] = None

    @property
    def free_current(self) -> int:
        return max(0, self.total_capacity - self.current_aircraft)

    @property
    def free_projected(self) -> int:
        return self.total_capacity - self.projected_aircraft

    def format_breakdown_line(self) -> str:
        if self.is_offmap:
            return "Off-map spawn (unlimited parking)"
        parts: list[str] = []
        if self.large_slots:
            parts.append(f"Large: {self.large_slots}")
        if self.fighter_slots:
            has_txt = f" ({self.shelter_slots} HAS)" if self.shelter_slots else ""
            parts.append(f"Fighter/Std: {self.fighter_slots}{has_txt}")
        if self.helicopter_slots:
            parts.append(f"Helo: {self.helicopter_slots}")
        if self.mixed_slots:
            parts.append(f"Mixed: {self.mixed_slots}")
        if self.ground_spawns:
            parts.append(f"Ground: {self.ground_spawns}")
        return " · ".join(parts) if parts else f"Total: {self.total_capacity} slots"

    def format_flight_creator_label(self) -> str:
        if self.is_offmap:
            return f"{self.base_name}: Off-map spawn (unlimited parking)"
        usage = f"{self.current_aircraft}/{self.total_capacity} used"
        if self.projected_aircraft != self.current_aircraft:
            usage += f" (proj {self.projected_aircraft}/{self.total_capacity})"
        compat = (
            f" · {self.compatible_slots} compatible slots"
            if self.compatible_slots is not None
            else ""
        )
        return f"{self.base_name}: {usage}{compat}"

    def format_tooltip(self) -> str:
        if self.is_offmap:
            return f"{self.base_name} is an off-map spawn with unlimited capacity."
        lines = [
            f"Base: {self.base_name}",
            f"Current aircraft: {self.current_aircraft} / {self.total_capacity} ({self.free_current} free)",
            f"Projected next turn: {self.projected_aircraft} / {self.total_capacity} ({self.free_projected} free)",
            f"Breakdown: {self.format_breakdown_line()}",
        ]
        if self.compatible_slots is not None:
            lines.append(
                f"Compatible airfield slots for airframe: {self.compatible_slots}"
            )
        return "\n".join(lines)


ParkingCache = dict[tuple[int, Optional[str]], ParkingSlotBreakdown]


def compute_parking_breakdown(
    cp: ControlPoint,
    *,
    aircraft: Optional[AircraftType] = None,
    cache: Optional[ParkingCache] = None,
) -> ParkingSlotBreakdown:
    """Compute (or return cached) parking breakdown for a ControlPoint in the UI."""
    ac_key = aircraft.variant_id if aircraft is not None else None
    cache_key = (id(cp), ac_key)
    if cache is not None and cache_key in cache:
        return cache[cache_key]

    if isinstance(cp, OffMapSpawn):
        breakdown = ParkingSlotBreakdown(
            base_name=cp.name,
            is_offmap=True,
            total_capacity=0,
            current_aircraft=0,
            projected_aircraft=0,
            large_slots=0,
            fighter_slots=0,
            shelter_slots=0,
            helicopter_slots=0,
            mixed_slots=0,
            ground_spawns=0,
            compatible_slots=None,
        )
        if cache is not None:
            cache[cache_key] = breakdown
        return breakdown

    parking_all = ParkingType(fixed_wing=True, fixed_wing_stol=True, rotary_wing=True)
    parking_stol = ParkingType(
        fixed_wing=False, fixed_wing_stol=True, rotary_wing=False
    )
    parking_rotary = ParkingType(
        fixed_wing=False, fixed_wing_stol=False, rotary_wing=True
    )

    alloc = cp.allocated_aircraft(parking_all)
    total_capacity = cp.total_aircraft_parking(parking_all)
    is_fleet = bool(getattr(cp, "is_fleet", False))
    ground_spawns = 0 if is_fleet else cp.total_aircraft_parking(parking_stol)
    helipads = 0 if is_fleet else cp.total_aircraft_parking(parking_rotary)

    large_slots = 0
    fighter_slots = 0
    shelter_slots = 0
    helo_slots = 0
    mixed_slots = 0
    for slot in cp.parking_slots:
        if slot.airplanes and slot.helicopter:
            mixed_slots += 1
        elif slot.helicopter and not slot.airplanes:
            helo_slots += 1
        elif slot.airplanes:
            if getattr(slot, "large", False):
                large_slots += 1
            else:
                fighter_slots += 1
            if getattr(slot, "shelter", False):
                shelter_slots += 1

    helo_slots += helipads

    compatible_slots: Optional[int] = None
    if aircraft is not None:
        airport = getattr(cp, "airport", None)
        if airport is not None and hasattr(airport, "free_parking_slots"):
            try:
                # Inspect static compatibility on pydcs ParkingSlots without
                # mutating slot claims.
                compatible_slots = len(
                    airport.free_parking_slots(aircraft.dcs_unit_type)
                )
            except Exception:
                compatible_slots = None

    breakdown = ParkingSlotBreakdown(
        base_name=cp.name,
        is_offmap=False,
        total_capacity=total_capacity,
        current_aircraft=alloc.total_present,
        projected_aircraft=alloc.total_value,
        large_slots=large_slots,
        fighter_slots=fighter_slots,
        shelter_slots=shelter_slots,
        helicopter_slots=helo_slots,
        mixed_slots=mixed_slots,
        ground_spawns=ground_spawns,
        compatible_slots=compatible_slots,
    )
    if cache is not None:
        cache[cache_key] = breakdown
    return breakdown
