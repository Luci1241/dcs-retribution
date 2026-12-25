import os
import pickle
from pathlib import Path

import pytest
import shapely as shp
from dcs.mapping import Point
from dcs.terrain.caucasus.caucasus import Caucasus
from shapely.geometry import MultiPolygon, Polygon, box

from game.theater import landmap
from game.theater.conflicttheater import ConflictTheater


def test_miz() -> None:
    """
    Test miz generation and loading
    """
    test_map = landmap.Landmap(
        inclusion_zones=MultiPolygon([Polygon([(0, 0), (0, 1), (1, 0)])]),
        exclusion_zones=MultiPolygon([Polygon([(1, 1), (0, 1), (1, 0)])]),
        sea_zones=MultiPolygon([Polygon([(0, 0), (0, 2), (1, 0)])]),
    )
    test_filename = "test.miz"
    landmap.to_miz(test_map, Caucasus(), test_filename)
    assert os.path.isfile("test.miz")
    loaded_map = landmap.from_miz("test.miz")
    assert test_map.inclusion_zones.equals_exact(
        loaded_map.inclusion_zones, tolerance=1e-6
    )
    assert test_map.sea_zones.equals_exact(loaded_map.sea_zones, tolerance=1e-6)
    assert test_map.exclusion_zones.equals_exact(
        loaded_map.exclusion_zones, tolerance=1e-6
    )

    if os.path.isfile(test_filename):
        os.remove(test_filename)


def _make_landmap() -> landmap.Landmap:
    inclusion = MultiPolygon([box(0, 0, 100, 100)])
    exclusion = MultiPolygon([box(20, 20, 40, 40), box(60, 60, 80, 80)])
    sea = MultiPolygon([box(10, 10, 25, 25), box(120, 0, 180, 100)])
    return landmap.Landmap(
        inclusion_zones=inclusion,
        exclusion_zones=exclusion,
        sea_zones=sea,
    )


def test_landmap_reprepares_after_unpickle() -> None:
    lm = _make_landmap()
    _ = lm.inclusion_zone_only
    restored = pickle.loads(pickle.dumps(lm))
    assert shp.is_prepared(restored.inclusion_zones)
    assert shp.is_prepared(restored.exclusion_zones)
    assert shp.is_prepared(restored.sea_zones)
    assert shp.is_prepared(restored.inclusion_zone_only)
    assert restored.inclusion_zone_only_boundary.equals(
        restored.inclusion_zone_only.boundary
    )


def test_load_landmap_prepares_real_theater() -> None:
    path = Path("resources/theaters/caucasus/landmap.p")
    lm = landmap.load_landmap(path)
    assert lm is not None
    assert shp.is_prepared(lm.inclusion_zones)
    assert shp.is_prepared(lm.exclusion_zones)
    assert shp.is_prepared(lm.sea_zones)


def test_is_on_land_and_is_in_sea_match_legacy_geoms_loop() -> None:
    terrain = Caucasus()
    lm = _make_landmap()
    theater = object.__new__(ConflictTheater)
    theater.terrain = terrain
    theater.landmap = lm

    def legacy_is_on_land(pt: Point, ignore_exclusion: bool = False) -> bool:
        if not landmap.poly_contains(pt.x, pt.y, lm.inclusion_zones):
            return False
        if not ignore_exclusion:
            for ez in lm.exclusion_zones.geoms:
                if landmap.poly_contains(pt.x, pt.y, ez):
                    return False
        return True

    def legacy_is_in_sea(pt: Point) -> bool:
        if legacy_is_on_land(pt):
            return False
        for ez in lm.exclusion_zones.geoms:
            if landmap.poly_contains(pt.x, pt.y, ez):
                return False
        for sz in lm.sea_zones.geoms:
            if landmap.poly_contains(pt.x, pt.y, sz):
                return True
        return False

    coords = [
        (5, 5),  # land only
        (15, 15),  # land + sea overlap -> land
        (22, 22),  # land + exclusion + sea -> excluded (neither)
        (30, 30),  # land + exclusion -> excluded
        (70, 70),  # second exclusion
        (150, 50),  # sea only
        (200, 200),  # outside all
        (0, 0),  # boundary
        (20, 20),  # exclusion boundary
        (120, 0),  # sea boundary
    ]
    for x, y in coords:
        pt = Point(x, y, terrain)
        assert theater.is_on_land(pt) == legacy_is_on_land(pt), (x, y)
        assert theater.is_on_land(pt, ignore_exclusion=True) == legacy_is_on_land(
            pt, ignore_exclusion=True
        ), (x, y)
        assert theater.is_in_sea(pt) == legacy_is_in_sea(pt), (x, y)
