from dcs.point import MovingPoint
from dcs.task import RefuelingTaskAction, ControlledTask

from .pydcswaypointbuilder import PydcsWaypointBuilder


class RefuelPointBuilder(PydcsWaypointBuilder):
    def add_tasks(self, waypoint: MovingPoint) -> None:
        if not self.ai_despawn(waypoint, True):
            refuel = ControlledTask(RefuelingTaskAction())
            refuel.start_if_lua_predicate(self._get_start_lua_predicate(0.2))
            refuel.stop_if_lua_predicate(self._get_stop_lua_predicate(0.5))
            waypoint.add_task(refuel)
        return super().add_tasks(waypoint)

    def _get_start_lua_predicate(self, fuel_level: float) -> str:
        return f"""
            local grp = Group.getByName('{self.group.name}')
            if not grp then return false end
            local units = grp:getUnits()
            if not units then return false end
            for _, unitObject in pairs(units) do
                if unitObject and Unit.getFuel(unitObject) < {fuel_level} then
                    return true
                end
            end
            return false
            """

    def _get_stop_lua_predicate(self, fuel_level: float) -> str:
        return f"""
            local grp = Group.getByName('{self.group.name}')
            if not grp then return true end
            local units = grp:getUnits()
            if not units then return true end
            for _, unitObject in pairs(units) do
                if unitObject and Unit.getFuel(unitObject) < {fuel_level} then
                    return false
                end
            end
            return true
            """
