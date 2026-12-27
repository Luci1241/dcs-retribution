from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import pytest
from dcs.mapping import LatLng, Point
from fastapi import HTTPException

from game.ato.flighttype import FlightType
from game.ato.flightwaypoint import FlightWaypoint
from game.ato.flightwaypointtype import FlightWaypointType
from game.coords import leg_distance_nm_and_bearing
from game.server.dependencies import QtCallbacks
from game.server.flights.models import FlightJs
from game.server.iadsnetwork.models import IadsConnectionJs
from game.server.qt.routes import edit_flight, edit_package
from game.server.waypoints.routes import waypoints_for_flight
from game.theater.iadsnetwork.iadsrole import IadsRole
from game.theater.player import Player
from game.utils import meters


def _patch_latlng(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "dcs.mapping.Point.latlng",
        lambda self: LatLng(self.x / 1000.0, self.y / 1000.0),
    )


def _make_stub_flight(
    waypoints: list[FlightWaypoint],
    *,
    custom_name: str | None = None,
    callsign: str | None = None,
    is_custom: bool = False,
    tot_raises: bool = False,
    timing_raises: bool = False,
    departure_pos: Point | None = None,
) -> Any:
    dep_pos = departure_pos or Point(0, 0, None)  # type: ignore[arg-type]
    dep_wpt = (
        waypoints[0]
        if waypoints
        else FlightWaypoint("TAKEOFF", FlightWaypointType.TAKEOFF, dep_pos, meters(0))
    )
    now = datetime(2025, 1, 1, 12, 0, 0)

    def tot_for_waypoint(_wp: FlightWaypoint) -> datetime | None:
        if tot_raises:
            raise NotImplementedError("no tot")
        return now + timedelta(minutes=30)

    def depart_time_for_waypoint(_wp: FlightWaypoint) -> datetime | None:
        return None

    def takeoff_time() -> datetime:
        if timing_raises:
            raise ValueError("no takeoff")
        return now

    class _Plan:
        def __init__(self) -> None:
            self.waypoints = waypoints
            self.is_custom = is_custom
            self.layout = SimpleNamespace(departure=dep_wpt)
            self.tot = now + timedelta(minutes=30)

        @property
        def tot_waypoint(self) -> FlightWaypoint:
            if tot_raises:
                raise NotImplementedError("no tot waypoint")
            return dep_wpt

        @property
        def landing_time(self) -> datetime:
            if timing_raises:
                raise ValueError("no landing")
            return now + timedelta(minutes=85)

        def tot_for_waypoint(self, wp: FlightWaypoint) -> datetime | None:
            return tot_for_waypoint(wp)

        def depart_time_for_waypoint(self, wp: FlightWaypoint) -> datetime | None:
            return depart_time_for_waypoint(wp)

        def takeoff_time(self) -> datetime:
            return takeoff_time()

    plan = _Plan()
    flight = SimpleNamespace(
        id=uuid4(),
        blue=Player.BLUE,
        custom_name=custom_name,
        callsign=callsign,
        count=2,
        unit_type=SimpleNamespace(display_name="F-16CM bl.50"),
        flight_type=FlightType.SEAD,
        departure=SimpleNamespace(position=dep_pos),
        flight_plan=plan,
        state=None,
        sidc=lambda: "SFAPMFF---",
    )
    flight.state = SimpleNamespace()
    return flight


def test_waypoints_for_flight_populates_matching_leg_metrics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_latlng(monkeypatch)
    p0 = Point(0, 0, None)  # type: ignore[arg-type]
    p1 = Point(18520, 0, None)  # type: ignore[arg-type]
    p2 = Point(18520, 37040, None)  # type: ignore[arg-type]
    bullseye = Point(99999, 99999, None)  # type: ignore[arg-type]

    wpts = [
        FlightWaypoint("TAKEOFF", FlightWaypointType.TAKEOFF, p0, meters(0)),
        FlightWaypoint("NAV1", FlightWaypointType.NAV, p1, meters(5000)),
        FlightWaypoint("BULLSEYE", FlightWaypointType.BULLSEYE, bullseye, meters(0)),
        FlightWaypoint("TARGET", FlightWaypointType.TARGET_POINT, p2, meters(3000)),
    ]
    flight = _make_stub_flight(wpts, departure_pos=p0)

    result = waypoints_for_flight(flight)
    assert len(result) == 5

    # Synthetic takeoff (idx 0) and duplicate TAKEOFF (idx 1, dist < 0.01 nm)
    assert result[0].leg_distance_nm is None
    assert result[0].leg_bearing_deg is None
    assert result[1].leg_distance_nm is None
    assert result[1].leg_bearing_deg is None

    # NAV1 matches game.coords.leg_distance_nm_and_bearing exactly
    d1, b1 = leg_distance_nm_and_bearing(p0, p1)
    assert result[2].leg_distance_nm == d1
    assert result[2].leg_bearing_deg == b1

    # BULLSEYE is excluded from path and has no leg metrics
    assert result[3].include_in_path is False
    assert result[3].leg_distance_nm is None
    assert result[3].leg_bearing_deg is None

    # TARGET computes leg from NAV1 (skipping BULLSEYE)
    d2, b2 = leg_distance_nm_and_bearing(p1, p2)
    assert result[4].leg_distance_nm == d2
    assert result[4].leg_bearing_deg == b2


def test_flight_js_populates_metadata_and_degrades_gracefully(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_latlng(monkeypatch)
    flight = _make_stub_flight([], callsign="VIPER 1")
    dto = FlightJs.for_flight(flight, with_waypoints=False)
    assert dto.callsign == "VIPER 1"
    assert dto.task == FlightType.SEAD.value
    assert dto.aircraft == "2× F-16CM bl.50"
    assert dto.tot == "12:30:00"
    assert dto.duration_minutes == 85

    # Custom flight plan whose tot_waypoint is departure degrades tot to None
    custom_flight = _make_stub_flight([], custom_name="Strike-1", is_custom=True)
    custom_dto = FlightJs.for_flight(custom_flight, with_waypoints=False)
    assert custom_dto.callsign == "Strike-1"
    assert custom_dto.tot is None

    # Fallback when callsign is None and plan raises
    broken_flight = _make_stub_flight(
        [], callsign=None, tot_raises=True, timing_raises=True
    )
    broken_dto = FlightJs.for_flight(broken_flight, with_waypoints=False)
    assert broken_dto.callsign == "2× F-16CM bl.50"
    assert broken_dto.tot is None
    assert broken_dto.duration_minutes is None


def test_iads_connection_js_populates_names_and_roles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_latlng(monkeypatch)
    sam_id = uuid4()
    ewr_id = uuid4()
    sam_tgo = SimpleNamespace(
        id=sam_id,
        name="SA-10 ALPHA",
        category="aa",
        position=Point(0, 0, None),  # type: ignore[arg-type]
        is_friendly=lambda player: player == Player.RED,
    )
    pd_group = SimpleNamespace(
        ground_object=sam_tgo,
        alive_units=2,
        iads_role=IadsRole.POINT_DEFENSE,
    )
    ewr_tgo = SimpleNamespace(
        id=ewr_id,
        name="1L13 EWR",
        category="ewr",
        position=Point(10000, 0, None),  # type: ignore[arg-type]
        is_friendly=lambda player: player == Player.RED,
    )
    ewr_group = SimpleNamespace(
        ground_object=ewr_tgo,
        alive_units=0,
        iads_role=IadsRole.EWR,
    )
    node_group = SimpleNamespace(
        ground_object=sam_tgo,
        alive_units=4,
        iads_role=IadsRole.SAM_AS_EWR,
    )
    node = SimpleNamespace(
        group=node_group,
        connections={uuid4(): pd_group, uuid4(): ewr_group},
    )

    conns = IadsConnectionJs.connections_for_node(cast(Any, node))
    assert len(conns) == 2

    pd_conn = next(c for c in conns if c.connected_role == IadsRole.POINT_DEFENSE.value)
    assert pd_conn.node_name == "SA-10 ALPHA"
    assert pd_conn.connected_name == "SA-10 ALPHA"
    assert pd_conn.node_role == IadsRole.SAM_AS_EWR.value
    assert pd_conn.active is True

    ewr_conn = next(c for c in conns if c.connected_role == IadsRole.EWR.value)
    assert ewr_conn.node_name == "SA-10 ALPHA"
    assert ewr_conn.connected_name == "1L13 EWR"
    assert ewr_conn.active is False


def test_qt_edit_routes_invoke_callbacks_and_404_on_missing() -> None:
    fid = uuid4()
    flight_obj = SimpleNamespace(id=fid)
    called: list[tuple[str, Any]] = []
    callbacks = QtCallbacks(
        create_new_package=lambda _t: None,
        show_tgo_info=lambda _t: None,
        show_control_point_info=lambda _cp: None,
        select_flight=lambda _f: None,
        edit_flight=lambda f: called.append(("edit_flight", f)),
        edit_package=lambda f: called.append(("edit_package", f)),
    )
    flights_map = {fid: flight_obj}
    game = SimpleNamespace(db=SimpleNamespace(flights=flights_map))

    edit_flight(fid, cast(Any, game), callbacks)
    edit_package(fid, cast(Any, game), callbacks)
    assert called == [("edit_flight", flight_obj), ("edit_package", flight_obj)]

    with pytest.raises(HTTPException) as exc:
        edit_flight(uuid4(), cast(Any, game), callbacks)
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        edit_package(uuid4(), cast(Any, game), callbacks)
    assert exc.value.status_code == 404
