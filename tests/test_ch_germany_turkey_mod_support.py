from __future__ import annotations

import json
import pickle
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from dcs.payloads import PayloadDirectories
from dcs.unittype import FlyingType
from PySide6 import QtWidgets

from game import persistency
from game.factions.faction import Faction
import pydcs_extensions  # noqa: F401
from game.ato.flighttype import FlightType
from game.ato.loadouts import Loadout
from game.data import radar_db
from game.data.weapons import Weapon, WeaponType
from game.dcs.aircrafttype import AircraftType
from game.dcs.groundunittype import GroundUnitType
from game.dcs.shipunittype import ShipUnitType
from game.migrator import Migrator
from game.theater.start_generator import ModSettings
from pydcs_extensions import germanymilitaryassetspack as gmap
from pydcs_extensions import usamilitaryassetspack as usamap
from qt_ui.windows.newgame.WizardPages.QGeneratorSettings import GeneratorOptions

REPO_ROOT = Path(__file__).resolve().parents[1]
FACTIONS_DIR = REPO_ROOT / "resources" / "factions"


@pytest.fixture(autouse=True)
def _setup_persistency() -> None:
    if persistency._dcs_saved_game_folder is None:
        persistency.setup(tempfile.mkdtemp(prefix="retribution_wp4_"), False, 16880)


GERMANY_UNIQUE_VEHICLES = [
    ("CH_Boxer", "[CH] Boxer AFV"),
    ("CH_BoxerCRV", "[CH] Boxer IFV"),
    ("CH_BoxerSkyranger", "[CH] Boxer SPAAGM"),
    ("CH_EagleIV", "[CH] Eagle IV MRAP"),
    ("CH_FlaRakRad", "[CH] FlaRakRad SHORAD"),
    ("CH_HX60", "[CH] HX60 Truck"),
    ("CH_HX77", "[CH] HX77 Truck"),
    ("CH_HX81", "[CH] HX81 Tank Transporter"),
    ("CH_HX81_Tractor", "[CH] HX81 Tractor"),
    ("CH_Leopard2A7V", "[CH] Leopard 2A7V MBT"),
    ("CH_Marder1A5", "[CH] Marder 1A5 IFV"),
    ("CH_PumaA1", "[CH] Puma A1 IFV"),
    ("CH_PZH2000_M1711", "[CH] PzH 2000 SPG M1711"),
    ("CH_PZH2000_M982", "[CH] PzH 2000 SPG M982 Excalibur"),
    ("CH_SkynexHX", "[CH] Skynex HX SPAAG"),
    ("CH_Skyshield_FCU", "[CH] Skyshield C-RAM STR"),
    ("CH_Skyshield_Gun", "[CH] Skyshield C-RAM Gun"),
    ("CH_Wiesel1A4", "[CH] Wiesel 1A4 AWC"),
    ("CH_Wiesel2Ozelot", "[CH] Wiesel 2 Ozelot VSHORAD"),
    ("CH_Zetros6x6", "[CH] Zetros 6x6 Truck"),
]

SHARED_KAT1_VEHICLES = [
    ("CH_MIM104_ANMPQ53_KAT1", "[CH] MIM-104 AN/MPQ-53 STR (KAT1)"),
    ("CH_MIM104_ECS_KAT1", "[CH] MIM-104 ECS (HX)"),
    ("CH_MIM104_EPP_KAT1", "[CH] MIM-104 EPP (HX)"),
    ("CH_MIM104_M901_PAC2_KAT1", "[CH] MIM-104 M901 PAC-2 GEM LN (KAT1)"),
]


def _load_faction(filename: str) -> Faction:
    with (FACTIONS_DIR / filename).open(encoding="utf-8") as fh:
        return Faction.from_dict(json.load(fh))


def test_ch_germany_and_turkey_units_registered() -> None:
    for unit_id, variant in GERMANY_UNIQUE_VEHICLES + SHARED_KAT1_VEHICLES:
        resolved = GroundUnitType.named(variant)
        assert resolved.dcs_unit_type.id == unit_id

    f124 = ShipUnitType.named("[CH] F124 Sachsen Frigate")
    assert f124.dcs_unit_type.id == "CH_F124"

    tb2 = AircraftType.named("[CH] TB-2 UCAV")
    assert tb2.dcs_unit_type.id == "TB-2 UCAV"


def test_tb2_weapons_and_default_loadouts(tmp_path: Path) -> None:
    mam_c = Weapon.with_clsid("{MAMC}")
    mam_l = Weapon.with_clsid("{MAML}")
    assert mam_c is not None and mam_c.weapon_group.type is WeaponType.LGB
    assert mam_l is not None and mam_l.weapon_group.type is WeaponType.LGB

    tb2 = AircraftType.named("[CH] TB-2 UCAV")
    prev_fallback = PayloadDirectories.fallback
    prev_preferred = PayloadDirectories.preferred
    prev_cache = cast(Any, FlyingType)._payload_cache
    prev_payloads = tb2.dcs_unit_type.payloads
    try:
        PayloadDirectories.set_fallback(REPO_ROOT / "resources" / "customized_payloads")
        PayloadDirectories.set_preferred(tmp_path)
        cast(Any, FlyingType)._payload_cache = None
        tb2.dcs_unit_type.payloads = None
        payloads = tb2.dcs_unit_type.load_payloads()
        cas_payload = next(p for p in payloads.values() if p["name"] == "CAS")
        assert cas_payload["tasks"] == {1: 31}
        for task in (FlightType.CAS, FlightType.BAI, FlightType.STRIKE):
            loadout = Loadout.default_for_task_and_aircraft(task, tb2.dcs_unit_type)
            assert loadout.name in {"CAS", "STRIKE"}
            assert set(loadout.pylons.keys()) == {1, 2, 3, 4}
            assert loadout.pylons[1] is not None and loadout.pylons[1].clsid == "{MAMC}"
            assert loadout.pylons[2] is not None and loadout.pylons[2].clsid == "{MAML}"
            assert loadout.pylons[3] is not None and loadout.pylons[3].clsid == "{MAML}"
            assert loadout.pylons[4] is not None and loadout.pylons[4].clsid == "{MAMC}"
    finally:
        PayloadDirectories.fallback = prev_fallback
        PayloadDirectories.preferred = prev_preferred
        cast(Any, FlyingType)._payload_cache = prev_cache
        tb2.dcs_unit_type.payloads = prev_payloads


def test_mod_settings_setstate_and_migrator_defaults() -> None:
    settings = ModSettings()
    settings.__setstate__({})
    assert settings.germanymilitaryassetspack is False
    assert settings.turkeymilitaryassetspack is False

    # Round-trip pickle check simulating an older saved ModSettings missing both fields.
    legacy = ModSettings()
    del legacy.__dict__["germanymilitaryassetspack"]
    del legacy.__dict__["turkeymilitaryassetspack"]
    restored = pickle.loads(pickle.dumps(legacy))
    assert restored.germanymilitaryassetspack is False
    assert restored.turkeymilitaryassetspack is False

    legacy_faction_settings = SimpleNamespace()
    fake_coalition = SimpleNamespace(
        faction=SimpleNamespace(
            mod_settings=legacy_faction_settings,
            country=None,
            aircraft=set(),
            awacs=set(),
            tankers=set(),
            frontline_units=set(),
            artillery_units=set(),
            infantry_units=set(),
            logistics_units=set(),
            air_defense_units=set(),
            naval_units=set(),
            missiles=set(),
            building_set=set(),
            preset_groups=[],
        )
    )
    fake_game = SimpleNamespace(coalitions=[fake_coalition])
    migrator = Migrator.__new__(Migrator)
    migrator.game = fake_game  # type: ignore[assignment]
    migrator._update_factions()
    assert legacy_faction_settings.germanymilitaryassetspack is False
    assert legacy_faction_settings.turkeymilitaryassetspack is False


def test_germany_2020_apply_mod_settings_and_shared_kat1() -> None:
    # Mods off: all CH Germany units, F124, Skyshield, and KAT1 stripped; vanilla stays.
    off_faction = _load_faction("germany_2020.json")
    off_faction.apply_mod_settings(
        ModSettings(germanymilitaryassetspack=False, usamilitaryassetspack=False)
    )
    off_ids = {u.dcs_unit_type.id for u in off_faction.accessible_units}
    for unit_id, _ in GERMANY_UNIQUE_VEHICLES + SHARED_KAT1_VEHICLES:
        assert unit_id not in off_ids
    assert "CH_F124" not in off_ids
    preset_names_off = {pg.name for pg in off_faction.preset_groups}
    assert "MIM-104 Patriot (KAT1)" not in preset_names_off
    assert "Skyshield C-RAM" not in preset_names_off
    assert "Patriot" in preset_names_off
    assert "IRIS-T SLM" in preset_names_off

    # Germany on, USA off: Germany units + KAT1 units + presets remain.
    ger_only = _load_faction("germany_2020.json")
    ger_only.apply_mod_settings(
        ModSettings(germanymilitaryassetspack=True, usamilitaryassetspack=False)
    )
    ger_ids = {u.dcs_unit_type.id for u in ger_only.accessible_units}
    for unit_id, _ in GERMANY_UNIQUE_VEHICLES + SHARED_KAT1_VEHICLES:
        assert unit_id in ger_ids
    assert "CH_F124" in ger_ids
    preset_names_ger = {pg.name for pg in ger_only.preset_groups}
    assert "MIM-104 Patriot (KAT1)" in preset_names_ger
    assert "Skyshield C-RAM" in preset_names_ger

    # USA on, Germany off: shared KAT1 units stay, Germany-only units & presets stripped.
    usa_only = _load_faction("usa_2020.json")
    usa_only.apply_mod_settings(
        ModSettings(germanymilitaryassetspack=False, usamilitaryassetspack=True)
    )
    usa_ids = {u.dcs_unit_type.id for u in usa_only.accessible_units}
    for unit_id, _ in SHARED_KAT1_VEHICLES:
        assert unit_id in usa_ids
    assert "CH_BoxerSkyranger" not in usa_ids
    assert "CH_F124" not in usa_ids

    # Skyshield gun must never appear standalone in air_defense_units.
    raw_ger = _load_faction("germany_2020.json")
    ad_ids = {u.dcs_unit_type.id for u in raw_ger.air_defense_units}
    assert "CH_Skyshield_Gun" not in ad_ids


def test_germany_1990_and_turkey_2005_mod_filtering() -> None:
    ger90_off = _load_faction("germany_1990.json")
    ger90_off.apply_mod_settings(ModSettings(germanymilitaryassetspack=False))
    assert "CH_FlaRakRad" not in {
        u.dcs_unit_type.id for u in ger90_off.air_defense_units
    }

    ger90_on = _load_faction("germany_1990.json")
    ger90_on.apply_mod_settings(ModSettings(germanymilitaryassetspack=True))
    assert "CH_FlaRakRad" in {u.dcs_unit_type.id for u in ger90_on.air_defense_units}

    tur_off = _load_faction("turkey_2005.json")
    tur_off.apply_mod_settings(ModSettings(turkeymilitaryassetspack=False))
    assert "TB-2 UCAV" not in {u.dcs_unit_type.id for u in tur_off.aircraft}
    assert tur_off.jtac_unit is not None
    assert tur_off.jtac_unit.dcs_unit_type.id == "MQ-9 Reaper"

    tur_on = _load_faction("turkey_2005.json")
    tur_on.apply_mod_settings(ModSettings(turkeymilitaryassetspack=True))
    assert "TB-2 UCAV" in {u.dcs_unit_type.id for u in tur_on.aircraft}


def test_radar_db_ch_germany_entries() -> None:
    assert gmap.CH_BoxerSkyranger in radar_db.TELARS
    assert gmap.CH_FlaRakRad in radar_db.TELARS
    assert gmap.CH_SkynexHX in radar_db.TELARS
    assert gmap.CH_Skyshield_FCU in radar_db.TRACK_RADARS
    assert usamap.CH_MIM104_ANMPQ53_KAT1 in radar_db.TRACK_RADARS
    assert radar_db.LAUNCHER_TRACKER_PAIRS[gmap.CH_Skyshield_Gun] == (
        gmap.CH_Skyshield_FCU,
    )
    assert radar_db.LAUNCHER_TRACKER_PAIRS[usamap.CH_MIM104_M901_PAC2_KAT1] == (
        usamap.CH_MIM104_ANMPQ53_KAT1,
    )
    for radar_unit in (
        gmap.CH_BoxerSkyranger,
        gmap.CH_FlaRakRad,
        gmap.CH_SkynexHX,
        gmap.CH_Skyshield_FCU,
        usamap.CH_MIM104_ANMPQ53_KAT1,
        gmap.CH_F124,
    ):
        assert radar_unit in radar_db.UNITS_WITH_RADAR


def test_generator_options_exposes_ch_germany_and_turkey_checkboxes(
    capsys: Any,
) -> None:
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    assert app is not None
    fake_campaign = SimpleNamespace(
        settings={},
        recommended_player_money=1000,
        recommended_enemy_money=1000,
    )
    wizard = QtWidgets.QWizard()
    page = GeneratorOptions(fake_campaign, wizard)  # type: ignore[arg-type]
    assert page.germanymilitaryassetspack.isChecked() is False
    assert page.turkeymilitaryassetspack.isChecked() is False
    wizard.addPage(page)
    assert wizard.field("germanymilitaryassetspack") is False
    assert wizard.field("turkeymilitaryassetspack") is False
    assert "AttributeError" not in capsys.readouterr().err


def test_skynet_bundle_contains_ch_germany_entries() -> None:
    bundle = (
        REPO_ROOT / "resources" / "plugins" / "skynetiads" / "skynet-iads-compiled.lua"
    ).read_text(encoding="utf-8")
    for unit_id in (
        "CH_BoxerSkyranger",
        "CH_Wiesel2Ozelot",
        "CH_FlaRakRad",
        "CH_SkynexHX",
        "CH_Skyshield_FCU",
        "CH_Skyshield_Gun",
        "CH_MIM104_ANMPQ53_KAT1",
        "CH_MIM104_M901_PAC2_KAT1",
        "CH_MIM104_ECS_KAT1",
        "CH_MIM104_EPP_KAT1",
    ):
        assert unit_id in bundle
    boxer_block = bundle.split("samTypesDB['Boxer SPAAGM']", 1)[1].split("}", 3)[0]
    assert "['searchRadar']" in boxer_block
    ozelot_block = bundle.split("samTypesDB['Wiesel Ozelot']", 1)[1].split("}", 3)[0]
    assert "['searchRadar']" in ozelot_block
