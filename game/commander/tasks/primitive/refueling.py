from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, TYPE_CHECKING

from game.ato.flighttype import FlightType
from game.commander.tasks.packageplanningtask import PackagePlanningTask
from game.commander.theaterstate import TheaterState
from game.theater import MissionTarget

if TYPE_CHECKING:
    from game.dcs.aircrafttype import AircraftType


@dataclass
class PlanRefueling(PackagePlanningTask[MissionTarget]):
    preferred_type: Optional[AircraftType] = None

    def preconditions_met(self, state: TheaterState) -> bool:
        if (
            state.context.coalition.player.is_blue
            and not state.context.settings.auto_ato_behavior_tankers
        ):
            return False
        if self.target not in state.refueling_targets:
            return False
        if self.preferred_type is not None:
            remaining = state.refueling_types.get(self.target, [])
            if all(ac.variant_id != self.preferred_type.variant_id for ac in remaining):
                return False
        if not super().preconditions_met(state):
            return False
        return True

    def apply_effects(self, state: TheaterState) -> None:
        if self.preferred_type is not None and self.target in state.refueling_types:
            remaining = [
                ac
                for ac in state.refueling_types[self.target]
                if ac.variant_id != self.preferred_type.variant_id
            ]
            state.refueling_types[self.target] = remaining
            if not remaining and self.target in state.refueling_targets:
                state.refueling_targets.remove(self.target)
        elif self.target in state.refueling_targets:
            state.refueling_targets.remove(self.target)
        super().apply_effects(state)

    def propose_flights(self) -> None:
        self.propose_flight(FlightType.REFUELING, 1, preferred_type=self.preferred_type)
        self.propose_flight(FlightType.ESCORT, 2)
