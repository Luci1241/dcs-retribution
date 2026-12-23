from datetime import date
from pathlib import Path

import pytest
from dcs.payloads import PayloadDirectories
from dcs.planes import F_16C_50

from game import persistency
from game.ato.flighttype import FlightType
from game.ato.loadouts import Loadout
from game.data.weapons import Pylon, Weapon, WeaponType
from game.dcs.aircrafttype import AircraftType
from game.factions.faction import Faction
from game.theater.start_generator import ModSettings
from pydcs_extensions import eject_f16v_pobit, inject_f16v_pobit


@pytest.fixture(autouse=True)
def _init_persistency(tmp_path: Path) -> None:
    persistency.setup(str(tmp_path), prefer_liberation_payloads=False, port=0)
    PayloadDirectories.set_fallback(Path("resources/customized_payloads"))
    PayloadDirectories.set_preferred(tmp_path)


def _faction_with_f15ex_variants() -> Faction:
    return Faction.from_dict(
        {
            "country": "USA",
            "name": "F-15EX test",
            "aircrafts": ["F-15EX", "F-15EX (CFTs)"],
        }
    )


def test_f15ex_mod_setting_keeps_both_variants_enabled() -> None:
    faction = _faction_with_f15ex_variants()

    faction.apply_mod_settings(ModSettings(f15ex=True))

    assert {aircraft.dcs_unit_type.id for aircraft in faction.aircraft} == {
        "F15EX",
        "F15EX_CFT",
    }


def test_f15ex_mod_setting_removes_both_variants_when_disabled() -> None:
    faction = _faction_with_f15ex_variants()

    faction.apply_mod_settings(ModSettings(f15ex=False))

    assert not faction.aircraft


@pytest.mark.parametrize(
    ("variant_name", "expected_mrm_pylons", "expected_mrm_clsid"),
    [
        (
            "F-15EX",
            {1, 3, 5, 6, 10, 11, 13, 15},
            "{F15EX_AIM-260A_FUS_LF}",
        ),
        (
            "F-15EX (CFTs)",
            {1, 3, 5, 6, 10, 11, 13, 15},
            "{AMBER_2xAIM260A}",
        ),
    ],
)
def test_f15ex_default_missile_truck_loadouts(
    variant_name: str, expected_mrm_pylons: set[int], expected_mrm_clsid: str
) -> None:
    aircraft = AircraftType.named(variant_name)
    assert aircraft.dcs_unit_type.pylons == set(range(1, 16))

    for task in (
        FlightType.BARCAP,
        FlightType.TARCAP,
        FlightType.ESCORT,
        FlightType.SWEEP,
        FlightType.INTERCEPTION,
    ):
        loadout = Loadout.default_for_task_and_aircraft(task, aircraft.dcs_unit_type)
        assert loadout.name == f"Retribution {task.value}"
        # 3 full fuel bags on stations 2, 8, 14
        for tank_station in (2, 8, 14):
            tank = loadout.pylons.get(tank_station)
            assert tank is not None
            assert tank.clsid == "{F15E_EXTTANK}"
        # Only 2 SRMs (stations 4 and 12)
        assert loadout.pylons[4] is not None
        assert loadout.pylons[4].clsid == "{F15EX_AIM-9X_STA2B}"
        assert loadout.pylons[12] is not None
        assert loadout.pylons[12].clsid == "{F15EX_AIM-9X_STA11B}"
        # AIM-260As everywhere else
        for pnum in expected_mrm_pylons:
            w = loadout.pylons.get(pnum)
            assert w is not None
            assert "260A" in w.clsid
            assert Pylon.for_aircraft(aircraft, pnum).can_equip(w)
        assert loadout.pylons[5] is not None
        assert loadout.pylons[5].clsid == expected_mrm_clsid


def test_f16v_pobit_pylons_weapons_and_default_loadouts() -> None:
    inject_f16v_pobit()
    f16 = AircraftType.named("F-16CM Fighting Falcon (Block 50)")
    assert {13, 14, 15}.issubset(F_16C_50.pylons)

    cft = Weapon.with_clsid("{F16V_cft_03}")
    aux = Weapon.with_clsid("{F16V_aux_02}")
    pids = Weapon.with_clsid("{F16V_pids_plus_EWNS}")
    siaw = Weapon.with_clsid("{POBIT_F16V_SIAW}")
    sdb2 = Weapon.with_clsid("{F16V_BRU61_4*GBU53}")

    assert cft is not None and Pylon.for_aircraft(f16, 13).can_equip(cft)
    assert aux is not None and Pylon.for_aircraft(f16, 14).can_equip(aux)
    assert pids is not None and Pylon.for_aircraft(f16, 15).can_equip(pids)
    assert pids.has_settings()
    assert aux.weapon_group.type is WeaponType.JAMMER
    assert pids.weapon_group.type is WeaponType.JAMMER
    assert siaw is not None and siaw.weapon_group.type is WeaponType.ARM
    assert sdb2 is not None and sdb2.accepts_laser_code()

    faction = Faction.from_dict(
        {
            "country": "USA",
            "name": "F-16V test",
            "aircrafts": ["F-16CM Fighting Falcon (Block 50)"],
        }
    )
    faction.apply_mod_settings(ModSettings(f16v_pobit=True))
    assert {13, 14, 15}.issubset(F_16C_50.pylons)

    for task in (
        FlightType.BARCAP,
        FlightType.TARCAP,
        FlightType.SEAD,
        FlightType.DEAD,
        FlightType.STRIKE,
        FlightType.OCA_AIRCRAFT,
        FlightType.ANTISHIP,
    ):
        loadout = Loadout.default_for_task_and_aircraft(task, f16.dcs_unit_type)
        degraded = loadout.degrade_for_date(f16, date(2005, 7, 4), faction)
        assert len(degraded.pylons) == len(loadout.pylons)
        for pnum, weapon in degraded.pylons.items():
            assert weapon is not None
            assert Pylon.for_aircraft(f16, pnum).can_equip(weapon)

    try:
        faction.apply_mod_settings(ModSettings(f16v_pobit=False))
        assert not {13, 14, 15}.intersection(F_16C_50.pylons)
    finally:
        inject_f16v_pobit()
