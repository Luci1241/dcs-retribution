from __future__ import annotations

from pathlib import Path

import dcs.planes as planes
import pytest
from dcs.lua import loads

REPO_ROOT = Path(__file__).resolve().parents[2]
CUSTOMIZED_PAYLOADS_DIR = REPO_ROOT / "resources" / "customized_payloads"

STALE_R60M_CLSID = "{682A481F-0CB5-4693-A382-D00DD4A156D7}"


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
