from __future__ import annotations

import random
from dataclasses import dataclass
from typing import TYPE_CHECKING

from dcs import Point
from shapely.geometry import MultiPolygon, Point as ShapelyPoint

from game.ato.flightplans.waypointbuilder import WaypointBuilder
from game.flightplan import JoinZoneGeometry
from game.flightplan.corridor import enemy_control_point_buffer, segment_exposure_score
from game.flightplan.ipsolver import IpSolver
from game.flightplan.refuelzonegeometry import RefuelZoneGeometry
from game.flightplan.standoff import effective_ingress_doctrine
from game.navmesh import NavMeshError
from game.persistency import waypoint_debug_directory
from game.utils import dcs_to_shapely_point, nautical_miles

if TYPE_CHECKING:
    from game.ato import Package
    from game.coalition import Coalition


@dataclass
class PackageWaypoints:
    join: Point
    ingress: Point
    initial: Point
    split: Point
    refuel: Point

    @staticmethod
    def _in_navmesh(point: Point, coalition: Coalition) -> bool:
        if hasattr(coalition.nav_mesh, "localize"):
            return coalition.nav_mesh.localize(point) is not None
        return True

    @staticmethod
    def _route_exposure_and_path(
        origin: Point,
        candidate: Point,
        target: Point,
        coalition: Coalition,
        enemy_cp_poly: MultiPolygon,
    ) -> tuple[float, list[Point]]:
        threat_zone = coalition.opponent.threat_zone.all
        try:
            path = coalition.nav_mesh.shortest_path(origin, candidate)
        except NavMeshError:
            path = [origin, candidate]
        score = 0.0
        for a, b in zip(path, path[1:]):
            score += segment_exposure_score(
                a, b, coalition, enemy_cp_poly, threat_zone=threat_zone
            )
        score += segment_exposure_score(
            candidate, target, coalition, enemy_cp_poly, threat_zone=threat_zone
        )
        return score, path

    @staticmethod
    def _route_exposure_via_navmesh(
        origin: Point,
        candidate: Point,
        target: Point,
        coalition: Coalition,
        enemy_cp_poly: MultiPolygon,
    ) -> float:
        score, _path = PackageWaypoints._route_exposure_and_path(
            origin, candidate, target, coalition, enemy_cp_poly
        )
        return score

    @staticmethod
    def _refine_ingress_point_with_path(
        origin: Point,
        target: Point,
        baseline_ip: Point,
        coalition: Coalition,
        enemy_cp_poly: MultiPolygon,
    ) -> tuple[Point, list[Point]]:
        standoff = target.distance_to_point(baseline_ip)
        if standoff <= 0:
            return baseline_ip, [origin, baseline_ip]

        air_defenses = coalition.opponent.threat_zone.air_defenses
        threat_zone = coalition.opponent.threat_zone.all
        baseline_dist = origin.distance_to_point(
            baseline_ip
        ) + baseline_ip.distance_to_point(target)
        baseline_score, baseline_path = PackageWaypoints._route_exposure_and_path(
            origin, baseline_ip, target, coalition, enemy_cp_poly
        )

        # Pre-score ring candidates with cheap 2-segment exposure (zero A* calls),
        # then verify at most the top 3 with navmesh shortest_path (<= 4 A* calls).
        prescored: list[tuple[float, Point]] = []
        target_dist = origin.distance_to_point(target)
        for deg in range(0, 360, 15):
            cand = target.point_from_heading(deg, standoff)
            cand_sh = ShapelyPoint(cand.x, cand.y)
            if origin.distance_to_point(cand) > target_dist:
                continue
            if not PackageWaypoints._in_navmesh(cand, coalition):
                continue
            if not air_defenses.is_empty and air_defenses.intersects(cand_sh):
                continue
            if not enemy_cp_poly.is_empty and enemy_cp_poly.intersects(cand_sh):
                continue
            total_dist = origin.distance_to_point(cand) + standoff
            if total_dist > 1.35 * baseline_dist:
                continue
            rough_score = segment_exposure_score(
                origin, cand, coalition, enemy_cp_poly, threat_zone=threat_zone
            ) + segment_exposure_score(
                cand, target, coalition, enemy_cp_poly, threat_zone=threat_zone
            )
            prescored.append((rough_score, cand))

        prescored.sort(key=lambda item: item[0])
        best_ip = baseline_ip
        best_score = baseline_score
        best_path = baseline_path
        for _rough, cand in prescored[:3]:
            score, path = PackageWaypoints._route_exposure_and_path(
                origin, cand, target, coalition, enemy_cp_poly
            )
            if score < best_score * 0.92:
                best_score = score
                best_ip = cand
                best_path = path

        return best_ip, best_path

    @staticmethod
    def _refine_ingress_point(
        origin: Point,
        target: Point,
        baseline_ip: Point,
        coalition: Coalition,
        enemy_cp_poly: MultiPolygon,
    ) -> Point:
        best_ip, _best_path = PackageWaypoints._refine_ingress_point_with_path(
            origin, target, baseline_ip, coalition, enemy_cp_poly
        )
        return best_ip

    @staticmethod
    def _find_split_point(
        origin: Point,
        target: Point,
        join_point: Point,
        coalition: Coalition,
        enemy_cp_poly: MultiPolygon,
    ) -> Point:
        threat_zone = coalition.opponent.threat_zone.all
        base_dist = target.distance_to_point(join_point)
        base_heading = target.heading_between_point(join_point)

        def score_pt(pt: Point) -> float:
            return segment_exposure_score(
                target, pt, coalition, enemy_cp_poly, threat_zone=threat_zone
            ) + segment_exposure_score(
                pt, origin, coalition, enemy_cp_poly, threat_zone=threat_zone
            )

        best_pt = join_point
        best_score = score_pt(join_point)
        for offset in (-45.0, -30.0, -15.0, 15.0, 30.0, 45.0):
            cand = target.point_from_heading(base_heading + offset, base_dist)
            cand_sh = ShapelyPoint(cand.x, cand.y)
            if not PackageWaypoints._in_navmesh(cand, coalition):
                continue
            if not threat_zone.is_empty and threat_zone.intersects(cand_sh):
                continue
            if not enemy_cp_poly.is_empty and enemy_cp_poly.intersects(cand_sh):
                continue
            score = score_pt(cand)
            if score < best_score * 0.92:
                best_score = score
                best_pt = cand

        return best_pt

    @staticmethod
    def create(
        package: Package, coalition: Coalition, dump_debug_info: bool
    ) -> PackageWaypoints:
        origin = package.departure_closest_to_target()

        # Start by picking the best IP for the attack (IpSolver untouched for fuzz tests).
        ip_doctrine = effective_ingress_doctrine(
            package, origin.position, coalition.doctrine
        )
        ip_solver = IpSolver(
            dcs_to_shapely_point(origin.position),
            dcs_to_shapely_point(package.target.position),
            ip_doctrine,
            coalition.opponent.threat_zone.air_defenses,
        )
        ip_solver.set_debug_properties(
            waypoint_debug_directory() / "IP", coalition.game.theater.terrain
        )
        ingress_point_shapely = ip_solver.solve()
        if dump_debug_info:
            ip_solver.dump_debug_info()

        baseline_ingress = origin.position.new_in_same_map(
            ingress_point_shapely.x, ingress_point_shapely.y
        )
        enemy_cp_poly = enemy_control_point_buffer(
            coalition, exclude_near=origin.position
        )
        ingress_point, ingress_path = PackageWaypoints._refine_ingress_point_with_path(
            origin.position,
            package.target.position,
            baseline_ingress,
            coalition,
            enemy_cp_poly,
        )

        tgt_point = package.target.position
        initial_point = PackageWaypoints.get_initial_point(ingress_point, tgt_point)

        join_point = JoinZoneGeometry(
            package.target.position,
            origin.position,
            ingress_point,
            coalition,
            enemy_cp_poly=enemy_cp_poly,
            nav_path=ingress_path,
        ).find_best_join_point()

        split_point = PackageWaypoints._find_split_point(
            origin.position,
            package.target.position,
            join_point,
            coalition,
            enemy_cp_poly,
        )

        refuel_point = RefuelZoneGeometry(
            origin.position,
            join_point,
            coalition,
            enemy_cp_poly=enemy_cp_poly,
        ).find_best_refuel_point()

        return PackageWaypoints(
            WaypointBuilder.perturb(join_point),
            ingress_point,
            initial_point,
            WaypointBuilder.perturb(split_point),
            refuel_point,
        )

    @staticmethod
    def get_initial_point(ingress_point: Point, tgt_point: Point) -> Point:
        hdg = tgt_point.heading_between_point(ingress_point)
        # Generate a waypoint randomly between 7 & 9 NM
        dist = nautical_miles(random.random() * 2 + 7).meters
        initial_point = tgt_point.point_from_heading(hdg, dist)
        return initial_point
