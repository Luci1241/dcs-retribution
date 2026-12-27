from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from shapely.geometry import LineString, Point as ShapelyPoint

from game import Game
from game.ato import Flight
from game.ato.flightplans.uizonedisplay import UiZoneDisplay
from game.server import GameContext
from game.server.flights.models import FlightJs
from game.server.leaflet import LeafletPoly, ShapelyUtil

router: APIRouter = APIRouter(prefix="/flights")


def _get_flight_or_404(game: Game, flight_id: UUID) -> Flight:
    try:
        return game.db.flights.get(flight_id)
    except KeyError as ex:
        raise HTTPException(
            status_code=404, detail=f"Flight {flight_id} not found"
        ) from ex


@router.get("/", operation_id="list_flights", response_model=list[FlightJs])
def list_flights(
    with_waypoints: bool = False, game: Game = Depends(GameContext.require)
) -> list[FlightJs]:
    return FlightJs.all_in_game(game, with_waypoints)


@router.get("/{flight_id}", operation_id="get_flight_by_id", response_model=FlightJs)
def get_flight(
    flight_id: UUID,
    with_waypoints: bool = False,
    game: Game = Depends(GameContext.require),
) -> FlightJs:
    flight = _get_flight_or_404(game, flight_id)
    return FlightJs.for_flight(flight, with_waypoints)


@router.get(
    "/{flight_id}/commit-boundary",
    operation_id="get_commit_boundary_for_flight",
    response_model=LeafletPoly,
)
def commit_boundary(
    flight_id: UUID, game: Game = Depends(GameContext.require)
) -> LeafletPoly:
    flight = _get_flight_or_404(game, flight_id)
    if not isinstance(flight.flight_plan, UiZoneDisplay):
        return []
    zone = flight.flight_plan.ui_zone()
    if len(zone.points) == 1:
        center = ShapelyPoint(zone.points[0].x, zone.points[0].y)
    else:
        center = LineString([ShapelyPoint(p.x, p.y) for p in zone.points])
    bubble = center.buffer(zone.radius.meters)
    return ShapelyUtil.poly_to_leaflet(bubble, game.theater)
