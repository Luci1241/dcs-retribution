from __future__ import annotations

from types import SimpleNamespace
from typing import cast

import pytest
from dcs.mapping import Point
from dcs.terrain import Caucasus
from shapely.geometry import LineString, Point as ShapelyPoint, Polygon

from game.navmesh import NavMesh, NavMeshError, NavMeshPoly, NavPoint
from game.theater import ConflictTheater


def _make_theater() -> ConflictTheater:
    terrain = Caucasus()
    cp = SimpleNamespace(position=Point(0, 0, terrain), ground_objects=[])
    cp2 = SimpleNamespace(position=Point(100, 100, terrain), ground_objects=[])
    return cast(
        ConflictTheater,
        SimpleNamespace(controlpoints=[cp, cp2], terrain=terrain),
    )


def test_navpoint_hash_and_eq_consistent() -> None:
    poly_a = NavMeshPoly(0, Polygon([(0, 0), (10, 0), (0, 10)]), False)
    poly_b = NavMeshPoly(1, Polygon([(10, 0), (10, 10), (0, 10)]), False)

    p1 = NavPoint(ShapelyPoint(1.0, 2.0), poly_a)
    p2 = NavPoint.from_xy(1.0 + 1e-7, 2.0 - 1e-7, poly_a)
    p3 = NavPoint.from_xy(1.0, 2.0, poly_b)
    p4 = NavPoint.from_xy(2.0, 2.0, poly_a)

    assert p1 == p2
    assert hash(p1) == hash(p2)
    assert p1 != p3
    assert p1 != p4
    assert p2.point.equals(ShapelyPoint(p2.x, p2.y))


def test_localize_tie_breaking_matches_linear_scan() -> None:
    theater = _make_theater()
    # Overlapping triangles: index 0 must win for the shared point (5, 5).
    p0 = NavMeshPoly(0, Polygon([(0, 0), (10, 0), (0, 10)]), False)
    p1 = NavMeshPoly(1, Polygon([(0, 0), (10, 0), (10, 10)]), False)
    mesh = NavMesh([p0, p1], theater)

    found = mesh.localize(Point(5, 5, theater.terrain))
    assert found is p0
    assert mesh.localize(Point(50, 50, theater.terrain)) is None


def test_shortest_path_avoids_threatened_poly_and_raises_outside() -> None:
    theater = _make_theater()
    p0 = NavMeshPoly(0, Polygon([(0, 0), (10, 0), (10, 10), (0, 10)]), False)
    p1 = NavMeshPoly(1, Polygon([(10, 0), (20, 0), (20, 10), (10, 10)]), True)
    p2 = NavMeshPoly(2, Polygon([(20, 0), (30, 0), (30, 10), (20, 10)]), False)
    p0.neighbors[p1] = LineString([(10, 0), (10, 10)])
    p1.neighbors[p0] = LineString([(10, 0), (10, 10)])
    p1.neighbors[p2] = LineString([(20, 0), (20, 10)])
    p2.neighbors[p1] = LineString([(20, 0), (20, 10)])
    mesh = NavMesh([p0, p1, p2], theater)

    origin = Point(5, 5, theater.terrain)
    dest = Point(25, 5, theater.terrain)
    path = mesh.shortest_path(origin, dest)
    assert len(path) >= 2
    assert path[0].x == pytest.approx(origin.x)
    assert path[-1].x == pytest.approx(dest.x)

    with pytest.raises(NavMeshError):
        mesh.shortest_path(Point(-100, -100, theater.terrain), dest)
    with pytest.raises(NavMeshError):
        mesh.shortest_path(origin, Point(100, 100, theater.terrain))


def test_map_bounds_cached_for_same_theater() -> None:
    theater = _make_theater()
    other = _make_theater()
    mesh = NavMesh([], theater)

    b1 = mesh.map_bounds(theater)
    b2 = mesh.map_bounds(theater)
    b3 = mesh.map_bounds(other)
    assert b1 is b2
    assert b3 is not b1


def test_associate_neighbors_handles_t_junction_and_sliver() -> None:
    p0 = NavMeshPoly(0, Polygon([(0, 0), (10, 0), (5, 10)]), False)
    p1 = NavMeshPoly(1, Polygon([(0, 0), (5, 0), (0, -10)]), False)
    NavMesh.associate_neighbors([p0, p1])
    assert isinstance(p0.neighbors[p1], LineString)
    assert p0.neighbors[p1].equals(LineString([(0, 0), (5, 0)]))

    sliver = NavMeshPoly(0, Polygon([(0.1, 0.1), (0.5, 0.1), (0.1, 0.5)]), False)
    NavMesh.associate_neighbors([sliver])
    assert sliver.neighbors == {}
