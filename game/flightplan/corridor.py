"""Shared geometry helpers for enemy-CP standoff and corridor-exposure scoring."""

from __future__ import annotations

from typing import Any, Optional, TYPE_CHECKING

import shapely.ops
from dcs import Point
from shapely.geometry import LineString, MultiPolygon, Point as ShapelyPoint, Polygon
from shapely.geometry.base import BaseGeometry

from game.utils import Distance, nautical_miles

if TYPE_CHECKING:
    from game.coalition import Coalition


def as_multipolygon(geom: BaseGeometry) -> MultiPolygon:
    """Normalize any Shapely geometry result into a MultiPolygon."""
    if geom.is_empty:
        return MultiPolygon([])
    if isinstance(geom, MultiPolygon):
        return geom
    if isinstance(geom, Polygon):
        return MultiPolygon([geom])
    polys = [g for g in getattr(geom, "geoms", ()) if isinstance(g, Polygon)]
    return MultiPolygon(polys)


def enemy_control_point_buffer(
    coalition: Coalition,
    radius: Distance = nautical_miles(20),
    exclude_near: Optional[Point] = None,
) -> MultiPolygon:
    """Return a prepared MultiPolygon buffering every opposing non-neutral ControlPoint.

    Any individual CP circle containing ``exclude_near`` is omitted so frontline
    friendly bases are never swallowed by a neighboring enemy CP's standoff ring.
    """
    radius_m = radius.meters
    enemy_cps = [
        cp
        for cp in coalition.game.theater.controlpoints
        if not cp.captured.is_neutral and cp.captured != coalition.player
    ]
    if not enemy_cps:
        return MultiPolygon([])

    radius_sq = radius_m * radius_m
    enemy_cp_key = tuple(
        (getattr(cp, "id", id(cp)), cp.position.x, cp.position.y) for cp in enemy_cps
    )
    excluded_ids: list[Any] = []
    included_cps: list[Any] = []
    if exclude_near is not None:
        ex, ey = exclude_near.x, exclude_near.y
        for cp in enemy_cps:
            dx = cp.position.x - ex
            dy = cp.position.y - ey
            if dx * dx + dy * dy <= radius_sq:
                excluded_ids.append(getattr(cp, "id", id(cp)))
            else:
                included_cps.append(cp)
    else:
        included_cps = enemy_cps
    cache_key = (enemy_cp_key, coalition.player, radius_m, tuple(excluded_ids))

    cache: dict[Any, MultiPolygon] | None = getattr(
        coalition, "_enemy_cp_buffer_cache", None
    )
    if cache is None:
        cache = {}
        try:
            setattr(coalition, "_enemy_cp_buffer_cache", cache)
        except AttributeError:
            pass
    elif cache_key in cache:
        return cache[cache_key]

    if not included_cps:
        result = MultiPolygon([])
    else:
        circles = [
            ShapelyPoint(cp.position.x, cp.position.y).buffer(radius_m)
            for cp in included_cps
        ]
        result = as_multipolygon(shapely.ops.unary_union(circles))
    shapely.prepare(result)
    cache[cache_key] = result
    return result


def _intersection_length(line: LineString, geom: BaseGeometry) -> float:
    if geom.is_empty:
        return 0.0
    if not geom.intersects(line):
        return 0.0
    return float(line.intersection(geom).length)


def _landmap_inclusion_intersection_length(line: LineString, landmap: object) -> float:
    inclusion = getattr(landmap, "inclusion_zones", None)
    if inclusion is None or inclusion.is_empty:
        return 0.0
    tree_fn = getattr(landmap, "inclusion_strtree", None)
    if tree_fn is not None:
        tree = tree_fn()
        if tree is None:
            return 0.0
        indices = tree.query(line, predicate="intersects")
        if len(indices) == 0:
            return 0.0
        geoms = inclusion.geoms
        candidates = [geoms[int(i)] for i in indices]
        if len(candidates) == 1:
            return float(line.intersection(candidates[0]).length)
        return float(line.intersection(shapely.ops.unary_union(candidates)).length)
    return _intersection_length(line, inclusion)


def segment_exposure_score(
    a: Point,
    b: Point,
    coalition: Coalition,
    enemy_cp_poly: MultiPolygon,
    threat_zone: Optional[BaseGeometry] = None,
) -> float:
    """Compute weighted transit cost between ``a`` and ``b``.

    Penalizes enemy threat rings heavily (3x), enemy control point buffers (2x),
    and overland transit mildly (0.35x) so open-water Gulf corridors naturally win
    over cutting straight across enemy coastlines at similar distances.
    """
    line = LineString([(a.x, a.y), (b.x, b.y)])
    length = float(line.length)
    if length == 0.0:
        return 0.0

    tz = coalition.opponent.threat_zone.all if threat_zone is None else threat_zone
    score = length
    score += 3.0 * _intersection_length(line, tz)
    score += 2.0 * _intersection_length(line, enemy_cp_poly)

    landmap = getattr(coalition.game.theater, "landmap", None)
    if landmap is not None:
        score += 0.35 * _landmap_inclusion_intersection_length(line, landmap)

    return score
