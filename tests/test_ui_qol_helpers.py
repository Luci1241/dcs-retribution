from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import patch

from dcs.payloads import PayloadDirectories
from game.data.weapons import Weapon, WeaponType
from qt_ui.windows.mission.flight.payload.loadout_helpers import (
    WEAPON_CATEGORIES,
    allowed_ui_loadouts_for_aircraft,
    build_weapon_menu_tree,
    categorize_weapon,
    extract_weapon_family,
    format_pylon_label,
    group_weapons_by_category,
    user_and_retribution_payload_names,
    weapon_menu_path,
)


def _fake_weapon(
    name: str, clsid: str, wtype: WeaponType = WeaponType.UNKNOWN
) -> Weapon:
    return cast(
        Weapon,
        SimpleNamespace(
            name=name,
            clsid=clsid,
            weapon_group=SimpleNamespace(type=wtype),
        ),
    )


def test_categorize_weapon_covers_modded_and_standard_stores() -> None:
    cases = [
        (_fake_weapon("AIM-260A", "{AIM260A}"), "A-A Missiles"),
        (_fake_weapon("AIM-2000 - IRIS-T", "{IRIS_T}"), "A-A Missiles"),
        (_fake_weapon("R-77", "{R77}"), "A-A Missiles"),
        (_fake_weapon("AGM-88J HARM", "{AGM88J}", WeaponType.ARM), "A-G Missiles"),
        (_fake_weapon("AGM-158B", "{AGM158B}"), "A-G Missiles"),
        (
            _fake_weapon("BRU-61/A with 4 x GBU-53/B SDB II", "{SDB2}"),
            "GBU / Guided Bombs",
        ),
        (
            _fake_weapon("TER-9/A with 3 x GBU-54 - LJDAM", "{GBU54}", WeaponType.LGB),
            "GBU / Guided Bombs",
        ),
        (_fake_weapon("CBU-97 - 10 x SFW Cluster Bomb", "{CBU97}"), "CBU / Cluster"),
        (_fake_weapon("Mk-82 - 500lb GP Bomb", "{MK82}"), "Unguided Bombs"),
        (_fake_weapon("LAU-68 - 7 x APKWS", "{APKWS}"), "Rockets"),
        (_fake_weapon("Fuel tank 370 gal", "{FT370}"), "Fuel Tanks"),
        (_fake_weapon("3060 lb FUEL (CFT)", "{CFT}"), "Fuel Tanks"),
        (
            _fake_weapon("PIDS+ - JMER ALQ165 MWS AAR57", "{PIDS}", WeaponType.JAMMER),
            "Pods & EW",
        ),
        (_fake_weapon("AN/AWW-13 Data Link Pod", "{AWW13}"), "Pods & EW"),
        (
            _fake_weapon(
                "AN/AAQ-33 - Advanced Targeting Pod", "{SNIPER}", WeaponType.TGP
            ),
            "Pods & EW",
        ),
        (_fake_weapon("ADM-160B MALD", "{MALD}", WeaponType.DECOY), "Decoys & Special"),
        (_fake_weapon(" Mystery Widget", "{MYSTERY}"), "Other"),
    ]
    for weapon, expected in cases:
        assert categorize_weapon(weapon) == expected, f"{weapon.name} -> {expected}"


def test_group_weapons_by_category_orders_and_sorts() -> None:
    weapons = [
        _fake_weapon("Fuel tank 300 gal", "{FT300}"),
        _fake_weapon("AIM-9X", "{AIM9X}"),
        _fake_weapon("AIM-120D-3", "{AIM120D3}"),
    ]
    grouped = group_weapons_by_category(weapons)
    assert [cat for cat, _ in grouped] == ["A-A Missiles", "Fuel Tanks"]
    assert [w.name for w in grouped[0][1]] == ["AIM-120D-3", "AIM-9X"]
    assert all(cat in WEAPON_CATEGORIES for cat, _ in grouped)


def test_format_pylon_label_special_and_generic() -> None:
    assert format_pylon_label("F-16C_50", 13, []) == "13 (CFT)"
    assert format_pylon_label("F-16C_50", 14, []) == "14 (AUX)"
    assert format_pylon_label("F-16C_50", 15, []) == "15 (PIDS+)"
    assert (
        format_pylon_label("F-15EX", 2, [_fake_weapon("Fuel tank 610 gal", "{FT}")])
        == "2 (Fuel)"
    )
    assert (
        format_pylon_label(
            "F-15EX", 10, [_fake_weapon("AN/AAQ-33 Pod", "{AAQ33}", WeaponType.TGP)]
        )
        == "10 (Pod)"
    )
    assert (
        format_pylon_label(
            "F-15EX",
            3,
            [
                _fake_weapon("AIM-260A", "{AIM260}"),
                _fake_weapon("Fuel tank 610 gal", "{FT}"),
            ],
        )
        == "3"
    )


def test_allowed_ui_loadouts_filters_to_user_and_retribution(tmp_path: Path) -> None:
    user_dir = tmp_path / "user"
    fallback_dir = tmp_path / "fallback"
    user_dir.mkdir()
    fallback_dir.mkdir()

    (user_dir / "TESTJET.lua").write_text(
        """local unitPayloads = {
  ["unitType"] = "TESTJET",
  ["payloads"] = {
    [1] = { ["name"] = "My Custom Fit", ["pylons"] = {}, ["tasks"] = {} },
  },
}
return unitPayloads
""",
        encoding="utf-8",
    )
    (fallback_dir / "TESTJET.lua").write_text(
        """local unitPayloads = {
  ["unitType"] = "TESTJET",
  ["payloads"] = {
    [1] = { ["name"] = "Retribution Strike", ["pylons"] = {}, ["tasks"] = {} },
  },
}
return unitPayloads
""",
        encoding="utf-8",
    )

    fake_dcs_type: Any = SimpleNamespace(id="TESTJET")
    fake_aircraft: Any = SimpleNamespace(dcs_unit_type=fake_dcs_type)
    stock: Any = SimpleNamespace(name="DCS Stock Preset", is_custom=False)
    user_lo: Any = SimpleNamespace(name="My Custom Fit", is_custom=False)
    ret_lo: Any = SimpleNamespace(name="Retribution Strike", is_custom=False)

    with (
        patch.object(PayloadDirectories, "preferred", user_dir),
        patch.object(PayloadDirectories, "fallback", fallback_dir),
        patch.object(PayloadDirectories, "user", return_value=user_dir),
        patch(
            "qt_ui.windows.mission.flight.payload.loadout_helpers.Loadout.iter_for_aircraft",
            return_value=[stock, user_lo, ret_lo],
        ),
    ):
        names = user_and_retribution_payload_names(fake_dcs_type)
        assert names == {"My Custom Fit", "Retribution Strike"}

        filtered = allowed_ui_loadouts_for_aircraft(fake_aircraft)
        assert [lo.name for lo in filtered] == ["My Custom Fit", "Retribution Strike"]

        # Legacy stock loadout currently equipped on a flight is preserved.
        preserved = allowed_ui_loadouts_for_aircraft(fake_aircraft, current=stock)
        assert [lo.name for lo in preserved] == [
            "DCS Stock Preset",
            "My Custom Fit",
            "Retribution Strike",
        ]

    # Fallback: aircraft with zero user/Retribution payloads keeps all stock presets.
    empty_dcs_type: Any = SimpleNamespace(id="EMPTYJET")
    empty_aircraft: Any = SimpleNamespace(dcs_unit_type=empty_dcs_type)
    with (
        patch.object(PayloadDirectories, "preferred", user_dir),
        patch.object(PayloadDirectories, "fallback", fallback_dir),
        patch.object(PayloadDirectories, "user", return_value=user_dir),
        patch(
            "qt_ui.windows.mission.flight.payload.loadout_helpers.Loadout.iter_for_aircraft",
            return_value=[stock],
        ),
    ):
        fallback_result = allowed_ui_loadouts_for_aircraft(empty_aircraft)
        assert [lo.name for lo in fallback_result] == ["DCS Stock Preset"]


def test_weapon_menu_tree_cascades_like_dcs_me() -> None:
    stores = [
        _fake_weapon("GBU-10 - 2000lb Laser Guided Bomb", "{GBU10}", WeaponType.LGB),
        _fake_weapon("BRU-61/A with 1 x GBU-53/B SDB II", "{SDB2_1}"),
        _fake_weapon("BRU-61/A with 2 x GBU-53/B SDB II", "{SDB2_2}"),
        _fake_weapon("BRU-61/A with 3 x GBU-53/B SDB II", "{SDB2_3}"),
        _fake_weapon("BRU-61/A with 4 x GBU-53/B SDB II", "{SDB2_4}"),
        _fake_weapon(
            "BDU-50LGB - 500lb Laser Guided Inert Practice Bomb LD", "{BDU50}"
        ),
        _fake_weapon("CBU-97 - 10 x SFW Cluster Bomb", "{CBU97}"),
        _fake_weapon("AIM-260A - Active Radar AAM", "{AIM260_1}"),
        _fake_weapon("AMBER 2x AIM-260A - Active Radar AAM", "{AIM260_2}"),
        _fake_weapon("AN/AAQ-33 - Advanced Targeting Pod", "{AAQ33}", WeaponType.TGP),
        _fake_weapon("ALQ-184 - ECM Pod", "{ALQ184}", WeaponType.JAMMER),
    ]

    assert weapon_menu_path(stores[5]) == ("BOMBS", "Training")
    assert extract_weapon_family(stores[1]) == "GBU-53/B SDB II"
    assert extract_weapon_family(stores[8]) == "AIM-260A"

    tree = build_weapon_menu_tree(stores)
    by_top = {node.label: node for node in tree}
    assert list(by_top.keys()) == ["AA MISSILES", "BOMBS", "PODS"]

    aa_items = {node.label: node for node in by_top["AA MISSILES"].children}
    assert "AIM-260A (2)" in aa_items
    assert len(aa_items["AIM-260A (2)"].children) == 2

    bombs_by_sub = {node.label: node for node in by_top["BOMBS"].children}
    assert list(bombs_by_sub.keys()) == ["CBU", "GBU", "Training"]

    gbu_by_label = {node.label: node for node in bombs_by_sub["GBU"].children}
    # Single-variant GBU-10 stays flat; 4-variant SDB II collapses into submenu.
    assert "GBU-10 - 2000lb Laser Guided Bomb" in gbu_by_label
    assert gbu_by_label["GBU-10 - 2000lb Laser Guided Bomb"].weapon is not None
    assert "GBU-53/B SDB II (4)" in gbu_by_label
    assert [c.label for c in gbu_by_label["GBU-53/B SDB II (4)"].children] == [
        "BRU-61/A with 1 x GBU-53/B SDB II",
        "BRU-61/A with 2 x GBU-53/B SDB II",
        "BRU-61/A with 3 x GBU-53/B SDB II",
        "BRU-61/A with 4 x GBU-53/B SDB II",
    ]

    pods_by_sub = {node.label: node for node in by_top["PODS"].children}
    assert list(pods_by_sub.keys()) == ["Targeting / NAV", "EW / ECM"]
