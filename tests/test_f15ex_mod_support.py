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
from pydcs_extensions import (
    eject_F16I,
    eject_f16v_pobit,
    inject_F16I,
    inject_f16v_pobit,
)
from pydcs_extensions.f16i_idf import f16i_idf as f16i_idf_mod
from pydcs_extensions.f16v_pobit import POBIT_WEAPON_CLSIDS, is_f16v_pobit_active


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


def test_f16v_pobit_defaults_off_and_stock_f16_has_no_pobit_weapons() -> None:
    assert ModSettings().f16v_pobit is False
    eject_F16I()
    eject_f16v_pobit()
    assert not is_f16v_pobit_active()

    f16 = AircraftType.named("F-16CM Fighting Falcon (Block 50)")
    assert F_16C_50.pylons == set(range(1, 13))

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
        assert "(PoBit)" not in loadout.name
        for pnum, weapon in loadout.pylons.items():
            assert pnum <= 12
            assert weapon is not None
            assert weapon.clsid not in POBIT_WEAPON_CLSIDS

    for lo in Loadout.iter_for_aircraft(f16):
        assert "(PoBit)" not in lo.name
        assert all(p <= 12 for p in lo.pylons)
        assert all(
            w is None or w.clsid not in POBIT_WEAPON_CLSIDS for w in lo.pylons.values()
        )


def test_f16v_pobit_pylons_weapons_and_default_loadouts() -> None:
    inject_f16v_pobit()
    try:
        assert is_f16v_pobit_active()
        f16 = AircraftType.named("F-16CM Fighting Falcon (Block 50)")
        assert {13, 14, 15}.issubset(F_16C_50.pylons)

        cft = Weapon.with_clsid("{F16V_cft_03}")
        aux = Weapon.with_clsid("{F16V_aux_02}")
        pids = Weapon.with_clsid("{F16V_pids_plus_EWNS}")
        pidsu_fum = Weapon.with_clsid("{POBIT_F16V_PIDSU_FUM}")
        siaw = Weapon.with_clsid("{POBIT_F16V_SIAW}")
        sdb2 = Weapon.with_clsid("{F16V_BRU61_4*GBU53}")
        gbu12_2x = Weapon.with_clsid("{POBIT_F16V_BRU57_2_GBU12}")
        gbu54 = Weapon.with_clsid("{POBIT_F16V_GBU54}")
        ljdam_er = Weapon.with_clsid("{POBIT_F16V_LJDAM_ER}")

        assert cft is not None and Pylon.for_aircraft(f16, 13).can_equip(cft)
        assert aux is not None and Pylon.for_aircraft(f16, 14).can_equip(aux)
        assert pids is not None and Pylon.for_aircraft(f16, 15).can_equip(pids)
        assert pids.has_settings()
        assert aux.weapon_group.type is WeaponType.JAMMER
        assert pids.weapon_group.type is WeaponType.JAMMER
        assert (
            pidsu_fum is not None and pidsu_fum.weapon_group.type is WeaponType.JAMMER
        )
        assert siaw is not None and siaw.weapon_group.type is WeaponType.ARM
        assert sdb2 is not None and sdb2.accepts_laser_code()
        assert gbu12_2x is not None and gbu12_2x.weapon_group.type is WeaponType.LGB
        assert gbu54 is not None and gbu54.weapon_group.type is WeaponType.LGB
        assert ljdam_er is not None and ljdam_er.weapon_group.type is WeaponType.LGB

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
            assert loadout.name == f"Retribution {task.value} (PoBit)"
            degraded_2025 = loadout.degrade_for_date(f16, date(2025, 7, 4), faction)
            assert len(degraded_2025.pylons) == len(loadout.pylons)
            for pnum, weapon in degraded_2025.pylons.items():
                assert weapon is not None
                assert Pylon.for_aircraft(f16, pnum).can_equip(weapon)

        # Date restriction in 2005 degrades 2024 SiAW to an era-appropriate ARM.
        dead_loadout = Loadout.default_for_task_and_aircraft(
            FlightType.DEAD, f16.dcs_unit_type
        )
        if any(
            w and w.clsid == "{POBIT_F16V_SIAW}" for w in dead_loadout.pylons.values()
        ):
            degraded_2005 = dead_loadout.degrade_for_date(
                f16, date(2005, 7, 4), faction
            )
            assert all(
                w is None or w.clsid != "{POBIT_F16V_SIAW}"
                for w in degraded_2005.pylons.values()
            )

        faction.apply_mod_settings(ModSettings(f16v_pobit=False))
        assert not {13, 14, 15}.intersection(F_16C_50.pylons)
        assert not is_f16v_pobit_active()
    finally:
        eject_f16v_pobit()


def test_f16i_idf_and_f16v_pobit_do_not_corrupt_each_other() -> None:
    idf_p13_before = {
        k for k in f16i_idf_mod.Pylon13.__dict__ if not k.startswith("__")
    }
    idf_p14_before = {
        k for k in f16i_idf_mod.Pylon14.__dict__ if not k.startswith("__")
    }
    idf_p15_before = {
        k for k in f16i_idf_mod.Pylon15.__dict__ if not k.startswith("__")
    }
    try:
        # Even if both injectors are called directly, f16i_idf classes stay untouched.
        inject_F16I()
        inject_f16v_pobit()
        assert {
            k for k in f16i_idf_mod.Pylon13.__dict__ if not k.startswith("__")
        } == idf_p13_before
        assert {
            k for k in f16i_idf_mod.Pylon14.__dict__ if not k.startswith("__")
        } == idf_p14_before
        assert {
            k for k in f16i_idf_mod.Pylon15.__dict__ if not k.startswith("__")
        } == idf_p15_before

        # apply_mod_settings keeps f_16_idf and ejects f16v_pobit when both are set.
        faction = Faction.from_dict(
            {
                "country": "Israel",
                "name": "IDF conflict test",
                "aircrafts": ["F-16CM Fighting Falcon (Block 50)"],
            }
        )
        faction.apply_mod_settings(ModSettings(f_16_idf=True, f16v_pobit=True))
        assert not is_f16v_pobit_active()
        p13 = getattr(F_16C_50, "Pylon13")
        assert p13 is f16i_idf_mod.Pylon13
        assert {k for k in p13.__dict__ if not k.startswith("__")} == idf_p13_before
    finally:
        eject_f16v_pobit()
        eject_F16I()


def test_default_loadout_names_prefers_pobit_when_active() -> None:
    try:
        eject_f16v_pobit()
        inactive_names = list(
            Loadout.default_loadout_names_for(FlightType.DEAD, F_16C_50)
        )
        assert not any("(PoBit)" in n for n in inactive_names)
        assert inactive_names[0] == "Retribution DEAD"

        inject_f16v_pobit()
        active_names = list(
            Loadout.default_loadout_names_for(FlightType.DEAD, F_16C_50)
        )
        assert active_names[0] == "Retribution DEAD (PoBit)"
        assert "Retribution DEAD" in active_names
    finally:
        eject_f16v_pobit()
