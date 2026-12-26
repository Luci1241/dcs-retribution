from datetime import timedelta
from typing import Optional

from PySide6 import QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSlider, QHBoxLayout

from qt_ui.blocksignals import block_signals
from qt_ui.widgets.floatspinners import FloatSpinner


class FloatSpinSlider(QHBoxLayout):
    def __init__(
        self, minimum: float, maximum: float, initial: float, divisor: int
    ) -> None:
        super().__init__()

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(int(minimum * divisor))
        self.slider.setMaximum(int(maximum * divisor))
        self.slider.setValue(int(initial * divisor))
        self.spinner = FloatSpinner(divisor, minimum, maximum, initial)
        self.slider.valueChanged.connect(lambda x: self.spinner.setValue(x))
        self.spinner.valueChanged.connect(lambda x: self.slider.setValue(x))

        self.addWidget(self.slider)
        self.addWidget(self.spinner)

    def set_raw_value(self, raw_value: int) -> None:
        with block_signals(self.slider), block_signals(self.spinner):
            self.slider.setValue(raw_value)
            self.spinner.setValue(raw_value)

    @property
    def value(self) -> float:
        return self.spinner.real_value


class TimeInputs(QtWidgets.QHBoxLayout):
    def __init__(self, initial: timedelta, minimum: int, maximum: int) -> None:
        super().__init__()

        initial_minutes = int(initial.total_seconds() / 60)

        self.slider = QtWidgets.QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(minimum)
        self.slider.setMaximum(maximum)
        self.slider.setValue(initial_minutes)
        self.spinner = TimeSpinner(minimum, maximum, initial_minutes)
        self.slider.valueChanged.connect(lambda x: self.spinner.setValue(x))
        self.spinner.valueChanged.connect(lambda x: self.slider.setValue(x))

        self.addWidget(self.slider)
        self.addWidget(self.spinner)

    def set_raw_value(self, minutes: int) -> None:
        with block_signals(self.slider), block_signals(self.spinner):
            self.slider.setValue(minutes)
            self.spinner.setValue(minutes)

    @property
    def value(self) -> timedelta:
        return timedelta(minutes=self.spinner.value())


class TimeSpinner(QtWidgets.QSpinBox):
    def __init__(
        self,
        minimum: Optional[int] = None,
        maximum: Optional[int] = None,
        initial: Optional[int] = None,
    ) -> None:
        super().__init__()

        if minimum is not None:
            self.setMinimum(minimum)
        if maximum is not None:
            self.setMaximum(maximum)
        if initial is not None:
            self.setValue(initial)

    def textFromValue(self, val: int) -> str:
        return f"{val} minutes"


class CurrencySpinner(QtWidgets.QSpinBox):
    def __init__(
        self,
        minimum: Optional[int] = None,
        maximum: Optional[int] = None,
        initial: Optional[int] = None,
    ) -> None:
        super().__init__()

        if minimum is not None:
            self.setMinimum(minimum)
        if maximum is not None:
            self.setMaximum(maximum)
        if initial is not None:
            self.setValue(initial)

    def textFromValue(self, val: int) -> str:
        return f"${val}"
