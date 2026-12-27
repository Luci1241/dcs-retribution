from __future__ import annotations

import asyncio
import json
from collections.abc import MutableMapping
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

from dcs.mapping import Point
from dcs.terrain import Caucasus
from fastapi import FastAPI

from game.ato.flightplans.uizonedisplay import UiZone, UiZoneDisplay
from game.server import GameContext
from game.server.flights.models import FlightJs
from game.server.flights.routes import router
from game.utils import meters


class _FakeZonePlan(UiZoneDisplay):
    def __init__(self, point: Point) -> None:
        self._point = point

    def ui_zone(self) -> UiZone:
        return UiZone([self._point], meters(5000))


class _FakeFlightsDb:
    def __init__(self, flights: dict[UUID, Any]) -> None:
        self._flights = flights

    def get(self, flight_id: UUID) -> Any:
        return self._flights[flight_id]


def _make_app(flights: dict[UUID, Any]) -> FastAPI:
    terrain = Caucasus()
    fake_game = SimpleNamespace(
        db=SimpleNamespace(flights=_FakeFlightsDb(flights)),
        theater=SimpleNamespace(terrain=terrain),
    )
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[GameContext.require] = lambda: fake_game
    return app


def _asgi_get(app: FastAPI, path: str) -> tuple[int, Any]:
    async def _run() -> tuple[int, Any]:
        status = 0
        body = bytearray()

        async def receive() -> dict[str, Any]:
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message: MutableMapping[str, Any]) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = int(message["status"])
            elif message["type"] == "http.response.body":
                body.extend(message.get("body", b""))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": b"",
            "headers": [],
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
        }
        await app(scope, receive, send)
        return status, json.loads(body.decode("utf-8"))

    return asyncio.run(_run())


def test_get_flight_returns_404_when_missing() -> None:
    app = _make_app({})
    missing = uuid4()
    status, payload = _asgi_get(app, f"/flights/{missing}")
    assert status == 404
    assert str(missing) in payload["detail"]


def test_commit_boundary_returns_404_when_missing() -> None:
    app = _make_app({})
    missing = uuid4()
    status, payload = _asgi_get(app, f"/flights/{missing}/commit-boundary")
    assert status == 404
    assert str(missing) in payload["detail"]


def test_get_flight_and_commit_boundary_return_200_when_present(
    monkeypatch: Any,
) -> None:
    terrain = Caucasus()
    fid_zone = uuid4()
    fid_plain = uuid4()
    flight_with_zone = SimpleNamespace(
        id=fid_zone,
        flight_plan=_FakeZonePlan(Point(0, 0, terrain)),
    )
    flight_plain = SimpleNamespace(
        id=fid_plain,
        flight_plan=SimpleNamespace(),
    )

    fake_dto = FlightJs(
        id=fid_zone,
        blue=True,
        position=None,
        waypoints=[],
        sidc="SFAPMF--------*",
        callsign="Enfield 1-1",
        task="BARCAP",
        tot="00:10:00",
    )
    monkeypatch.setattr(
        FlightJs,
        "for_flight",
        classmethod(lambda cls, flight, with_waypoints=False: fake_dto),
    )

    app = _make_app({fid_zone: flight_with_zone, fid_plain: flight_plain})

    status_flight, body_flight = _asgi_get(app, f"/flights/{fid_zone}")
    assert status_flight == 200
    assert body_flight["id"] == str(fid_zone)

    status_zone, poly = _asgi_get(app, f"/flights/{fid_zone}/commit-boundary")
    assert status_zone == 200
    assert isinstance(poly, list) and len(poly) == 1 and len(poly[0]) > 3

    status_plain, empty_poly = _asgi_get(app, f"/flights/{fid_plain}/commit-boundary")
    assert status_plain == 200
    assert empty_poly == []
