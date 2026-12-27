"""Regression tests for WP-2B Part 3: CH_SkySabre & CH Sweden 1.5.0 unit IDs.

Verifies:
1. UK Sky Sabre launcher uses DCS ID ``CH_SkySabre`` (class ``CH_SkySabre``) across
   pydcs_extensions, GroundUnitType, layouts, radar_db, faction mod filtering, and
   ``MigrationUnpickler`` legacy ``CH_SkySabreLN`` save migration.
2. All 30 previously unprefixed CH Sweden ground vehicles use ``CH_<old_id>`` while
   preserving Python class names for save compatibility, with matching ground-unit
   YAMLs, LvS-103 layouts, radar_db, faction mod filtering (including the former
   ``LvS_103_*`` underscore bug), and Pretense ``rbs70`` templates.
"""

from __future__ import annotations

import io
import json
import pickle
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from dcs.helicopters import helicopter_map
from dcs.ships import ship_map
from dcs.unittype import VehicleType
from dcs.vehicles import vehicle_map

from game import persistency
from game.data.groups import GroupTask
from game.data.radar_db import (
    LAUNCHER_TRACKER_PAIRS,
    TELARS,
    TRACK_RADARS,
    UNITS_WITH_RADAR,
)
from game.dcs.groundunittype import GroundUnitType
from game.factions.faction import Faction
from game.layout import LAYOUTS
from game.persistency import MigrationUnpickler
from game.pretense.pretenseluagenerator import (
    PRETENSE_BLUE_SIDE,
    PRETENSE_RED_SIDE,
    PretenseLuaGenerator,
)
from game.theater.start_generator import ModSettings
from pydcs_extensions import swedishmilitaryassetspack as smap
from pydcs_extensions import ukmilitaryassetspack as ukmap

_UK_MODULE = "pydcs_extensions.ukmilitaryassetspack.ukmilitaryassetspack"
_SE_MODULE = "pydcs_extensions.swedishmilitaryassetspack.swedishmilitaryassetspack"

# (Python class name, old unprefixed DCS ID)
SWEDEN_PREFIXED_VEHICLES: list[tuple[str, str]] = [
    ("AG_90", "AG-90"),
    ("Artillerisystem08_M982", "Artillerisystem08_M982"),
    ("Artillerisystem08_SGR77B", "Artillerisystem08_SGR77B"),
    ("CV9040", "CV9040"),
    ("Grkpbv90", "Grkpbv90"),
    ("LvKv9040", "LvKv9040"),
    ("LvS_103_Elverk103", "LvS-103_Elverk103"),
    ("LvS_103_Lavett103_HX_Rb103A", "LvS-103_Lavett103_HX_Rb103A"),
    ("LvS_103_Lavett103_HX_Rb103B", "LvS-103_Lavett103_HX_Rb103B"),
    ("LvS_103_Lavett103_Rb103A", "LvS-103_Lavett103_Rb103A"),
    ("LvS_103_Lavett103_Rb103B", "LvS-103_Lavett103_Rb103B"),
    ("LvS_103_PM103", "LvS-103_PM103"),
    ("LvS_103_PM103_HX", "LvS-103_PM103_HX"),
    ("LvS_103_StriE103", "LvS-103_StriE103"),
    ("RBS_15KA", "RBS-15KA"),
    ("RBS_57", "RBS-57"),
    ("RBS_58", "RBS-58"),
    ("RBS_70", "RBS-70"),
    ("RBS_90", "RBS-90"),
    ("RBS_98", "RBS-98"),
    ("Strv103", "Strv103"),
    ("Strv2000", "Strv2000"),
    ("SwedishinfantryAK4", "SwedishinfantryAK4"),
    ("SwedishinfantryAK5", "SwedishinfantryAK5"),
    ("SwedishinfantryAK5GT", "SwedishinfantryAK5GT"),
    ("SwedishinfantryKSP58", "SwedishinfantryKSP58"),
    ("SwedishinfantryKSP90", "SwedishinfantryKSP90"),
    ("SwedishinfantryPskott86", "SwedishinfantryPskott86"),
    ("UndE23", "UndE23"),
    ("Volvo740", "Volvo740"),
]


def test_skysabre_class_id_yaml_and_radar_db() -> None:
    assert not hasattr(ukmap, "CH_SkySabreLN")
    assert "CH_SkySabreLN" not in vehicle_map

    cls = ukmap.CH_SkySabre
    assert cls.id == "CH_SkySabre"
    assert cls.name == "[CH] Sky Sabre iLauncher LN (HX)"
    assert vehicle_map["CH_SkySabre"] is cls

    unit = GroundUnitType.named("[CH] Sky Sabre iLauncher LN (HX)")
    assert unit.dcs_unit_type is cls
    assert unit.dcs_id == "CH_SkySabre"
    assert list(GroundUnitType.for_dcs_type(cls)) == [unit]

    assert cls in TELARS
    assert cls in UNITS_WITH_RADAR
    assert LAUNCHER_TRACKER_PAIRS[cls] == (ukmap.CH_SkySabreGiraffe,)


def test_skysabre_migration_unpickler() -> None:
    unpickler = MigrationUnpickler.__new__(MigrationUnpickler)
    assert unpickler.find_class(_UK_MODULE, "CH_SkySabreLN") is ukmap.CH_SkySabre

    # Simulate a pickled save referencing the old CH_SkySabreLN global class
    raw = pickle.dumps(ukmap.CH_SkySabre, protocol=0)
    legacy_raw = raw.replace(b"CH_SkySabre", b"CH_SkySabreLN")
    loaded = MigrationUnpickler(io.BytesIO(legacy_raw)).load()
    assert loaded is ukmap.CH_SkySabre


def test_skysabre_layout_and_faction_filtering(tmp_path: Path) -> None:
    persistency.setup(str(tmp_path), prefer_liberation_payloads=False, port=0)

    layout = LAYOUTS.by_name("Sky Sabre Battery")
    for fname in ("Sky_Sabre_Battery.yaml", "Sky_Sabre_Battery_Mobile.yaml"):
        data = yaml.safe_load(
            (Path("resources/groups") / fname).read_text(encoding="utf-8")
        )
        unit_ids = {GroundUnitType.named(u).dcs_unit_type.id for u in data["units"]}
        assert "CH_SkySabre" in unit_ids
        for group in layout.groups:
            for slot in group.unit_groups:
                if slot.optional or slot.sub_task in (
                    GroupTask.POINT_DEFENSE,
                    GroupTask.AAA,
                ):
                    continue
                assert {
                    u.id for u in slot.unit_types
                } & unit_ids, (
                    f"{fname} has no unit matching Sky Sabre slot {slot.name!r}"
                )

    faction_data = json.loads(
        Path("resources/factions/blufor_current.json").read_text(encoding="utf-8")
    )
    f_off = Faction.from_dict(faction_data)
    f_off.apply_mod_settings(ModSettings(ukmilitaryassetspack=False))
    assert "CH_SkySabre" not in {u.dcs_id for u in f_off.accessible_units}
    assert "Sky Sabre Battery" not in {p.name for p in f_off.preset_groups}

    f_on = Faction.from_dict(faction_data)
    f_on.apply_mod_settings(ModSettings(ukmilitaryassetspack=True))
    assert "CH_SkySabre" in {u.dcs_id for u in f_on.accessible_units}
    assert "Sky Sabre Battery" in {p.name for p in f_on.preset_groups}


@pytest.mark.parametrize("class_name,old_id", SWEDEN_PREFIXED_VEHICLES)
def test_sweden_vehicle_id_and_ground_unit_resolution(
    class_name: str, old_id: str
) -> None:
    new_id = f"CH_{old_id}"
    cls: type[VehicleType] = getattr(smap, class_name)

    assert cls.id == new_id
    assert vehicle_map[new_id] is cls
    assert old_id not in vehicle_map

    variants = list(GroundUnitType.for_dcs_type(cls))
    assert variants, f"No GroundUnitType variants loaded for {new_id}"
    for variant in variants:
        resolved = GroundUnitType.named(variant.variant_id)
        assert resolved.dcs_unit_type is cls
        assert resolved.dcs_id == new_id


def test_sweden_untouched_units_and_legacy_unpickler() -> None:
    assert smap.HKP15B.id == "HKP15B"
    assert helicopter_map["HKP15B"] is smap.HKP15B
    assert smap.HSwMS_Visby.id == "HSwMS_Visby"
    assert ship_map["HSwMS_Visby"] is smap.HSwMS_Visby
    assert smap.Strb90.id == "Strb90"
    assert ship_map["Strb90"] is smap.Strb90

    for already_prefixed in (
        "CH_Strf9040C",
        "CH_BVS10",
        "CH_CV9050",
        "CH_Ikv91",
        "CH_Strv123",
        "CH_Strv122",
        "CH_SisuGTP",
    ):
        cls = getattr(smap, already_prefixed)
        assert cls.id == already_prefixed
        assert vehicle_map[already_prefixed] is cls

    unpickler = MigrationUnpickler.__new__(MigrationUnpickler)
    assert unpickler.find_class(_SE_MODULE, "BV410_RBS70").id == "CH_RBS-70"
    assert unpickler.find_class(_SE_MODULE, "BV410_RBS90").id == "CH_RBS-90"
    assert (
        unpickler.find_class(_SE_MODULE, "Artillerisystem08").id
        == "CH_Artillerisystem08_M982"
    )
    # Existing pickles referencing stable class names continue to resolve directly
    assert unpickler.find_class(_SE_MODULE, "LvS_103_PM103").id == "CH_LvS-103_PM103"
    assert unpickler.find_class(_SE_MODULE, "UndE23").id == "CH_UndE23"


def test_sweden_lvs103_layouts_and_radar_db(tmp_path: Path) -> None:
    persistency.setup(str(tmp_path), prefer_liberation_payloads=False, port=0)

    layout_group_pairs = [
        ("LvS-103A Battery", "LvS-103_Rb103A.yaml"),
        ("LvS-103A Mobile Battery", "LvS-103_Rb103A_Mobile.yaml"),
        ("LvS-103B Battery", "LvS-103_Rb103B.yaml"),
        ("LvS-103B Mobile Battery", "LvS-103_Rb103B_Mobile.yaml"),
    ]
    for layout_name, group_file in layout_group_pairs:
        layout = LAYOUTS.by_name(layout_name)
        data = yaml.safe_load(
            (Path("resources/groups") / group_file).read_text(encoding="utf-8")
        )
        unit_ids = {GroundUnitType.named(u).dcs_unit_type.id for u in data["units"]}
        assert all(uid.startswith("CH_LvS-103_") for uid in unit_ids)
        for group in layout.groups:
            for slot in group.unit_groups:
                if slot.optional or slot.sub_task in (
                    GroupTask.POINT_DEFENSE,
                    GroupTask.AAA,
                ):
                    continue
                slot_ids = {u.id for u in slot.unit_types}
                assert slot_ids, f"{layout_name} slot {slot.name!r} resolved no types"
                assert (
                    slot_ids & unit_ids
                ), f"{group_file} has no unit matching {layout_name} slot {slot.name!r}"

    for tracker in (smap.LvS_103_PM103, smap.LvS_103_PM103_HX, smap.UndE23):
        assert tracker in TRACK_RADARS
        assert tracker in UNITS_WITH_RADAR
        assert tracker.id.startswith("CH_")

    for launcher in (
        smap.LvS_103_Lavett103_Rb103A,
        smap.LvS_103_Lavett103_HX_Rb103A,
        smap.LvS_103_Lavett103_Rb103B,
        smap.LvS_103_Lavett103_HX_Rb103B,
        smap.RBS_70,
        smap.RBS_90,
        smap.RBS_98,
    ):
        assert launcher in LAUNCHER_TRACKER_PAIRS
        assert launcher.id.startswith("CH_")


def test_sweden_faction_remove_vehicle_strips_all_30_units() -> None:
    faction_data = json.loads(
        Path("resources/factions/sweden_2020.json").read_text(encoding="utf-8")
    )
    faction = Faction.from_dict(faction_data)
    # Seed all 30 prefixed vehicles directly into the faction's unit pools so every
    # remove_vehicle() call (including LvS-103 units previously broken by the
    # LvS_103_* underscore typo) is exercised directly.
    for class_name, _old_id in SWEDEN_PREFIXED_VEHICLES:
        cls = getattr(smap, class_name)
        for unit in GroundUnitType.for_dcs_type(cls):
            faction.air_defense_units.add(unit)

    expected_ch_ids = {f"CH_{old_id}" for _, old_id in SWEDEN_PREFIXED_VEHICLES}
    assert expected_ch_ids.issubset({u.dcs_id for u in faction.air_defense_units})

    faction.apply_mod_settings(ModSettings(swedishmilitaryassetspack=False))
    remaining_ids = {u.dcs_id for u in faction.accessible_units}
    leaked = expected_ch_ids & remaining_ids
    assert not leaked, f"Swedish vehicles leaked after mod disable: {sorted(leaked)}"


def test_pretense_rbs70_template_uses_ch_prefixed_ids() -> None:
    gen = PretenseLuaGenerator.__new__(PretenseLuaGenerator)
    gen.game = SimpleNamespace(  # type: ignore[assignment]
        settings=SimpleNamespace(player_skill="Good", enemy_vehicle_skill="Good"),
        blue=SimpleNamespace(),
        red=SimpleNamespace(),
    )
    gen.get_ground_unit = lambda *_args, **_kwargs: "M-1 Abrams"  # type: ignore[method-assign]

    for side, side_str in ((PRETENSE_BLUE_SIDE, "blue"), (PRETENSE_RED_SIDE, "red")):
        lua = gen.generate_pretense_ground_groups(side)
        header = f'TemplateDB.templates["rbs70-{side_str}"] = {{'
        assert header in lua
        block = lua.split(header, 1)[1].split("}\n", 1)[0]
        assert block.count('"CH_RBS-70"') == 6
        assert block.count('"CH_UndE23"') == 3
        assert '"RBS-70"' not in block
        assert '"UndE23"' not in block
