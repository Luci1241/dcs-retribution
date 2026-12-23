"""Helpers for distance-sorted cascading predefined waypoints and sequence insertion."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING

from dcs.mapping import Point

from game.ato.flightwaypoint import FlightWaypoint
from game.ato.flightwaypointtype import FlightWaypointType
from game.ato.waypoint_naming import (
    compact_unit_waypoint_name,
    compact_waypoint_name,
)
from game.missiongenerator.frontlineconflictdescription import (
    FrontLineConflictDescription,
)
from game.theater.controlpoint import ControlPointType
from game.theater.player import Player
from game.utils import Distance, meters

if TYPE_CHECKING:
    from game import Game


@dataclass(frozen=True)
class PredefinedWaypointEntry:
    waypoint: FlightWaypoint
    menu_label: str
    search_text: str
    distance_nm: float
    group_key: str = ""


@dataclass(frozen=True)
class ObjectiveWaypointGroup:
    obj_name: str
    is_friendly: bool
    distance_nm: float
    entries: tuple[PredefinedWaypointEntry, ...]


@dataclass(frozen=True)
class PredefinedWaypointTree:
    control_points: tuple[PredefinedWaypointEntry, ...]
    frontlines: tuple[PredefinedWaypointEntry, ...]
    enemy_objectives: tuple[ObjectiveWaypointGroup, ...]
    friendly_objectives: tuple[ObjectiveWaypointGroup, ...]

    def all_entries_by_distance(self) -> list[PredefinedWaypointEntry]:
        entries: list[PredefinedWaypointEntry] = [
            *self.control_points,
            *self.frontlines,
        ]
        for group in self.enemy_objectives:
            entries.extend(group.entries)
        for group in self.friendly_objectives:
            entries.extend(group.entries)
        entries.sort(key=lambda e: (e.distance_nm, e.menu_label.casefold()))
        return entries


def _distance_nm(a: Point, b: Point) -> float:
    return meters(a.distance_to_point(b)).nautical_miles


def build_predefined_waypoint_tree(
    game: Game, reference_point: Point
) -> PredefinedWaypointTree:
    """Build distance-sorted predefined waypoints grouped by Control Points & Objectives."""
    control_points: list[PredefinedWaypointEntry] = []
    for cp in game.theater.controlpoints:
        if not (cp.captured.is_red or cp.captured.is_blue):
            continue
        dist_nm = _distance_nm(reference_point, cp.position)
        compact = compact_waypoint_name(cp.name)
        side_tag = "BLU" if cp.captured.is_blue else "RED"
        if cp.cptype == ControlPointType.AIRCRAFT_CARRIER_GROUP:
            kind = "CV"
        elif cp.cptype == ControlPointType.LHA_GROUP:
            kind = "LHA"
        else:
            kind = "AB"
        wpt = FlightWaypoint(
            compact,
            FlightWaypointType.CUSTOM,
            cp.position,
            Distance.from_meters(0),
        )
        wpt.alt_type = "RADIO"
        wpt.pretty_name = compact
        side_label = "Friendly" if cp.captured.is_blue else "Enemy"
        wpt.description = f"{side_label} {kind}: {cp.name} ({dist_nm:.0f} nm)"
        label = f"{cp.name} [{side_tag} {kind}] ({dist_nm:.0f} nm)"
        search = (
            f"{cp.name} {compact} {side_tag} {kind} airbase control point".casefold()
        )
        control_points.append(
            PredefinedWaypointEntry(
                waypoint=wpt,
                menu_label=label,
                search_text=search,
                distance_nm=dist_nm,
            )
        )
    control_points.sort(key=lambda e: (e.distance_nm, e.menu_label.casefold()))

    frontlines: list[PredefinedWaypointEntry] = []
    for front_line in game.theater.conflicts():
        pos = FrontLineConflictDescription.frontline_position(
            front_line, game.theater, game.settings
        )[0]
        dist_nm = _distance_nm(reference_point, pos)
        compact = compact_waypoint_name(f"CAS{front_line.name}")
        wpt = FlightWaypoint(
            compact,
            FlightWaypointType.CUSTOM,
            pos,
            Distance.from_meters(800),
        )
        wpt.alt_type = "RADIO"
        wpt.pretty_name = compact
        wpt.description = f"Frontline: {front_line.name} [CAS] ({dist_nm:.0f} nm)"
        label = f"Frontline {front_line.name} [CAS] ({dist_nm:.0f} nm)"
        frontlines.append(
            PredefinedWaypointEntry(
                waypoint=wpt,
                menu_label=label,
                search_text=f"frontline cas {front_line.name} {compact}".casefold(),
                distance_nm=dist_nm,
            )
        )
    frontlines.sort(key=lambda e: (e.distance_nm, e.menu_label.casefold()))

    enemy_objectives: list[ObjectiveWaypointGroup] = []
    friendly_objectives: list[ObjectiveWaypointGroup] = []
    for tgo in game.theater.ground_objects:
        if not tgo.strike_targets:
            continue
        is_friendly = tgo.is_friendly(to_player=Player.BLUE)
        entries: list[PredefinedWaypointEntry] = []
        for idx, target in enumerate(tgo.strike_targets):
            dist_nm = _distance_nm(reference_point, target.position)
            compact = compact_unit_waypoint_name(target)
            wpt = FlightWaypoint(
                compact,
                (
                    FlightWaypointType.CUSTOM
                    if is_friendly
                    else FlightWaypointType.TARGET_POINT
                ),
                target.position,
                Distance.from_meters(0),
            )
            wpt.alt_type = "RADIO"
            wpt.pretty_name = compact
            wpt.targets.append(target)
            wpt.obj_name = tgo.obj_name
            side_label = "Friendly" if is_friendly else "Enemy"
            wpt.description = f"{side_label} [{tgo.obj_name}]: {target.name} #{idx} ({dist_nm:.0f} nm)"
            label = f"{compact} — {target.name} #{idx} ({dist_nm:.0f} nm)"
            search = f"{tgo.obj_name} {compact} {target.name} #{idx}".casefold()
            entries.append(
                PredefinedWaypointEntry(
                    waypoint=wpt,
                    menu_label=label,
                    search_text=search,
                    distance_nm=dist_nm,
                    group_key=tgo.obj_name,
                )
            )
        entries.sort(key=lambda e: (e.distance_nm, e.menu_label.casefold()))
        group_dist = min(e.distance_nm for e in entries)
        group = ObjectiveWaypointGroup(
            obj_name=tgo.obj_name,
            is_friendly=is_friendly,
            distance_nm=group_dist,
            entries=tuple(entries),
        )
        if is_friendly:
            friendly_objectives.append(group)
        else:
            enemy_objectives.append(group)

    enemy_objectives.sort(key=lambda g: (g.distance_nm, g.obj_name.casefold()))
    friendly_objectives.sort(key=lambda g: (g.distance_nm, g.obj_name.casefold()))

    return PredefinedWaypointTree(
        control_points=tuple(control_points),
        frontlines=tuple(frontlines),
        enemy_objectives=tuple(enemy_objectives),
        friendly_objectives=tuple(friendly_objectives),
    )


def waypoints_for_selection(
    tree: PredefinedWaypointTree,
    entry: PredefinedWaypointEntry,
    include_all_from_same_location: bool,
) -> list[FlightWaypoint]:
    """Return deep-copied waypoints so repeated additions never alias each other."""
    if include_all_from_same_location and entry.group_key:
        for group in (*tree.enemy_objectives, *tree.friendly_objectives):
            if group.obj_name == entry.group_key and any(
                e.waypoint is entry.waypoint for e in group.entries
            ):
                # Place the explicitly chosen waypoint first, followed by siblings.
                ordered = [entry.waypoint] + [
                    e.waypoint
                    for e in group.entries
                    if e.waypoint is not entry.waypoint
                ]
                return [deepcopy(w) for w in ordered]
    return [deepcopy(entry.waypoint)]


def insert_waypoints_after_row(
    custom_waypoints: list[FlightWaypoint],
    new_waypoints: list[FlightWaypoint],
    insert_after_row: int,
) -> int:
    """Insert ``new_waypoints`` into ``custom_waypoints`` after table row ``insert_after_row``.

    Row 0 is always ``CustomLayout.departure`` (Takeoff), so inserting after row 0
    places the new waypoints at ``custom_waypoints[0]``. Returns the table row index
    of the first newly inserted waypoint.
    """
    idx = max(0, min(insert_after_row, len(custom_waypoints)))
    custom_waypoints[idx:idx] = new_waypoints
    return idx + 1
