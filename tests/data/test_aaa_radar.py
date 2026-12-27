from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import yaml

from game.armedforces.forcegroup import ForceGroup
from game.data.groups import GroupTask
from game.data.units import ANTI_AIR_UNIT_CLASSES, UnitClass
from game.dcs.groundunittype import GroundUnitType
from game.factions.faction import Faction
from game.layout.layout import TgoLayout, TgoLayoutGroup, TgoLayoutUnitGroup
from game.theater.exactsite import RADAR_CLASSES
from game.theater.iadsnetwork.iadsrole import IadsRole

FIRE_CAN_VARIANT = "AAA Fire Can SON-9"
SKYSHIELD_STR_VARIANT = "[CH] Skyshield C-RAM STR"
SKYSHIELD_GUN_VARIANT = "[CH] Skyshield C-RAM Gun"
KS19_GUN_VARIANT = "AAA KS-19 100mm"
FLAK18_GUN_VARIANT = "8.8 cm Flak 18"
S60_GUN_VARIANT = "S-60 57mm"
SAM_SEARCH_RADAR_VARIANT = "SAM Patriot STR"

AAA_SITE_LAYOUT = Path("resources/layouts/anti_air/AAA_Site.yaml")
COLD_WAR_FLAK_LAYOUT = Path("resources/layouts/anti_air/Cold_War_Flak_Site.yaml")
KS19_GROUP = Path("resources/groups/KS-19.yaml")
SKYSHIELD_GROUP = Path("resources/groups/Skyshield_CRAM.yaml")


def _faction_with(*units: GroundUnitType) -> Faction:
    return cast(
        Faction,
        SimpleNamespace(
            name="Test Faction",
            accessible_units=list(units),
            has_access_to_dcs_type=lambda _dcs_type: False,
        ),
    )


def _radar_slot() -> TgoLayoutUnitGroup:
    return TgoLayoutUnitGroup(
        name="AAA Site Radar",
        layout_units=[],
        unit_classes=[UnitClass.AAA_RADAR],
        optional=True,
        fill=False,
    )


def _gun_slot() -> TgoLayoutUnitGroup:
    return TgoLayoutUnitGroup(
        name="AAA Site",
        layout_units=[],
        unit_classes=[UnitClass.AAA],
    )


def _generic_aaa_site_layout() -> TgoLayout:
    layout = TgoLayout("AAA Site")
    layout.tasks = [GroupTask.AAA]
    layout.generic = True
    layout.groups = [
        TgoLayoutGroup(
            group_name="AAA",
            group_index=0,
            unit_groups=[_radar_slot(), _gun_slot()],
        )
    ]
    return layout


def test_aaa_radars_are_reclassified_and_remain_anti_air_and_exactsite_radars() -> None:
    for variant in (FIRE_CAN_VARIANT, SKYSHIELD_STR_VARIANT):
        assert GroundUnitType.named(variant).unit_class is UnitClass.AAA_RADAR
    assert UnitClass.AAA_RADAR in ANTI_AIR_UNIT_CLASSES
    assert UnitClass.AAA_RADAR in RADAR_CLASSES
    assert (
        GroundUnitType.named(SAM_SEARCH_RADAR_VARIANT).unit_class
        is UnitClass.SEARCH_RADAR
    )


def test_group_task_aaa_is_never_promoted_to_theater_ewr() -> None:
    assert IadsRole.for_task(GroupTask.AAA) is IadsRole.NO_BEHAVIOR
    assert IadsRole.for_task(GroupTask.AAA) is not IadsRole.EWR


def test_generic_aaa_site_never_gets_patriot_str_or_unmatched_fire_can() -> None:
    fire_can = GroundUnitType.named(FIRE_CAN_VARIANT)
    patriot_str = GroundUnitType.named(SAM_SEARCH_RADAR_VARIANT)
    flak18 = GroundUnitType.named(FLAK18_GUN_VARIANT)
    s60 = GroundUnitType.named(S60_GUN_VARIANT)
    faction = _faction_with(fire_can, patriot_str, flak18, s60)

    force_group = ForceGroup.for_layout(_generic_aaa_site_layout(), faction)

    assert flak18 in force_group.units
    assert s60 in force_group.units
    assert fire_can not in force_group.units
    assert patriot_str not in force_group.units


def test_real_bundled_aaa_presets_retain_their_matched_radars() -> None:
    ks19_data: dict[str, Any] = yaml.safe_load(KS19_GROUP.read_text(encoding="utf-8"))
    assert FIRE_CAN_VARIANT in ks19_data["units"]
    assert KS19_GUN_VARIANT in ks19_data["units"]

    skyshield_data: dict[str, Any] = yaml.safe_load(
        SKYSHIELD_GROUP.read_text(encoding="utf-8")
    )
    assert SKYSHIELD_STR_VARIANT in skyshield_data["units"]
    assert SKYSHIELD_GUN_VARIANT in skyshield_data["units"]

    for radar_name, gun_name in (
        (FIRE_CAN_VARIANT, KS19_GUN_VARIANT),
        (SKYSHIELD_STR_VARIANT, SKYSHIELD_GUN_VARIANT),
    ):
        radar = GroundUnitType.named(radar_name)
        gun = GroundUnitType.named(gun_name)
        fg = ForceGroup(
            name=f"{gun_name}/{radar_name}",
            units=[radar, gun],
            statics=[],
            tasks=[GroupTask.AAA],
            layouts=[],
        )
        assert fg.dcs_unit_types_for_group(_radar_slot()) == [radar.dcs_unit_type]
        assert gun.dcs_unit_type in fg.dcs_unit_types_for_group(_gun_slot())


def test_aaa_site_and_cold_war_flak_layouts_gate_radar_slots() -> None:
    for layout_path, slot_name in (
        (AAA_SITE_LAYOUT, "AAA Site Radar"),
        (COLD_WAR_FLAK_LAYOUT, "Cold War Flak Site Radar"),
    ):
        data: dict[str, Any] = yaml.safe_load(layout_path.read_text(encoding="utf-8"))
        radar_slots = [
            unit_group
            for group in data["groups"]
            for unit_group in next(iter(group.values()))
            if unit_group["name"].strip() == slot_name
        ]
        assert radar_slots, f"{layout_path} missing {slot_name}"
        for slot in radar_slots:
            assert slot["unit_classes"] == [UnitClass.AAA_RADAR.value]
            assert slot["optional"] is True
            assert slot["fill"] is False
