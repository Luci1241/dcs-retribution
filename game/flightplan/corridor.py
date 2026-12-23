"""Shared geometry helpers for enemy-CP standoff and corridor-exposure scoring."""

from __future__ import annotations

from typing import Optional, TYPE_CHECKING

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
    """Return a MultiPolygon buffering every opposing non-neutral ControlPoint.

    Any individual CP circle containing ``exclude_near`` is omitted so frontline
    friendly bases are never swallowed by a neighboring enemy CP's standoff ring.
    """
    exclude_pt = (
        ShapelyPoint(exclude_near.x, exclude_near.y)
        if exclude_near is not None
        else None
    )
    circles: list[Polygon] = []
    radius_m = radius.meters
    for cp in coalition.game.theater.controlpoints:
        if cp.captured.is_neutral or cp.captured == coalition.player:
            continue
        circle = ShapelyPoint(cp.position.x, cp.position.y).buffer(radius_m)
        if exclude_pt is not None and circle.intersects(exclude_pt):
            continue
        circles.append(circle)
    if not circles:
        return MultiPolygon([])
    return as_multipolygon(shapely.ops.unary_union(circles))


def _intersection_length(line: LineString, geom: BaseGeometry) -> float:
    if geom.is_empty:
        return 0.0
    if not line.intersects(geom):
        return 0.0
    return float(line.intersection(geom).length)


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
        inclusion = getattr(landmap, "inclusion_zones", None)
        if inclusion is not None and not inclusion.is_empty:
            score += 0.35 * _intersection_length(line, inclusion)

    return score
