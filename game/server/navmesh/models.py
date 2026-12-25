from __future__ import annotations

from typing import TYPE_CHECKING
from weakref import WeakKeyDictionary

from pydantic import BaseModel

from game.server.leaflet import LeafletPoly, ShapelyUtil

if TYPE_CHECKING:
    from game import Game
    from game.navmesh import NavMesh


_NAVMESH_CACHE: WeakKeyDictionary[NavMesh, NavMeshJs] = WeakKeyDictionary()


class NavMeshPolyJs(BaseModel):
    poly: LeafletPoly
    threatened: bool

    class Config:
        title = "NavMeshPoly"


class NavMeshJs(BaseModel):
    polys: list[NavMeshPolyJs]

    class Config:
        title = "NavMesh"

    @classmethod
    def empty(cls) -> NavMeshJs:
        return NavMeshJs(polys=[])

    @staticmethod
    def from_navmesh(navmesh: NavMesh, game: Game) -> NavMeshJs:
        cached = _NAVMESH_CACHE.get(navmesh)
        if cached is not None:
            return cached
        result = NavMeshJs(
            polys=[
                NavMeshPolyJs(
                    poly=ShapelyUtil.poly_to_leaflet(p.poly, game.theater),
                    threatened=p.threatened,
                )
                for p in navmesh.polys
            ]
        )
        _NAVMESH_CACHE[navmesh] = result
        return result


class NavMeshesJs(BaseModel):
    blue: NavMeshJs
    red: NavMeshJs

    class Config:
        title = "NavMeshes"

    @classmethod
    def empty(cls) -> NavMeshesJs:
        return NavMeshesJs(blue=NavMeshJs.empty(), red=NavMeshJs.empty())

    @staticmethod
    def from_game(game: Game) -> NavMeshesJs:
        return NavMeshesJs(
            blue=NavMeshJs.from_navmesh(game.blue.nav_mesh, game),
            red=NavMeshJs.from_navmesh(game.red.nav_mesh, game),
        )
