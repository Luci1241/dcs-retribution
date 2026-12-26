from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from dcs.countries import Iran, USA
from dcs.lua import loads as lua_loads
from dcs.mission import Mission
from dcs.planes import F_15C, F_16C_50
from dcs.task import SetImmortalCommand, SetInvisibleCommand
from dcs.terrain import Caucasus
from dcs.unit import Skill

from game import persistency
from game.ato.airtaaskingorder import AirTaskingOrder
from game.ato.flightstate import Completed, WaitingForStart
from game.ato.loadouts import Loadout
from game.data.weapons import Pylon, Weapon
from game.dcs.aircrafttype import AircraftType
from game.missiongenerator.aircraft.aircraftgenerator import (
    AircraftGenerator,
    F22A_INIT_DUMMY_GROUP_NAME,
    F22A_INIT_DUMMY_UNIT_NAME,
    ato_has_human_f22a,
    emit_f22a_dummy_slot,
)
from pydcs_extensions.f22a.f22a import F22AWeapons, F_22A

STALE_CLSIDS = {
    "{AIM_120C-7_IRST_LEFT}",
    "{AIM_120C-7_IRST_RIGHT}",
    "{AIM_120C-8_IRST_LEFT}",
    "{AIM_120C-8_IRST_RIGHT}",
    "{AIM_120D-3_IRST_LEFT}",
    "{AIM_120D-3_IRST_RIGHT}",
    "{AIM_260A_IRST_LEFT}",
    "{AIM_260A_IRST_RIGHT}",
    "{IRST_SENSOR_Pod}",
    "{AIM-9XX}",
    "{AIM-120D}",
}


def _collect_f22a_pylon_clsids() -> dict[int, set[str]]:
    result: dict[int, set[str]] = {}
    for pnum in range(1, 12):
        pcls = getattr(F_22A, f"Pylon{pnum}", None)
        clsids: set[str] = set()
        if pcls is not None:
            for val in vars(pcls).values():
                if (
                    isinstance(val, tuple)
                    and len(val) == 2
                    and isinstance(val[1], dict)
                ):
                    clsids.add(val[1]["clsid"])
        result[pnum] = clsids
    return result


def test_f22a_pylons_have_no_stale_clsids_and_include_mk2_stores() -> None:
    pylons = _collect_f22a_pylon_clsids()
    all_clsids = set().union(*pylons.values())

    assert not (all_clsids & STALE_CLSIDS)
    weapon_clsids = {
        v["clsid"]
        for v in vars(F22AWeapons).values()
        if isinstance(v, dict) and "clsid" in v
    }
    assert not (weapon_clsids & STALE_CLSIDS)

    assert "CATM-9M" in pylons[1]
    assert "CATM-9M" in pylons[11]
    assert "{MAKO_A2G_C}" in pylons[4]
    assert "{MAKO_A2G_C}" in pylons[5]
    assert "{MAKO_A2G_C}" in pylons[7]
    assert "{MAKO_A2G_C}" in pylons[8]
    assert "{GBU32_JDAM}" in pylons[5]
    assert "{GBU32_JDAM}" in pylons[7]
    assert "{F22_IRST}" in pylons[6]
    assert "{INV-SMOKE-RED}" in pylons[6]
    assert "{INV-SMOKE-ORANGE}" in pylons[6]


@pytest.fixture(autouse=True)
def _init_persistency(tmp_path_factory: pytest.TempPathFactory) -> None:
    persistency.setup(
        str(tmp_path_factory.mktemp("saved_games")),
        prefer_liberation_payloads=False,
        port=0,
    )


def test_f22a_customized_payloads_are_valid_aim260_mako_no_irst() -> None:
    f22 = AircraftType.named("F-22A Raptor")
    payload_path = Path("resources/customized_payloads/F-22A.lua")
    text = payload_path.read_text(encoding="utf-8")
    parsed = lua_loads(
        text.replace("local unitPayloads =", "unitPayloads =").replace(
            "return unitPayloads", ""
        )
    )["unitPayloads"]
    payloads = parsed["payloads"]
    assert len(payloads) == 6

    expected = {
        1: "{AIM9X-BLKII}",
        11: "{AIM9X-BLKII}",
        3: "{AIM-260A}",
        4: "{AIM-260A}",
        8: "{AIM-260A}",
        9: "{AIM-260A}",
        5: "{MAKO_A2A_C}",
        7: "{MAKO_A2A_C}",
    }

    for entry in payloads.values():
        pylons = entry["pylons"]
        assert Loadout.valid_payload(pylons), f"Invalid payload: {entry['name']}"
        mapping = {v["num"]: v["CLSID"] for v in pylons.values()}
        assert mapping == expected, f"Unexpected pylons for {entry['name']}: {mapping}"
        for pnum, clsid in mapping.items():
            weapon = Weapon.with_clsid(clsid)
            assert weapon is not None, f"Missing Weapon for {clsid}"
            assert Pylon.for_aircraft(f22, pnum).can_equip(
                weapon
            ), f"{clsid} cannot equip on F-22A pylon {pnum}"


def test_f22a_yaml_has_strictly_air_to_air_tasks() -> None:
    f22 = AircraftType.named("F-22A Raptor")
    task_names = {t.name for t in f22.task_priorities}
    assert task_names == {"BARCAP", "ESCORT", "SWEEP", "INTERCEPTION", "TARCAP"}


def _make_stub_flight(
    unit_id: str,
    client_count: int,
    alive: bool = True,
    completed: bool = False,
    runway_operational: bool = True,
) -> SimpleNamespace:
    state_cls = Completed if completed else WaitingForStart
    return SimpleNamespace(
        alive=alive,
        state=object.__new__(state_cls),
        client_count=client_count,
        unit_type=SimpleNamespace(dcs_unit_type=SimpleNamespace(id=unit_id)),
        squadron=SimpleNamespace(
            location=SimpleNamespace(runway_is_operational=lambda: runway_operational)
        ),
    )


def _make_ato(flights: list[SimpleNamespace]) -> AirTaskingOrder:
    ato = AirTaskingOrder()
    pkg = SimpleNamespace(flights=flights)
    ato.packages.append(pkg)  # type: ignore[arg-type]
    return ato


def test_ato_has_human_f22a_and_use_client() -> None:
    f22_client = _make_stub_flight("F-22A", client_count=1)
    f22_ai = _make_stub_flight("F-22A", client_count=0)
    f16_client = _make_stub_flight("F-16C_50", client_count=1)

    assert ato_has_human_f22a(_make_ato([f22_client])) is True
    assert ato_has_human_f22a(_make_ato([f22_ai])) is False
    assert ato_has_human_f22a(_make_ato([f16_client])) is False
    assert (
        ato_has_human_f22a(_make_ato([_make_stub_flight("F-22A", 1, completed=True)]))
        is False
    )
    assert (
        ato_has_human_f22a(
            _make_ato([_make_stub_flight("F-22A", 1, runway_operational=False)])
        )
        is False
    )

    gen = object.__new__(AircraftGenerator)
    gen.game = SimpleNamespace(
        blue=SimpleNamespace(ato=_make_ato([f22_client])),
        red=SimpleNamespace(ato=_make_ato([])),
    )  # type: ignore[assignment]
    assert gen.use_client is True


def test_emit_f22a_dummy_slot_properties_and_idempotency() -> None:
    mission = Mission(terrain=Caucasus())
    usa = mission.country(USA.name)
    iran = mission.country(Iran.name)

    # Seed one blue plane group so SW offset is computed relative to it.
    from dcs.mapping import Point

    mission.flight_group_inflight(
        usa,
        name="Blue F-22A Flight",
        aircraft_type=F_16C_50,
        position=Point(10000.0, 20000.0, mission.terrain),
        altitude=6000,
        speed=700,
    )

    dummy_blue = emit_f22a_dummy_slot(mission, usa)
    dummy_blue_again = emit_f22a_dummy_slot(mission, usa)
    assert dummy_blue is dummy_blue_again
    assert dummy_blue.name == F22A_INIT_DUMMY_GROUP_NAME
    assert dummy_blue.hidden is False
    assert dummy_blue.hidden_on_planner is True
    assert dummy_blue.hidden_on_mfd is True
    assert dummy_blue.uncontrolled is False
    assert dummy_blue.start_time == 0
    assert dummy_blue.communication is True
    assert dummy_blue.frequency == 251

    wpt = dummy_blue.points[0]
    assert wpt.alt == 5000
    assert wpt.alt_type == "BARO"
    assert round(wpt.speed, 2) == 200.0
    assert wpt.ETA == 0
    assert wpt.ETA_locked is True
    assert wpt.speed_locked is True
    assert any(
        isinstance(t, SetInvisibleCommand)
        and t.params["action"]["params"]["value"] is True
        for t in wpt.tasks
    )
    assert any(
        isinstance(t, SetImmortalCommand)
        and t.params["action"]["params"]["value"] is True
        for t in wpt.tasks
    )
    assert round(wpt.position.x, 2) == -50000.0
    assert round(wpt.position.y, 2) == -40000.0

    unit = dummy_blue.units[0]
    assert unit.name == F22A_INIT_DUMMY_UNIT_NAME
    assert unit.unit_type is F_15C
    assert unit.skill is Skill.Client
    assert unit.onboard_num == "015"
    assert unit.pylons == {}
    assert unit.fuel == F_15C.fuel_max
    assert unit.flare == 60
    assert unit.chaff == 120
    assert unit.gun == 100

    # Dual-coalition emits a second dummy slot with unique group and unit names.
    dummy_red = emit_f22a_dummy_slot(mission, iran)
    assert dummy_red is not dummy_blue
    assert dummy_red.name == f"{F22A_INIT_DUMMY_GROUP_NAME} (RED)"
    assert dummy_red.units[0].name == f"{F22A_INIT_DUMMY_UNIT_NAME} (RED)"
    assert dummy_red.units[0].skill is Skill.Client
