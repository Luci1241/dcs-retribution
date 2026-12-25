from __future__ import annotations

from types import SimpleNamespace
from typing import cast

from dcs.mapping import Point
from dcs.terrain import (
    Afghanistan,
    Caucasus,
    Falklands,
    GermanyColdWar,
    Iraq,
    Kola,
    MarianaIslands,
    Nevada,
    Normandy,
    PersianGulf,
    Sinai,
    Syria,
    TheChannel,
)
from shapely.geometry import LineString

from game.server.leaflet import ShapelyUtil
from game.theater import ConflictTheater

ALL_TERRAINS = [
    Afghanistan,
    Caucasus,
    Falklands,
    GermanyColdWar,
    Iraq,
    Kola,
    MarianaIslands,
    Nevada,
    Normandy,
    PersianGulf,
    Sinai,
    Syria,
    TheChannel,
]


def test_vectorized_line_to_leaflet_matches_point_latlng_all_terrains() -> None:
    sample_xy = [(0.0, 0.0), (50_000.0, -25_000.0), (-120_000.0, 80_000.0)]
    line = LineString(sample_xy)
    for terrain_cls in ALL_TERRAINS:
        terrain = terrain_cls()
        theater = cast(ConflictTheater, SimpleNamespace(terrain=terrain))
        actual = ShapelyUtil.line_to_leaflet(line, theater)
        assert len(actual) == len(sample_xy)
        for (x, y), got in zip(sample_xy, actual):
            expected = Point(x, y, terrain).latlng()
            assert abs(got.lat - expected.lat) < 1e-9, terrain_cls.__name__
            assert abs(got.lng - expected.lng) < 1e-9, terrain_cls.__name__
