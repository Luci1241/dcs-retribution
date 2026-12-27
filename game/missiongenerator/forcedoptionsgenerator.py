from __future__ import annotations

from typing import TYPE_CHECKING, Any

import dcs.lua
from dcs.forcedoptions import ForcedOptions
from dcs.mission import Mission

from game.persistency import forced_options_path

if TYPE_CHECKING:
    from game.game import Game


class ForcedOptionsGenerator:
    def __init__(self, mission: Mission, game: Game) -> None:
        self.mission = mission
        self.game = game

    def _set_options_view(self) -> None:
        value = self.game.settings.map_coalition_visibility
        self.mission.forced_options.options_view = value

    def _set_external_views(self) -> None:
        value = getattr(self.game.settings, "external_views_allowed", None)
        if value is not None:
            self.mission.forced_options.external_views = value

    def _set_easy_communication(self) -> None:
        value = getattr(self.game.settings, "easy_communication", None)
        if value is not None:
            self.mission.forced_options.easy_communication = value

    def _set_labels(self) -> None:
        label_map = {
            "Full": ForcedOptions.Labels.Full,
            "Abbreviated": ForcedOptions.Labels.Abbreviate,
            "Dot Only": ForcedOptions.Labels.DotOnly,
            "Neutral Dot": ForcedOptions.Labels.NeutralDot,
            "Off": ForcedOptions.Labels.None_,
        }
        if (label_opt := label_map.get(self.game.settings.labels)) is not None:
            self.mission.forced_options.labels = label_opt

    def _set_unrestricted_satnav(self) -> None:
        blue = self.game.blue.faction
        red = self.game.red.faction
        if blue.unrestricted_satnav or red.unrestricted_satnav:
            self.mission.forced_options.unrestricted_satnav = True

    def _set_battle_damage_assessment(self) -> None:
        value = getattr(self.game.settings, "battle_damage_assessment", None)
        if value is not None:
            self.mission.forced_options.battle_damage_assessment = value

    def _set_immortal(self) -> None:
        value = getattr(self.game.settings, "immortal", None)
        if value is not None:
            self.mission.forced_options.immortal = value

    def _set_unlimited_fuel(self) -> None:
        value = getattr(self.game.settings, "unlimited_fuel", None)
        if value is not None:
            self.mission.forced_options.fuel = value

    def _set_unlimited_weapons(self) -> None:
        value = getattr(self.game.settings, "unlimited_weapons", None)
        if value is not None:
            self.mission.forced_options.weapons = value

    def _set_supercarrier_deck_crew(self) -> None:
        value = self.game.settings.supercarrier_deck_crew
        self.mission.forced_options.supercarrier_deck_crew = value

    @staticmethod
    def load_forced_options() -> dict[str, Any]:
        result = {}
        if forced_options_path().exists():
            with open(forced_options_path(), "r+", encoding="utf-8") as f:
                content = f.read()
                result = dcs.lua.loads(content).get("forcedOptions", {})
        return result

    def generate(self) -> None:
        self.mission.forced_options.load_from_dict(self.load_forced_options())
        self._set_options_view()
        self._set_external_views()
        self._set_easy_communication()
        self._set_labels()
        self._set_unrestricted_satnav()
        self._set_battle_damage_assessment()
        self._set_immortal()
        self._set_unlimited_fuel()
        self._set_unlimited_weapons()
        self._set_supercarrier_deck_crew()
