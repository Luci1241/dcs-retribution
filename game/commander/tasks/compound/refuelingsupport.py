from collections.abc import Iterator

from game.commander.tasks.primitive.refueling import PlanRefueling
from game.commander.theaterstate import TheaterState
from game.htn import CompoundTask, Method


class PlanRefuelingSupport(CompoundTask[TheaterState]):
    def each_valid_method(self, state: TheaterState) -> Iterator[Method[TheaterState]]:
        for target in state.refueling_targets:
            tanker_types = state.refueling_types.get(target)
            if tanker_types:
                for tanker_type in list(tanker_types):
                    yield [PlanRefueling(target, preferred_type=tanker_type)]
            else:
                yield [PlanRefueling(target)]
