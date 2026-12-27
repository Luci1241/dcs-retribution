from typing import Dict, List

from PySide6.QtCore import Qt, QLocale
from PySide6.QtWidgets import (
    QCheckBox,
    QGridLayout,
    QGroupBox,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QDoubleSpinBox,
    QSpinBox,
)

from game.plugins import LuaPlugin, LuaPluginManager
from game.settings import Settings
from game.settings.ISettingsContainer import SettingsContainer
from qt_ui.blocksignals import block_signals


class PluginsBox(QGroupBox):
    def __init__(self) -> None:
        super().__init__("Plugins")

        layout = QGridLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 0)
        self.setLayout(layout)

        self.plugin_map: Dict[str, QCheckBox] = {}
        self._rows: list[tuple[str, list[QWidget]]] = []

        for row, plugin in enumerate(LuaPluginManager.plugins()):
            if not plugin.show_in_ui:
                continue

            row_widgets: list[QWidget] = []
            text_container = QWidget()
            text_layout = QVBoxLayout(text_container)
            text_layout.setContentsMargins(0, 2, 8, 4)
            text_layout.setSpacing(2)

            name_label = QLabel(f"<b>{plugin.name}</b>")
            name_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            text_layout.addWidget(name_label)

            search_parts = [plugin.name, plugin.identifier]
            if plugin.description:
                desc_label = QLabel(plugin.description)
                desc_label.setWordWrap(True)
                desc_label.setProperty("style", "text-sm")
                desc_label.setStyleSheet("color: #B7C0C6;")
                desc_label.setTextInteractionFlags(
                    Qt.TextInteractionFlag.TextSelectableByMouse
                )
                text_layout.addWidget(desc_label)
                name_label.setToolTip(plugin.description)
                search_parts.append(plugin.description)

            layout.addWidget(text_container, row, 0)
            row_widgets.append(text_container)

            checkbox = QCheckBox()
            checkbox.setChecked(plugin.get_value)
            if plugin.description:
                checkbox.setToolTip(plugin.description)
            checkbox.toggled.connect(plugin.set_value)
            layout.addWidget(
                checkbox,
                row,
                1,
                Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight,
            )
            row_widgets.append(checkbox)

            self.plugin_map[plugin.identifier] = checkbox
            self._rows.append((" ".join(search_parts).casefold(), row_widgets))

    def apply_filter(self, query: str) -> int:
        q = query.strip().casefold()
        matches = 0
        for text, widgets in self._rows:
            visible = (not q) or (q in text)
            for w in widgets:
                w.setVisible(visible)
            if visible:
                matches += 1
        return matches

    def update_from_settings(self, settings: Settings):
        for identifier, enabled in settings.plugins.items():
            if identifier in self.plugin_map:
                checkbox = self.plugin_map[identifier]
                with block_signals(checkbox):
                    checkbox.setChecked(enabled)


class PluginsPage(QWidget):
    def __init__(self, sc: SettingsContainer) -> None:
        super().__init__()

        self.sc = sc

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.plugins_box = PluginsBox()
        layout.addWidget(self.plugins_box)

        scroll.setWidget(content)
        outer_layout.addWidget(scroll)

    def apply_filter(self, query: str) -> int:
        q = query.strip().casefold()
        if q and ("lua" in q or "plugin" in q):
            self.plugins_box.apply_filter("")
            return max(1, len(self.plugins_box._rows))
        return self.plugins_box.apply_filter(q)

    def update_from_settings(self):
        self.plugins_box.update_from_settings(self.sc.settings)


class PluginOptionsBox(QGroupBox):
    def __init__(self, plugin: LuaPlugin) -> None:
        super().__init__(plugin.name)

        layout = QGridLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 0)
        self.setLayout(layout)

        self.widgets: Dict[str, QWidget] = {}
        self._plugin_header_text = (
            f"{plugin.name} {plugin.identifier} {plugin.description or ''}".casefold()
        )
        self._rows: list[tuple[str, list[QWidget]]] = []

        row = 0
        if plugin.description:
            description = QLabel(plugin.description)
            description.setWordWrap(True)
            font = description.font()
            font.setItalic(True)
            description.setFont(font)
            description.setStyleSheet("color: #B7C0C6;")
            description.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            layout.addWidget(description, row, 0, 1, 2)
            row += 1

        for option in plugin.options:
            label = QLabel(option.name)
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            layout.addWidget(label, row, 0)

            val = option.get_value
            control: QWidget
            if type(val) == bool:
                checkbox = QCheckBox()
                checkbox.setChecked(val)
                checkbox.toggled.connect(option.set_value)
                layout.addWidget(checkbox, row, 1, Qt.AlignmentFlag.AlignRight)
                self.widgets[option.identifier] = checkbox
                control = checkbox
            elif type(val) == float or type(val) == int:
                if type(val) == float:
                    spinbox = QDoubleSpinBox()
                    spinbox.setSingleStep(0.01)
                    spinbox.setLocale(QLocale.Language.English)
                else:
                    spinbox = QSpinBox()
                spinbox.setMinimum(option.min)
                spinbox.setMaximum(option.max)
                spinbox.setValue(val)
                spinbox.valueChanged.connect(option.set_value)
                layout.addWidget(spinbox, row, 1, Qt.AlignmentFlag.AlignRight)
                self.widgets[option.identifier] = spinbox
                control = spinbox
            else:
                row += 1
                continue

            opt_text = f"{option.name} {option.identifier}".casefold()
            self._rows.append((opt_text, [label, control]))
            row += 1

    def apply_filter(self, query: str) -> int:
        q = query.strip().casefold()
        if not q or q in self._plugin_header_text:
            for _, widgets in self._rows:
                for w in widgets:
                    w.setVisible(True)
            self.setVisible(True)
            return len(self._rows) if self._rows else 1

        matches = 0
        for opt_text, widgets in self._rows:
            visible = q in opt_text
            for w in widgets:
                w.setVisible(visible)
            if visible:
                matches += 1
        self.setVisible(matches > 0)
        return matches

    def update_from_settings(self, settings: Settings) -> None:
        for identifier in self.widgets:
            value = settings.plugin_option(identifier)
            w = self.widgets[identifier]
            if isinstance(w, QCheckBox):
                with block_signals(w):
                    w.setChecked(value)
            elif isinstance(w, QDoubleSpinBox) or isinstance(w, QSpinBox):
                with block_signals(w):
                    w.setValue(value)


class PluginOptionsPage(QWidget):
    def __init__(self, sc: SettingsContainer) -> None:
        super().__init__()

        self.sc = sc

        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setLayout(layout)

        self.pobs: List[PluginOptionsBox] = []

        for plugin in LuaPluginManager.plugins():
            if plugin.options:
                pob = PluginOptionsBox(plugin)
                layout.addWidget(pob)
                self.pobs.append(pob)

    def apply_filter(self, query: str) -> int:
        return sum(pob.apply_filter(query) for pob in self.pobs)

    def update_from_settings(self):
        for pob in self.pobs:
            pob.update_from_settings(self.sc.settings)
