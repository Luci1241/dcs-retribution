import logging

from fastapi import APIRouter, Depends, HTTPException, status

from game import Game
from game.server import GameContext
from .models import MapZonesJs, ThreatZoneContainerJs, UnculledZoneJs

router: APIRouter = APIRouter(prefix="/map-zones")


@router.get("/terrain", operation_id="get_terrain_zones", response_model=MapZonesJs)
def get_terrain(game: Game = Depends(GameContext.require)) -> MapZonesJs:
    if game.theater.terrain.name == "Falklands":
        # The new high fidelity landmap is far too expensive to send to the UI.
        # Converting all the points from DCS X/Y to lat/lng and then serializing all
        # that data takes minutes and gigabytes (!!) of RAM.
        #
        # It's not clear how much the rest of Liberation is affected by the landmap
        # complexity yet. If the rest of the game is tolerable we will need to start
        # baking images of the landmap that can be used as an overlay in the UI rather
        # than drawing it from each point.
        logging.debug(
            "Not sending landmap to the UI for Falklands because it's too slow"
        )
        return MapZonesJs.empty()

    if game.theater.landmap is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    return MapZonesJs.from_game(game)


@router.get(
    "/unculled", operation_id="list_unculled_zones", response_model=list[UnculledZoneJs]
)
def get_unculled_zones(
    game: Game = Depends(GameContext.require),
) -> list[UnculledZoneJs]:
    return UnculledZoneJs.from_game(game)


@router.get(
    "/threats", operation_id="get_threat_zones", response_model=ThreatZoneContainerJs
)
def get_threat_zones(
    game: Game = Depends(GameContext.require),
) -> ThreatZoneContainerJs:
    return ThreatZoneContainerJs.for_game(game)
