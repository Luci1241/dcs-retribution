from __future__ import annotations

import yaml

from game.yaml_loader import load_yaml
from qt_ui.uiconstants import _LazyIconMap


def test_load_yaml_matches_safe_load() -> None:
    sample = "name: test\nitems:\n  - a: 1\n  - b: true\ndate: 2025-05-01\n"
    assert load_yaml(sample) == yaml.safe_load(sample)


def test_lazy_icon_map_mapping_semantics() -> None:
    m = _LazyIconMap()
    m.register("F-16C", "missing_a.jpg")
    m.alias("F-16C_50", "F-16C")

    assert "F-16C" in m
    assert "F-16C_50" in m.keys()
    assert "missing" not in m
    assert len(m) == 2
    assert m.get("missing") is None
    assert m._pixmaps == {}
    del m["F-16C_50"]
    assert "F-16C_50" not in m
