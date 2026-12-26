"""High Digit SAMs 2.1.0 dropped units that DCS had meanwhile gained natively.

Leaving a dead mod class declared is not harmless: a campaign saved earlier still names
it, nothing resolves the type, and the site comes back as the wrong vehicle instead of
the SAM battery it was. Both resolution paths must therefore land on the native unit —
``GroundUnitType.named`` for the display name stored in group data, and the save
unpickler for the pickled class itself — and they must agree with each other.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from dcs.unittype import VehicleType
from dcs.vehicles import AirDefence

from game.dcs.groundunittype import GroundUnitType
from game.persistency import MigrationUnpickler

_HDS = "pydcs_extensions.highdigitsams.highdigitsams"

# old display name, old class name, native DCS unit
RETIRED = [
    ("AAA SON-9 Fire Can", "AAA_SON_9_Fire_Can", AirDefence.SON_9),
    ("AAA 100mm KS-19", "AAA_100mm_KS_19", AirDefence.KS_19),
    (
        "SAM SA-10B S-300PS 54K6 CP",
        "SAM_SA_10B_S_300PS_54K6_CP",
        AirDefence.S_300PS_54K6_cp,
    ),
    (
        "SAM SA-10B S-300PS 30N6 TR",
        "SAM_SA_10B_S_300PS_30N6_TR",
        AirDefence.S_300PS_5H63C_30H6_tr,
    ),
    (
        "SAM SA-10B S-300PS 40B6M TR",
        "SAM_SA_10B_S_300PS_40B6M_TR",
        AirDefence.S_300PS_40B6M_tr,
    ),
    (
        "SAM SA-10B S-300PS 40B6MD SR",
        "SAM_SA_10B_S_300PS_40B6MD_SR",
        AirDefence.S_300PS_40B6MD_sr,
    ),
    (
        "SAM SA-10B S-300PS 64H6E SR",
        "SAM_SA_10B_S_300PS_64H6E_SR",
        AirDefence.S_300PS_64H6E_sr,
    ),
    (
        "SAM SA-10B S-300PS 5P85SE LN",
        "SAM_SA_10B_S_300PS_5P85SE_LN",
        AirDefence.S_300PS_5P85C_ln,
    ),
    (
        "SAM SA-10B S-300PS 5P85SU LN",
        "SAM_SA_10B_S_300PS_5P85SU_LN",
        AirDefence.S_300PS_5P85D_ln,
    ),
    (
        "SAM SA-10 (5V55RUD) S-300PS LN 5P85CE",
        "SAM_SA_10__5V55RUD__S_300PS_LN_5P85CE",
        AirDefence.S_300PS_5P85C_ln,
    ),
    (
        "SAM SA-10 (5V55RUD) S-300PS LN 5P85DE",
        "SAM_SA_10__5V55RUD__S_300PS_LN_5P85DE",
        AirDefence.S_300PS_5P85D_ln,
    ),
]


@pytest.mark.parametrize("display_name,_class_name,native", RETIRED)
def test_old_display_name_resolves_to_the_native_unit(
    display_name: str, _class_name: str, native: type[VehicleType]
) -> None:
    assert GroundUnitType.named(display_name).dcs_unit_type.id == native.id


@pytest.mark.parametrize("_display_name,class_name,native", RETIRED)
def test_old_pickled_class_resolves_to_the_native_unit(
    _display_name: str, class_name: str, native: type[VehicleType]
) -> None:
    unpickler = MigrationUnpickler.__new__(MigrationUnpickler)
    assert unpickler._handle_high_digit_sams(_HDS, class_name) is native


def test_the_retired_classes_are_gone() -> None:
    """A class left behind is what makes a stale save resolve to the wrong vehicle."""
    from pydcs_extensions.highdigitsams import highdigitsams

    still_there = [name for _, name, _ in RETIRED if hasattr(highdigitsams, name)]
    assert not still_there


def test_mod_settings_setstate_defaults_hds_ultimate_false() -> None:
    from game.theater.start_generator import ModSettings

    ms = object.__new__(ModSettings)
    ms.__setstate__({})
    assert ms.high_digit_sams is False
    assert ms.high_digit_sams_ultimate is False


def test_hds_ultimate_radar_db_and_apply_mod_settings(tmp_path: Path) -> None:
    from game import persistency
    from game.data.radar_db import (
        LAUNCHER_TRACKER_PAIRS,
        TELARS,
        TRACK_RADARS,
        UNITS_WITH_RADAR,
    )
    from game.factions.faction import Faction
    from game.theater.start_generator import ModSettings
    from pydcs_extensions import highdigitsams as hds

    persistency.setup(str(tmp_path), prefer_liberation_payloads=False, port=0)

    assert hds.SAM_SA_22_Pantsir_SM in TELARS
    assert hds.SAM_SA_21_S_400_TR_92N6E in TRACK_RADARS
    assert hds.SAM_SA_23_S_300V4_9S32M_1E_TR in TRACK_RADARS
    assert hds.SAM_SAMPT_MRI_ARABEL_STR in TRACK_RADARS
    assert hds.SAM_SAMPT_MRI_Ground_Fire_300_STR in TRACK_RADARS
    assert hds.SAM_SA_21_S_400_LN_51P6A_40N6E in LAUNCHER_TRACKER_PAIRS
    assert hds.SAM_SAMPT_MLT_Launcher_Block_2 in LAUNCHER_TRACKER_PAIRS
    for ewr in (
        hds.EWR_1L119_Nebo_SVU,
        hds.EWR_55G6U_Nebo_U,
        hds.EWR_Generic_radar_tower,
        hds.EWR_P_37_Bar_Lock,
    ):
        assert ewr in UNITS_WITH_RADAR

    # Verify apply_mod_settings removes Ultimate-only presets/units when disabled
    from pathlib import Path
    import json

    faction_data = json.loads(
        Path("resources/factions/russia_2020.json").read_text(encoding="utf-8")
    )
    f_off = Faction.from_dict(faction_data)
    f_off.apply_mod_settings(
        ModSettings(high_digit_sams=False, high_digit_sams_ultimate=False)
    )
    preset_names_off = {p.name for p in f_off.preset_groups}
    ad_ids_off = {u.dcs_unit_type.id for u in f_off.air_defense_units}
    assert "SA-21/S-400" not in preset_names_off
    assert "SA-21/S-400 (40N6E)" not in preset_names_off
    assert "SA-23B/S-300V4" not in preset_names_off
    assert "SA-10A/S-300PT" not in preset_names_off
    assert "Pantsir-SM SHORAD" not in preset_names_off
    assert "Pantsir_SM" not in ad_ids_off
    assert "EWR 1L119 Nebo-SVU" not in ad_ids_off

    f_on = Faction.from_dict(faction_data)
    f_on.apply_mod_settings(
        ModSettings(high_digit_sams=False, high_digit_sams_ultimate=True)
    )
    preset_names_on = {p.name for p in f_on.preset_groups}
    ad_ids_on = {u.dcs_unit_type.id for u in f_on.air_defense_units}
    assert "SA-21/S-400" in preset_names_on
    assert "SA-23B/S-300V4" in preset_names_on
    assert "Pantsir-SM SHORAD" in preset_names_on
    assert "Pantsir_SM" in ad_ids_on
    assert "EWR 1L119 Nebo-SVU" in ad_ids_on


def test_hds_ultimate_s300_layout_slots_resolve(tmp_path: Path) -> None:
    from game import persistency
    from game.data.groups import GroupTask
    from game.dcs.groundunittype import GroundUnitType
    from game.layout import LAYOUTS
    import yaml
    from pathlib import Path

    persistency.setup(str(tmp_path), prefer_liberation_payloads=False, port=0)

    layout = LAYOUTS.by_name("S-300 Site")
    for fname in (
        "SA-21_S-400.yaml",
        "SA-21_S-400_40N6E.yaml",
        "SA-23B_S-300V4.yaml",
        "SA-10A_S-300PT.yaml",
    ):
        data = yaml.safe_load(
            (Path("resources/groups") / fname).read_text(encoding="utf-8")
        )
        unit_ids = {GroundUnitType.named(u).dcs_unit_type.id for u in data["units"]}
        for group in layout.groups:
            for slot in group.unit_groups:
                if slot.sub_task in (GroupTask.POINT_DEFENSE, GroupTask.AAA):
                    continue
                assert {
                    u.id for u in slot.unit_types
                } & unit_ids, (
                    f"{fname} has no unit matching S-300 Site slot {slot.name!r}"
                )
