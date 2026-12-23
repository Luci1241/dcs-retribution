from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

from dcs.mapping import Point
from dcs.terrain import Caucasus
from shapely.geometry import MultiPolygon, Point as ShapelyPoint, Polygon

from game.coalition import Coalition
from game.data.doctrine import ALL_DOCTRINES
from game.flightplan.corridor import enemy_control_point_buffer
from game.flightplan.holdzonegeometry import HoldZoneGeometry
from game.flightplan.joinzonegeometry import JoinZoneGeometry
from game.flightplan.refuelzonegeometry import RefuelZoneGeometry
from game.theater import ConflictTheater, Player
from game.utils import nautical_miles


def _make_stub_coalition(
    terrain: Caucasus,
    enemy_cp_points: list[Point],
    threat_poly: MultiPolygon | Polygon,
) -> tuple[Coalition, ConflictTheater]:
    cps = [
        SimpleNamespace(
            captured=Player.RED,
            position=pt,
        )
        for pt in enemy_cp_points
    ]
    theater = SimpleNamespace(
        controlpoints=cps,
        terrain=terrain,
        landmap=None,
    )
    doctrine = ALL_DOCTRINES[0]
    nav_mesh = SimpleNamespace(
        map_bounds=lambda _t: ShapelyPoint(0, 0).buffer(nautical_miles(500).meters)
    )
    coalition = SimpleNamespace(
        player=Player.BLUE,
        doctrine=doctrine,
        nav_mesh=nav_mesh,
        opponent=SimpleNamespace(threat_zone=SimpleNamespace(all=threat_poly)),
        game=SimpleNamespace(theater=theater),
    )
    return cast(Coalition, coalition), cast(ConflictTheater, theater)


def test_enemy_cp_buffer_excludes_ring_containing_home() -> None:
    terrain = Caucasus()
    near_enemy = Point(nautical_miles(10).meters, 0, terrain)
    far_enemy = Point(nautical_miles(100).meters, 0, terrain)
    home = Point(0, 0, terrain)
    coalition, _ = _make_stub_coalition(
        terrain, [near_enemy, far_enemy], MultiPolygon([])
    )

    buf = enemy_control_point_buffer(coalition, exclude_near=home)
    assert not buf.intersects(ShapelyPoint(near_enemy.x, near_enemy.y))
    assert buf.intersects(ShapelyPoint(far_enemy.x, far_enemy.y))


def test_refuel_zone_avoids_threat_and_enemy_cp_with_fallback() -> None:
    terrain = Caucasus()
    home = Point(0, 0, terrain)
    join = Point(nautical_miles(120).meters, 0, terrain)
    enemy_on_leg = Point(nautical_miles(90).meters, 0, terrain)
    threat = ShapelyPoint(enemy_on_leg.x, enemy_on_leg.y).buffer(
        nautical_miles(25).meters
    )
    coalition, _ = _make_stub_coalition(terrain, [enemy_on_leg], MultiPolygon([threat]))

    refuel = RefuelZoneGeometry(home, join, coalition).find_best_refuel_point()
    refuel_sh = ShapelyPoint(refuel.x, refuel.y)
    assert not threat.intersects(refuel_sh)

    # Giant SM-6 / SA-5 bubble covering everything must still return a valid point.
    giant_threat = ShapelyPoint(0, 0).buffer(nautical_miles(400).meters)
    giant_coalition, _ = _make_stub_coalition(
        terrain, [enemy_on_leg], MultiPolygon([giant_threat])
    )
    fallback = RefuelZoneGeometry(home, join, giant_coalition).find_best_refuel_point()
    assert fallback.distance_to_point(home) > 0


def test_hold_and_join_survive_giant_sm6_threat_bubble() -> None:
    terrain = Caucasus()
    home = Point(0, 0, terrain)
    ip = Point(nautical_miles(160).meters, 0, terrain)
    target = Point(nautical_miles(200).meters, 0, terrain)
    enemy_cp = Point(nautical_miles(80).meters, nautical_miles(10).meters, terrain)
    giant_threat = ShapelyPoint(0, 0).buffer(nautical_miles(400).meters)
    coalition, theater = _make_stub_coalition(
        terrain, [enemy_cp], MultiPolygon([giant_threat])
    )

    join = JoinZoneGeometry(target, home, ip, coalition).find_best_join_point()
    assert join is not None
    # Tier 3 keeps JOIN outside enemy CP buffer even under giant threat bubble.
    assert join.distance_to_point(enemy_cp) >= nautical_miles(19).meters

    hold = HoldZoneGeometry(
        target, home, ip, join, coalition, theater
    ).find_best_hold_point()
    assert hold is not None
    assert hold.distance_to_point(home) >= nautical_miles(5).meters
