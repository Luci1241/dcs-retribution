from __future__ import annotations

import re
from pathlib import Path
from typing import Type

import dcs.helicopters as helicopters
import dcs.planes as planes
import pytest
from dcs.lua import loads
from dcs.unittype import FlyingType

from game.ato.loadouts import Loadout
from game.data.weapons import Pylon, Weapon
from pydcs_extensions import load_mods
from pydcs_extensions.ch_aim174b import (
    CH_AIM174B_CHEEK_CLSID,
    set_ch_aim174b_active,
)
from pydcs_extensions.f16v_pobit import eject_f16v_pobit, inject_f16v_pobit

REPO_ROOT = Path(__file__).resolve().parents[2]
CUSTOMIZED_PAYLOADS_DIR = REPO_ROOT / "resources" / "customized_payloads"

STALE_R60M_CLSID = "{682A481F-0CB5-4693-A382-D00DD4A156D7}"
UNIT_TYPE_RE = re.compile(r'\["unitType"\]\s*=\s*"([^"]+)"')


def _stock_flying_types() -> dict[str, Type[FlyingType]]:
    stock: dict[str, Type[FlyingType]] = {}
    for mapping in (planes.plane_map, helicopters.helicopter_map):
        for unit_id, unit_type in mapping.items():
            if unit_type.__module__.startswith("dcs."):
                stock[unit_id] = unit_type
    return stock


@pytest.mark.parametrize(
    ("filename", "unit_id"),
    [
        ("Su-17M4.lua", "Su-17M4"),
        ("MiG-25PD.lua", "MiG-25PD"),
        ("MiG-27K.lua", "MiG-27K"),
    ],
)
def test_customized_payloads_r60m_clsid_valid_on_all_pylons(
    filename: str, unit_id: str
) -> None:
    payload_path = CUSTOMIZED_PAYLOADS_DIR / filename
    raw = payload_path.read_text(encoding="utf-8")
    assert STALE_R60M_CLSID not in raw

    data = loads(raw)["unitPayloads"]
    assert data["name"] == unit_id
    assert data["unitType"] == unit_id
    unit_type = planes.plane_map[unit_id]

    invalid: list[tuple[str, int, str]] = []
    for payload in data["payloads"].values():
        for pylon in payload.get("pylons", {}).values():
            num = pylon["num"]
            clsid = pylon["CLSID"]
            pylon_cls = getattr(unit_type, f"Pylon{num}", None)
            allowed = (
                {
                    v[1]["clsid"]
                    for v in vars(pylon_cls).values()
                    if isinstance(v, tuple) and len(v) == 2 and isinstance(v[1], dict)
                }
                if pylon_cls is not None
                else set()
            )
            if clsid not in allowed:
                invalid.append((payload["name"], num, clsid))

    assert invalid == [], f"Invalid pylons in {filename}: {invalid}"


def test_all_stock_customized_payloads_valid_on_all_pylons() -> None:
    stock_types = _stock_flying_types()
    assert len(stock_types) >= 150

    invalid: list[tuple[str, str, int, str, str]] = []
    checked_files = 0
    checked_payloads = 0

    try:
        for payload_path in sorted(CUSTOMIZED_PAYLOADS_DIR.glob("*.lua")):
            raw = payload_path.read_text(encoding="utf-8")
            match = UNIT_TYPE_RE.search(raw)
            if match is None:
                continue
            unit_id = match.group(1)
            unit_type = stock_types.get(unit_id)
            if unit_type is None:
                continue

            data = loads(raw)["unitPayloads"]
            assert data["unitType"] == unit_id
            checked_files += 1

            for payload in data.get("payloads", {}).values():
                pname = payload["name"]
                checked_payloads += 1

                if unit_id == "F-16C_50":
                    if pname.endswith((" (PoBit)", " (PoBit AI)")):
                        inject_f16v_pobit()
                    else:
                        eject_f16v_pobit()
                    Pylon.clear_cache()
                elif unit_id == "FA-18C_hornet":
                    set_ch_aim174b_active(pname.endswith(" (AIM-174B)"))

                pylons = payload.get("pylons", {})
                if not Loadout.valid_payload(pylons, unit_type):
                    for key, pylon in pylons.items():
                        clsid = pylon["CLSID"]
                        if not clsid:
                            continue
                        num = pylon.get("num", key)
                        weapon = Weapon.with_clsid(clsid)
                        if weapon is None:
                            invalid.append(
                                (payload_path.name, pname, num, clsid, "UNKNOWN_WEAPON")
                            )
                        elif num not in unit_type.pylons:
                            invalid.append(
                                (payload_path.name, pname, num, clsid, "BAD_PYLON_NUM")
                            )
                        elif not Pylon.for_dcs_type(unit_type, num).can_equip(weapon):
                            invalid.append(
                                (payload_path.name, pname, num, clsid, "CANNOT_EQUIP")
                            )
                    if not any(
                        entry[0] == payload_path.name and entry[1] == pname
                        for entry in invalid
                    ):
                        invalid.append(
                            (payload_path.name, pname, -1, "", "VALID_PAYLOAD_FALSE")
                        )
    finally:
        eject_f16v_pobit()
        set_ch_aim174b_active(False)
        Pylon.clear_cache()

    assert checked_files >= 50
    assert checked_payloads >= 100
    assert invalid == [], f"Invalid stock customized payloads: {invalid}"


@pytest.mark.parametrize(
    ("filename", "unit_id"),
    [
        ("CH_MiG-29MU2.lua", "CH_MiG-29MU2"),
        ("CH_Su-24MU.lua", "CH_Su-24MU"),
        ("CH_Su-27P1M.lua", "CH_Su-27P1M"),
    ],
)
def test_ch_ukraine_customized_payloads_and_aasm250_valid(
    filename: str, unit_id: str
) -> None:
    load_mods()
    aasm = Weapon.with_clsid("{CH_AASM250}")
    assert aasm is not None
    assert aasm.weapon_group.name == "AASM-250 HAMMER"
    assert aasm.weapon_group.introduction_year == 2007

    payload_path = CUSTOMIZED_PAYLOADS_DIR / filename
    data = loads(payload_path.read_text(encoding="utf-8"))["unitPayloads"]
    assert data["unitType"] == unit_id
    unit_type = planes.plane_map[unit_id]

    for payload in data["payloads"].values():
        pylons = payload.get("pylons", {})
        assert Loadout.valid_payload(
            pylons, unit_type
        ), f"Invalid payload {payload['name']} in {filename}"


def test_awing_customized_payload_parses() -> None:
    payload_path = CUSTOMIZED_PAYLOADS_DIR / "AWING.lua"
    data = loads(payload_path.read_text(encoding="utf-8"))["unitPayloads"]
    assert data["unitType"] == "AWING"
    payload_names = {p["name"] for p in data["payloads"].values()}
    assert payload_names == {"Liberation BARCAP", "Liberation TARCAP"}
    for payload in data["payloads"].values():
        pylons = {p["num"]: p["CLSID"] for p in payload["pylons"].values()}
        assert pylons == {1: "{PROTONM1}", 3: "{PROTONM1}"}


def test_sa342l_has_retribution_escort_mistral_payload() -> None:
    payload_path = CUSTOMIZED_PAYLOADS_DIR / "SA342L.lua"
    data = loads(payload_path.read_text(encoding="utf-8"))["unitPayloads"]
    by_name = {p["name"]: p for p in data["payloads"].values()}
    assert "Retribution Escort" in by_name
    escort_pylons = by_name["Retribution Escort"]["pylons"]
    assert Loadout.valid_payload(escort_pylons, helicopters.SA342L)
    mapping = {p["num"]: p["CLSID"] for p in escort_pylons.values()}
    assert mapping == {
        1: "{SA342_Mistral_R2}",
        2: "{SA342_Mistral_L2}",
        3: "{FAS}",
        4: "{IR_Deflector}",
    }


def test_valid_payload_enforces_pylon_compatibility() -> None:
    # Incompatible weapon on an existing pylon is rejected.
    assert not Loadout.valid_payload(
        {1: {"CLSID": "{B0DBC591-0F52-4F7D-AD7B-51E67725FB81}", "num": 1}},
        planes.Su_24M,
    )
    assert not Loadout.valid_payload(
        {3: {"CLSID": "{B06DD79A-F21E-4EB9-BD9D-AB3844618C93}", "num": 3}},
        planes.F_16A,
    )
    assert not Loadout.valid_payload(
        {2: {"CLSID": "{2x9M120_Ataka_V}", "num": 2}},
        helicopters.Mi_24P,
    )

    # Non-existent pylon number is rejected.
    assert not Loadout.valid_payload(
        {6: {"CLSID": "{IR_Deflector}", "num": 6}},
        helicopters.SA342M,
    )

    # <CLEAN> is preserved on valid pylons and rejected on invalid pylon numbers.
    assert Loadout.valid_payload(
        {3: {"CLSID": "<CLEAN>", "num": 3}},
        helicopters.Mi_8MT,
    )
    assert not Loadout.valid_payload(
        {99: {"CLSID": "<CLEAN>", "num": 99}},
        helicopters.Mi_8MT,
    )

    # Dynamic PoBit F-16V and CH AIM-174B rules remain enforced alongside pylon checks.
    try:
        eject_f16v_pobit()
        Pylon.clear_cache()
        assert not Loadout.valid_payload(
            {3: {"CLSID": "{POBIT_F16V_SIAW}", "num": 3}},
            planes.F_16C_50,
        )
        assert not Loadout.valid_payload(
            {13: {"CLSID": "{F16V_cft_03}", "num": 13}},
            planes.F_16C_50,
        )

        inject_f16v_pobit()
        Pylon.clear_cache()
        assert Loadout.valid_payload(
            {3: {"CLSID": "{POBIT_F16V_SIAW}", "num": 3}},
            planes.F_16C_50,
        )
        # Wingtip pylon 1 cannot carry SiAW even when PoBit is active.
        assert not Loadout.valid_payload(
            {1: {"CLSID": "{POBIT_F16V_SIAW}", "num": 1}},
            planes.F_16C_50,
        )

        set_ch_aim174b_active(False)
        assert Loadout.valid_payload(
            {4: {"CLSID": CH_AIM174B_CHEEK_CLSID, "num": 4}},
            planes.FA_18C_hornet,
        )
        set_ch_aim174b_active(True)
        assert not Loadout.valid_payload(
            {4: {"CLSID": CH_AIM174B_CHEEK_CLSID, "num": 4}},
            planes.FA_18C_hornet,
        )
    finally:
        eject_f16v_pobit()
        set_ch_aim174b_active(False)
        Pylon.clear_cache()
