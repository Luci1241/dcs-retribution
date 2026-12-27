from __future__ import annotations

from typing import Type

from game.ato.flighttype import FlightType
from game.utils import Heading, feet, meters, nautical_miles
from .ibuilder import IBuilder
from .patrolling import PatrollingLayout
from .refuelingflightplan import RefuelingFlightPlan
from .waypointbuilder import WaypointBuilder


class TheaterRefuelingFlightPlan(RefuelingFlightPlan):
    @staticmethod
    def builder_type() -> Type[Builder]:
        return Builder


class Builder(IBuilder[TheaterRefuelingFlightPlan, PatrollingLayout]):
    def layout(self) -> PatrollingLayout:
        racetrack_half_distance = nautical_miles(20).meters

        location = self.package.target

        closest_boundary = self.threat_zones.closest_boundary(location.position)
        heading_to_threat_boundary = Heading.from_degrees(
            location.position.heading_between_point(closest_boundary)
        )
        distance_to_threat = meters(
            location.position.distance_to_point(closest_boundary)
        )
        orbit_heading = heading_to_threat_boundary

        # Station 70nm outside the threat zone.
        threat_buffer = nautical_miles(
            self.coalition.game.settings.tanker_threat_buffer_min_distance
        )
        # Deconflict multiple simultaneous theater tankers for the same target
        # laterally (further away from threats) and vertically (+1000 ft steps).
        # During HTN planning, sibling tanker packages are not added to
        # coalition.ato until execute(), so combine existing ATO count with the
        # deterministic variant rank among the coalition's theater tanker types.
        from game.commander.theaterstate import TheaterState

        ato_tanker_count = 0
        for pkg in self.coalition.ato.packages:
            if pkg.target != location:
                continue
            for existing_flight in pkg.flights:
                if existing_flight is self.flight:
                    continue
                if existing_flight.flight_type is FlightType.REFUELING:
                    ato_tanker_count += 1

        theater_types = TheaterState._theater_tanker_types(self.coalition)
        variant_rank = next(
            (
                idx
                for idx, ac in enumerate(theater_types)
                if ac.variant_id == self.flight.unit_type.variant_id
            ),
            0,
        )
        tanker_slot_index = max(ato_tanker_count, variant_rank)

        lateral_offset = nautical_miles(5 * tanker_slot_index)
        if self.threat_zones.threatened(location.position):
            orbit_distance = distance_to_threat + threat_buffer + lateral_offset
        else:
            orbit_distance = distance_to_threat - threat_buffer - lateral_offset

        racetrack_center = location.position.point_from_heading(
            orbit_heading.degrees, orbit_distance.meters
        )

        racetrack_start = racetrack_center.point_from_heading(
            orbit_heading.right.degrees, racetrack_half_distance
        )

        racetrack_end = racetrack_center.point_from_heading(
            orbit_heading.left.degrees, racetrack_half_distance
        )

        builder = WaypointBuilder(self.flight)

        altitude = builder.get_patrol_altitude + feet(1000 * tanker_slot_index)

        racetrack = builder.race_track(racetrack_start, racetrack_end, altitude)

        return PatrollingLayout(
            departure=builder.takeoff(self.flight.departure),
            nav_to=builder.nav_path(
                self.flight.departure.position, racetrack_start, altitude
            ),
            nav_from=builder.nav_path(
                racetrack_end, self.flight.arrival.position, altitude
            ),
            patrol_start=racetrack[0],
            patrol_end=racetrack[1],
            arrival=builder.land(self.flight.arrival),
            divert=builder.divert(self.flight.divert),
            bullseye=builder.bullseye(),
            custom_waypoints=list(),
        )

    def build(self, dump_debug_info: bool = False) -> TheaterRefuelingFlightPlan:
        return TheaterRefuelingFlightPlan(self.flight, self.layout())
