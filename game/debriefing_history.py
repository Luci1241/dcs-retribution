from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from game.theater import Player


@dataclass(frozen=True)
class TurnLossSummary:
    """Pickle-safe loss and capture totals for one coalition in a single turn."""

    country_name: str
    aircraft_losses: int = 0
    front_line_losses: int = 0
    motorpool_losses: int = 0
    convoy_losses: int = 0
    cargo_ship_losses: int = 0
    airlift_losses: int = 0
    ground_object_losses: int = 0
    scenery_losses: int = 0
    bases_captured: int = 0
    runways_destroyed: int = 0

    @property
    def total_losses(self) -> int:
        return (
            self.aircraft_losses
            + self.front_line_losses
            + self.motorpool_losses
            + self.convoy_losses
            + self.cargo_ship_losses
            + self.airlift_losses
            + self.ground_object_losses
            + self.scenery_losses
        )

    def rows(self) -> list[tuple[str, int]]:
        return [
            ("Aircraft", self.aircraft_losses),
            ("Front-line units", self.front_line_losses),
            ("Motorpool units", self.motorpool_losses),
            ("Convoy units", self.convoy_losses),
            ("Cargo ships", self.cargo_ship_losses),
            ("Airlift cargo", self.airlift_losses),
            ("Ground objects", self.ground_object_losses),
            ("Scenery objects", self.scenery_losses),
            ("Bases captured", self.bases_captured),
            ("Runways damaged", self.runways_destroyed),
        ]


@dataclass(frozen=True)
class TurnDebriefRecord:
    """Immutable, pickle-safe summary of one completed campaign turn."""

    turn: int
    date_iso: str
    mission_ended: bool
    blue: TurnLossSummary
    red: TurnLossSummary
    squadron_sorties: dict[str, int] = field(default_factory=dict)
    squadron_losses: dict[str, int] = field(default_factory=dict)

    @classmethod
    def from_debriefing(cls, debriefing: Any) -> TurnDebriefRecord:
        blue_counts = debriefing.loss_counts(Player.BLUE)
        red_counts = debriefing.loss_counts(Player.RED)

        blue = TurnLossSummary(
            country_name=debriefing.player_country,
            aircraft_losses=blue_counts.aircraft,
            front_line_losses=blue_counts.front_line,
            motorpool_losses=blue_counts.motorpool,
            convoy_losses=blue_counts.convoy,
            cargo_ship_losses=blue_counts.cargo_ships,
            airlift_losses=blue_counts.airlift_cargo,
            ground_object_losses=blue_counts.ground_objects,
            scenery_losses=blue_counts.scenery,
            bases_captured=blue_counts.bases_captured,
            runways_destroyed=blue_counts.runways_destroyed,
        )
        red = TurnLossSummary(
            country_name=debriefing.enemy_country,
            aircraft_losses=red_counts.aircraft,
            front_line_losses=red_counts.front_line,
            motorpool_losses=red_counts.motorpool,
            convoy_losses=red_counts.convoy,
            cargo_ship_losses=red_counts.cargo_ships,
            airlift_losses=red_counts.airlift_cargo,
            ground_object_losses=red_counts.ground_objects,
            scenery_losses=red_counts.scenery,
            bases_captured=red_counts.bases_captured,
            runways_destroyed=red_counts.runways_destroyed,
        )

        squadron_sorties: dict[str, int] = {}
        for coalition in debriefing.game.coalitions:
            for package in coalition.ato.packages:
                for flight in package.flights:
                    key = str(flight.squadron)
                    squadron_sorties[key] = squadron_sorties.get(key, 0) + flight.count

        squadron_losses: dict[str, int] = {}
        for loss in debriefing.air_losses.losses:
            key = str(loss.flight.squadron)
            squadron_losses[key] = squadron_losses.get(key, 0) + 1
        qra_snapshot = getattr(debriefing, "qra_losses_by_squadron", None)
        if qra_snapshot is not None:
            for squadron, qra_loss in qra_snapshot.values():
                if qra_loss > 0:
                    key = str(squadron)
                    squadron_losses[key] = squadron_losses.get(key, 0) + qra_loss

        game_date = getattr(debriefing.game, "date", None)
        date_iso = game_date.isoformat() if game_date is not None else ""

        return cls(
            turn=int(getattr(debriefing.game, "turn", 0)),
            date_iso=date_iso,
            mission_ended=bool(debriefing.state_data.mission_ended),
            blue=blue,
            red=red,
            squadron_sorties=squadron_sorties,
            squadron_losses=squadron_losses,
        )
