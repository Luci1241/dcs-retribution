from __future__ import annotations

import re
from typing import Any, Optional, Sequence, TYPE_CHECKING, Union

from dcs.task import Modulation

from game.radio.radios import RadioFrequency

if TYPE_CHECKING:
    from game.dcs.aircrafttype import AircraftType

_FREQ_STR_RE = re.compile(
    r"^\s*(\d+(?:\.\d+)?)\s*(?:(MHz|kHz)\s*)?(AM|FM)?\s*$", re.IGNORECASE
)


def aircraft_has_radio_panel(aircraft: AircraftType) -> bool:
    """Return True iff pydcs declares configurable radio preset panels for this aircraft."""
    panel = getattr(aircraft.dcs_unit_type, "panel_radio", None)
    return isinstance(panel, dict) and len(panel) > 0


def aircraft_radio_panels(aircraft: AircraftType) -> dict[int, int]:
    """Return mapping of ``radio_id -> channel_count`` from pydcs ``panel_radio``."""
    panel = getattr(aircraft.dcs_unit_type, "panel_radio", None)
    if not isinstance(panel, dict):
        return {}
    result: dict[int, int] = {}
    for radio_id, cfg in sorted(panel.items()):
        if isinstance(radio_id, int) and isinstance(cfg, dict):
            channels = cfg.get("channels")
            if isinstance(channels, dict) and channels:
                result[radio_id] = len(channels)
    return result


def aircraft_fm_radio_id(aircraft: AircraftType) -> Optional[int]:
    """Return the first VHF FM radio index (30-88 MHz) in pydcs ``panel_radio``, if any."""
    panel = getattr(aircraft.dcs_unit_type, "panel_radio", None)
    if not isinstance(panel, dict):
        return None
    for radio_id, cfg in sorted(panel.items()):
        if not isinstance(radio_id, int) or not isinstance(cfg, dict):
            continue
        channels = cfg.get("channels")
        if not isinstance(channels, dict) or not channels:
            continue
        sample_freqs = [
            float(v) for v in channels.values() if isinstance(v, (int, float))
        ]
        if sample_freqs and all(29.0 <= f <= 88.5 for f in sample_freqs):
            return radio_id
    return None


def is_vhf_fm_frequency(freq: RadioFrequency) -> bool:
    """Return True if a frequency uses FM modulation or lies in the 30-88 MHz VHF FM band."""
    return freq.modulation is Modulation.FM or (30.0 <= freq.mhz < 88.0)


def parse_preset_frequency(
    raw: Any, *, default_mod: Optional[Modulation] = None
) -> RadioFrequency:
    """Parse a float/int MHz value or ``'30.5 MHz FM'`` string into a RadioFrequency."""
    if isinstance(raw, RadioFrequency):
        return raw
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        mhz_val = float(raw)
        hz = round(mhz_val * 1_000_000)
        if hz % 10:
            hz = hz + 10 - (hz % 10)
        mod = (
            default_mod
            if default_mod is not None
            else (Modulation.FM if 30.0 <= mhz_val < 88.0 else Modulation.AM)
        )
        return RadioFrequency(hz, modulation=mod)
    if isinstance(raw, str):
        m = _FREQ_STR_RE.match(raw)
        if m is None:
            raise ValueError(f"Could not parse radio preset frequency: {raw!r}")
        val = float(m.group(1))
        unit = (m.group(2) or "MHz").lower()
        mod_str = m.group(3)
        hz = round(val * (1_000_000 if unit == "mhz" else 1_000))
        if hz % 10:
            hz = hz + 10 - (hz % 10)
        mhz_val = hz / 1_000_000
        if mod_str is not None:
            mod = Modulation.FM if mod_str.upper() == "FM" else Modulation.AM
        elif default_mod is not None:
            mod = default_mod
        else:
            mod = Modulation.FM if 30.0 <= mhz_val < 88.0 else Modulation.AM
        return RadioFrequency(hz, modulation=mod)
    raise ValueError(f"Unsupported radio preset frequency type: {type(raw).__name__}")


def resolve_preset_radio_id(
    radio_key: Union[str, int],
    freqs: Sequence[RadioFrequency],
    aircraft: AircraftType,
    *,
    intra_radio_index: Optional[int],
    inter_radio_index: Optional[int],
) -> Optional[int]:
    """Resolve a preset radio key (``'intra_flight'``, ``'inter_flight'``, or int) to a valid panel radio ID."""
    panels = aircraft_radio_panels(aircraft)
    if not panels:
        return None

    radio_id: Optional[int] = None
    if isinstance(radio_key, int):
        radio_id = radio_key
    elif isinstance(radio_key, str) and radio_key.isdigit():
        radio_id = int(radio_key)
    elif radio_key == "intra_flight":
        if freqs and any(is_vhf_fm_frequency(f) for f in freqs):
            fm_id = aircraft_fm_radio_id(aircraft)
            radio_id = fm_id if fm_id is not None else intra_radio_index
        else:
            radio_id = intra_radio_index
    elif radio_key == "inter_flight":
        radio_id = inter_radio_index

    if radio_id is None or radio_id not in panels:
        return None
    return radio_id


def format_preset_channel_label(
    aircraft: AircraftType, radio_id: int, channel_id: int
) -> str:
    """Format a human-readable channel label (e.g. ``FM1 Ch 1``) using the aircraft's namer."""
    try:
        return aircraft.channel_namer.channel_name(radio_id, channel_id)
    except Exception:
        return f"Radio {radio_id} Ch {channel_id}"
