from __future__ import annotations

import logging
from collections import defaultdict
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from dcs import Mission, Point
from dcs.helicopters import UH_1H
from dcs.statics import Heliport
from dcs.terrain import Caucasus
from dcs.unitgroup import HelicopterGroup

from game import persistency
from game.ato.flighttype import FlightType
from game.ato.starttype import StartType
from game.dcs.aircrafttype import AircraftType
from game.dcs.countries import country_with_name
from game.missiongenerator.aircraft.flightgroupspawner import FlightGroupSpawner
from game.missiongenerator.missiondata import MissionData
from game.theater.controlpoint import Airfield, Fob, Player


@pytest.fixture(scope="module", autouse=True)
def _persistency_setup(tmp_path_factory: pytest.TempPathFactory) -> Any:
    from dcs.unittype import FlyingType

    prev_folder = persistency._dcs_saved_game_folder
    prev_prefer = persistency._prefer_liberation_payloads
    prev_port = persistency._server_port
    prev_cache = FlyingType._payload_cache
    prev_uh1_payloads = UH_1H.payloads
    persistency.setup(str(tmp_path_factory.mktemp("helipad_spawner")), False, 0)
    try:
        yield
    finally:
        persistency._dcs_saved_game_folder = prev_folder
        persistency._prefer_liberation_payloads = prev_prefer
        persistency._server_port = prev_port
        FlyingType._payload_cache = prev_cache
        UH_1H.payloads = prev_uh1_payloads


def _make_airfield(terrain: Caucasus, has_helipads: bool = False) -> Airfield:
    airport = next(terrain.airport_list())
    af = Airfield(airport, cast(Any, terrain), Player.BLUE)
    af._coalition = SimpleNamespace(  # type: ignore[assignment]
        game=SimpleNamespace(
            theater=SimpleNamespace(terrain=terrain),
            settings=SimpleNamespace(nevatim_parking_fix=False),
        )
    )
    af.helipads = [MagicMock()] if has_helipads else []
    return af


def _make_fob(terrain: Caucasus, has_helipads: bool, has_ground_spawns: bool) -> Fob:
    fob = Fob("FOB Alpha", Point(0, 0, terrain), cast(Any, terrain), Player.BLUE)
    fob._coalition = SimpleNamespace(  # type: ignore[assignment]
        game=SimpleNamespace(
            theater=SimpleNamespace(terrain=terrain),
            settings=SimpleNamespace(nevatim_parking_fix=False),
        )
    )
    fob.helipads = [MagicMock()] if has_helipads else []
    fob.ground_spawns = (
        [(MagicMock(), Point(0, 0, terrain))] if has_ground_spawns else []
    )
    return fob


def _make_helo_flight(cp: Any, count: int = 1) -> Any:
    ac = next(AircraftType.for_dcs_type(UH_1H))
    return SimpleNamespace(
        unit_type=ac,
        squadron=SimpleNamespace(location=cp, aircraft=ac),
        departure=cp,
        arrival=cp,
        count=count,
        is_helo=True,
        is_lha=False,
        flight_type=FlightType.CAS,
        custom_name=None,
        callsign=None,
        state=SimpleNamespace(spawn_type=StartType.COLD),
        coalition=cp.coalition,
        client_count=0,
        package=SimpleNamespace(target=SimpleNamespace(name="Target")),
    )


def _make_spawner(
    terrain: Caucasus,
    flight: Any,
    helipads: dict[Any, list[Any]] | None = None,
) -> tuple[FlightGroupSpawner, Mission, Any]:
    mission = Mission(terrain)
    country = mission.country(country_with_name("USA").name)
    hp_map: dict[Any, list[Any]] = defaultdict(list)
    if helipads:
        hp_map.update(helipads)
    spawner = FlightGroupSpawner(
        flight=flight,
        country=country,
        mission=mission,
        helipads=hp_map,
        ground_spawns_roadbase=defaultdict(list),
        ground_spawns_large=defaultdict(list),
        ground_spawns=defaultdict(list),
        mission_data=MissionData(),
    )
    return spawner, mission, country


def test_create_idle_aircraft_at_airfield_without_helipads_does_not_warn(
    caplog: pytest.LogCaptureFixture,
) -> None:
    terrain = Caucasus()
    af = _make_airfield(terrain, has_helipads=False)
    flight = _make_helo_flight(af, count=1)
    spawner, _mission, _country = _make_spawner(terrain, flight)

    with caplog.at_level(logging.WARNING):
        group = spawner.create_idle_aircraft()

    assert group is not None
    assert group.uncontrolled is True
    assert not any("Not enough helipads" in rec.message for rec in caplog.records)


def test_create_idle_aircraft_at_fob_falls_back_to_ground_spawn_when_pads_empty(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    terrain = Caucasus()
    fob = _make_fob(terrain, has_helipads=True, has_ground_spawns=True)
    flight = _make_helo_flight(fob, count=1)
    spawner, _mission, _country = _make_spawner(terrain, flight, helipads={fob: []})

    sentinel_group = MagicMock()
    sentinel_group.uncontrolled = False
    monkeypatch.setattr(
        spawner,
        "_generate_at_cp_ground_spawn",
        lambda name, cp: sentinel_group,
    )

    with caplog.at_level(logging.WARNING):
        group = spawner.create_idle_aircraft()

    assert group is sentinel_group
    assert sentinel_group.uncontrolled is True
    assert any(
        "Not enough helipads available at FOB Alpha (need 1, have 0)" in rec.message
        for rec in caplog.records
    )
    assert not any("at pop from empty list" in rec.message for rec in caplog.records)


def test_generate_at_cp_helipad_multi_ship_shortfall_at_airfield_preserves_pads_and_uses_restricted_slots(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    terrain = Caucasus()
    af = _make_airfield(terrain, has_helipads=True)
    flight = _make_helo_flight(af, count=3)
    spawner, mission, country = _make_spawner(terrain, flight)

    pad1 = mission.static_group(
        country,
        "Pad-1",
        Heliport.SINGLE_HELIPAD,
        position=Point(100, 100, terrain),
        heading=90,
    )
    pad2 = mission.static_group(
        country,
        "Pad-2",
        Heliport.SINGLE_HELIPAD,
        position=Point(200, 100, terrain),
        heading=90,
    )
    spawner.helipads[af] = [pad1, pad2]

    restricted_calls: list[Airfield] = []
    orig_restricted = spawner._restricted_parking_slots

    def _spy_restricted(cp: Airfield) -> Any:
        restricted_calls.append(cp)
        return orig_restricted(cp)

    monkeypatch.setattr(spawner, "_restricted_parking_slots", _spy_restricted)

    with caplog.at_level(logging.WARNING):
        result = spawner._generate_at_cp_helipad("Helo-3Ship", af)

    assert result is not None
    assert isinstance(result, HelicopterGroup)
    assert len(country.helicopter_group) == 1
    assert country.helicopter_group[0] is result
    # Pads must remain completely untouched and in original order
    assert spawner.helipads[af] == [pad1, pad2]
    assert restricted_calls == [af]
    assert any(
        f"Not enough helipads available at {af} (need 3, have 2)" in rec.message
        for rec in caplog.records
    )
    assert not any("at pop from empty list" in rec.message for rec in caplog.records)


def test_generate_at_cp_helipad_multi_ship_shortfall_at_fob_returns_none_without_orphan(
    caplog: pytest.LogCaptureFixture,
) -> None:
    terrain = Caucasus()
    fob = _make_fob(terrain, has_helipads=True, has_ground_spawns=False)
    flight = _make_helo_flight(fob, count=3)
    spawner, mission, country = _make_spawner(terrain, flight)

    pad1 = mission.static_group(
        country,
        "Pad-1",
        Heliport.SINGLE_HELIPAD,
        position=Point(100, 100, terrain),
        heading=90,
    )
    pad2 = mission.static_group(
        country,
        "Pad-2",
        Heliport.SINGLE_HELIPAD,
        position=Point(200, 100, terrain),
        heading=90,
    )
    spawner.helipads[fob] = [pad1, pad2]

    with caplog.at_level(logging.WARNING):
        result = spawner._generate_at_cp_helipad("Fob-3Ship", fob)

    assert result is None
    assert country.helicopter_group == []
    assert country.plane_group == []
    assert spawner.helipads[fob] == [pad1, pad2]
    assert any(
        "Not enough helipads available at FOB Alpha (need 3, have 2)" in rec.message
        for rec in caplog.records
    )
