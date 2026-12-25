from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QVBoxLayout
from dcs.planes import F_16C_50

from game.ato.flight import Flight
from game.ato.flightmember import apply_default_player_laser_code
from game.ato.loadouts import Loadout
from pydcs_extensions.f16v_pobit import is_f16v_pobit_active
from qt_ui.models import PackageModel, GameModel
from qt_ui.windows.mission.flight.payload.QFlightPayloadTab import QFlightPayloadTab
from qt_ui.windows.mission.flight.settings.FlightPlanPropertiesGroup import (
    FlightPlanPropertiesGroup,
)
from qt_ui.windows.mission.flight.settings.QCommsEditor import QCommsEditor
from qt_ui.windows.mission.flight.settings.QCustomName import QFlightCustomName
from qt_ui.windows.mission.flight.settings.QFlightSlotEditor import QFlightSlotEditor
from qt_ui.windows.mission.flight.settings.QFlightStartType import QFlightStartType
from qt_ui.windows.mission.flight.settings.QFlightTypeTaskInfo import (
    QFlightTypeTaskInfo,
)
from qt_ui.windows.mission.flight.waypoints.QFlightWaypointList import (
    QFlightWaypointList,
)


class QGeneralFlightSettingsTab(QFrame):
    flight_size_changed = Signal()
    squadron_changed = Signal(Flight)

    def __init__(
        self,
        game: GameModel,
        package_model: PackageModel,
        flight: Flight,
        flight_wpt_list: QFlightWaypointList,
        payload_tab: QFlightPayloadTab,
    ):
        super().__init__()
        self.flight = flight
        self.payload_tab = payload_tab

        self.flight_slot_editor = QFlightSlotEditor(package_model, flight, game.game)
        self.flight_slot_editor.flight_resized.connect(self.flight_size_changed)
        self.flight_slot_editor.squadron_changed.connect(self.squadron_changed)
        for pc in self.flight_slot_editor.roster_editor.pilot_controls:
            pc.player_toggled.connect(self.on_player_toggle)
            pc.player_toggled.connect(
                self.flight_slot_editor.roster_editor.pilots_changed
            )

        start_type = QFlightStartType(
            package_model,
            flight,
        )

        roster = self.flight_slot_editor.roster_editor
        roster.pilots_changed.connect(start_type.on_pilot_selected)
        roster.pilots_changed.connect(self._reconcile_pobit_loadout)
        self.flight_slot_editor.flight_resized.connect(self._reconcile_pobit_loadout)

        widgets = [
            QFlightTypeTaskInfo(flight),
            QCommsEditor(flight, game),
            FlightPlanPropertiesGroup(
                game.game, package_model, flight, flight_wpt_list
            ),
            self.flight_slot_editor,
            start_type,
            QFlightCustomName(flight),
        ]
        layout = QGridLayout()
        row = 0
        for w in widgets:
            layout.addWidget(w, row, 0)
            row += 1

        vstretch = QVBoxLayout()
        vstretch.addStretch()
        layout.addLayout(vstretch, row, 0)
        self.setLayout(layout)

    def on_player_toggle(self) -> None:
        # When a flight member's player flag changes, reconcile their laser code
        # with the campaign default. AI -> player members get the configured
        # default applied (mirroring how new player flights are seeded). Player
        # -> AI members release any owned code back to the registry.
        coalition_game = self.flight.coalition.game
        for member in self.flight.iter_members():
            if not member.is_player and member.tgp_laser_code is not None:
                member.release_tgp_laser_code()
            elif member.is_player and member.tgp_laser_code is None:
                apply_default_player_laser_code(
                    member,
                    coalition_game.settings,
                    coalition_game.laser_code_registry,
                )
        self.payload_tab.property_editor.build_props(self.flight)
        self.payload_tab.own_laser_code_info.bind_to_selected_member()
        self.payload_tab.weapon_laser_code_selector.rebuild()

    def _reconcile_pobit_loadout(self, *_args: Any) -> None:
        if (
            self.flight.unit_type.dcs_unit_type is not F_16C_50
            or not is_f16v_pobit_active()
        ):
            return
        has_player = self.flight.client_count > 0
        target_default = Loadout.default_for(self.flight, for_player=has_player)
        opposite_default = Loadout.default_for(self.flight, for_player=not has_player)
        if target_default.name == opposite_default.name:
            return
        changed = False
        if self.flight.use_same_loadout_for_all_members:
            if self.flight.roster.members and any(
                not m.loadout.is_custom and m.loadout.name == opposite_default.name
                for m in self.flight.iter_members()
            ):
                self.flight.roster.members[0].loadout = target_default
                self.flight.roster.use_same_loadout_for_all_members()
                changed = True
        else:
            for member in self.flight.iter_members():
                if (
                    not member.loadout.is_custom
                    and member.loadout.name == opposite_default.name
                ):
                    member.loadout = target_default.clone()
                    changed = True
        if changed:
            self.payload_tab.rebind_to_selected_member()
