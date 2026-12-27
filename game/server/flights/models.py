from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from pydantic import BaseModel

from game.ato.flightplans.planningerror import PlanningError
from game.ato.flightstate import InFlight
from game.ato.flightstate.killed import Killed
from game.server.leaflet import LeafletPoint
from game.server.waypoints.models import FlightWaypointJs
from game.server.waypoints.routes import waypoints_for_flight

if TYPE_CHECKING:
    from game import Game
    from game.ato import Flight


class FlightJs(BaseModel):
    id: UUID
    blue: bool
    position: LeafletPoint | None
    sidc: str
    waypoints: list[FlightWaypointJs] | None
    callsign: str | None = None
    task: str | None = None
    aircraft: str | None = None
    tot: str | None = None
    duration_minutes: int | None = None

    class Config:
        title = "Flight"

    @staticmethod
    def for_flight(flight: Flight, with_waypoints: bool) -> FlightJs:
        # Don't provide a location for aircraft that aren't in the air. Later we can
        # expand the model to include the state data for the UI so that it can make its
        # own decisions about whether to draw the aircraft, but for now we'll filter
        # here.
        #
        # We also draw dead aircraft so the player has some feedback about what's being
        # lost.
        position = None
        if isinstance(flight.state, InFlight) or isinstance(flight.state, Killed):
            position = flight.position().latlng()
        waypoints = None
        if with_waypoints:
            waypoints = waypoints_for_flight(flight)
        if flight.blue.is_blue:
            blue = True
        else:
            blue = False

        aircraft = f"{flight.count}× {flight.unit_type.display_name}"
        raw_callsign = getattr(flight, "callsign", None)
        callsign = flight.custom_name or (
            str(raw_callsign) if raw_callsign else aircraft
        )
        task = flight.flight_type.value

        tot: str | None = None
        try:
            tot_wpt = flight.flight_plan.tot_waypoint
            if (
                flight.flight_plan.is_custom
                and tot_wpt == flight.flight_plan.layout.departure
            ):
                tot = None
            else:
                tot_dt = (
                    flight.flight_plan.tot_for_waypoint(tot_wpt)
                    or flight.flight_plan.tot
                )
                tot = f"{tot_dt:%H:%M:%S}" if tot_dt is not None else None
        except (
            NotImplementedError,
            PlanningError,
            ValueError,
            TypeError,
            AttributeError,
            IndexError,
        ):
            tot = None

        duration_minutes: int | None = None
        try:
            takeoff = flight.flight_plan.takeoff_time()
            landing = flight.flight_plan.landing_time
            delta_sec = (landing - takeoff).total_seconds()
            duration_minutes = round(delta_sec / 60) if delta_sec >= 0 else None
        except (
            NotImplementedError,
            PlanningError,
            ValueError,
            TypeError,
            AttributeError,
            IndexError,
        ):
            duration_minutes = None

        return FlightJs(
            id=flight.id,
            blue=blue,
            position=position,
            sidc=str(flight.sidc()),
            waypoints=waypoints,
            callsign=callsign,
            task=task,
            aircraft=aircraft,
            tot=tot,
            duration_minutes=duration_minutes,
        )

    @staticmethod
    def all_in_game(game: Game, with_waypoints: bool) -> list[FlightJs]:
        flights = []
        for coalition in game.coalitions:
            for package in coalition.ato.packages:
                for flight in package.flights:
                    flights.append(FlightJs.for_flight(flight, with_waypoints))
        return flights
