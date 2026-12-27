from __future__ import annotations

import math
from typing import Optional

from dcs.mapping import Point

from game.utils import meters

# WGS-84 ellipsoid constants
_WGS84_A = 6378137.0
_WGS84_F = 1.0 / 298.257223563
_WGS84_E2 = _WGS84_F * (2.0 - _WGS84_F)
_WGS84_EP2 = _WGS84_E2 / (1.0 - _WGS84_E2)
_UTM_K0 = 0.9996

_LAT_BANDS = "CDEFGHJKLMNPQRSTUVWX"
_COL_SETS = ("ABCDEFGH", "JKLMNPQR", "STUVWXYZ")
_ROW_ODD = "ABCDEFGHJKLMNPQRSTUV"
_ROW_EVEN = "FGHJKLMNPQRSTUVABCDE"


def leg_distance_nm_and_bearing(
    prev_pos: Point, curr_pos: Point
) -> tuple[float, Optional[int]]:
    """Return (distance_nm, bearing_deg) between two DCS points.

    Zero-length legs (< 0.01 nm) return ``(0.0, None)`` to avoid bogus headings.
    """
    dist_nm = float(meters(prev_pos.distance_to_point(curr_pos)).nautical_miles)
    if dist_nm < 0.01:
        return 0.0, None
    hdg = prev_pos.heading_between_point(curr_pos)
    return dist_nm, round(hdg) % 360


def format_latlon_ddm(lat: float, lon: float) -> str:
    """Format latitude/longitude as aviation DDM: ``N 26° 12.345'  E 056° 08.901'``."""

    def _split(value: float, pos_hemi: str, neg_hemi: str, deg_width: int) -> str:
        hemi = pos_hemi if value >= 0 else neg_hemi
        abs_val = abs(value)
        deg = int(abs_val)
        minutes = (abs_val - deg) * 60.0
        # Handle rounding carry-over (e.g. 59.9999' -> next degree 00.000')
        if round(minutes, 3) >= 60.0:
            deg += 1
            minutes = 0.0
        return f"{hemi} {deg:0{deg_width}d}° {minutes:06.3f}'"

    return f"{_split(lat, 'N', 'S', 2)}  {_split(lon, 'E', 'W', 3)}"


def _utm_zone(lat: float, lon: float) -> int:
    lon_norm = ((lon + 180.0) % 360.0) - 180.0
    zone = int((lon_norm + 180.0) // 6.0) + 1
    zone = max(1, min(60, zone))
    # Norway exception
    if 56.0 <= lat < 64.0 and 3.0 <= lon_norm < 12.0:
        return 32
    # Svalbard exceptions
    if 72.0 <= lat < 84.0:
        if 0.0 <= lon_norm < 9.0:
            return 31
        if 9.0 <= lon_norm < 21.0:
            return 33
        if 21.0 <= lon_norm < 33.0:
            return 35
        if 33.0 <= lon_norm < 42.0:
            return 37
    return zone


def _lat_band(lat: float) -> str:
    idx = int((lat + 80.0) // 8.0)
    idx = max(0, min(len(_LAT_BANDS) - 1, idx))
    return _LAT_BANDS[idx]


def latlon_to_mgrs(lat: float, lon: float, precision: int = 5) -> str:
    """Convert WGS-84 (lat, lon) in degrees to an MGRS grid string.

    Returns ``"N/A (Polar)"`` outside [-80°, +84°] latitude.
    """
    if math.isnan(lat) or math.isnan(lon):
        return "N/A"
    if lat < -80.0 or lat > 84.0:
        return "N/A (Polar)"

    precision = max(1, min(5, precision))
    lon_norm = ((lon + 180.0) % 360.0) - 180.0
    zone = _utm_zone(lat, lon_norm)
    band = _lat_band(lat)

    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon_norm)
    lon0_rad = math.radians((zone - 1) * 6 - 180 + 3)

    sin_lat = math.sin(lat_rad)
    cos_lat = math.cos(lat_rad)
    tan_lat = math.tan(lat_rad)

    n = _WGS84_A / math.sqrt(1.0 - _WGS84_E2 * sin_lat * sin_lat)
    t = tan_lat * tan_lat
    c = _WGS84_EP2 * cos_lat * cos_lat
    a_val = cos_lat * (lon_rad - lon0_rad)

    e2 = _WGS84_E2
    e4 = e2 * e2
    e6 = e4 * e2
    m = _WGS84_A * (
        (1.0 - e2 / 4.0 - 3.0 * e4 / 64.0 - 5.0 * e6 / 256.0) * lat_rad
        - (3.0 * e2 / 8.0 + 3.0 * e4 / 32.0 + 45.0 * e6 / 1024.0)
        * math.sin(2.0 * lat_rad)
        + (15.0 * e4 / 256.0 + 45.0 * e6 / 1024.0) * math.sin(4.0 * lat_rad)
        - (35.0 * e6 / 3072.0) * math.sin(6.0 * lat_rad)
    )

    easting = (
        _UTM_K0
        * n
        * (
            a_val
            + (1.0 - t + c) * a_val**3 / 6.0
            + (5.0 - 18.0 * t + t * t + 72.0 * c - 58.0 * _WGS84_EP2) * a_val**5 / 120.0
        )
        + 500000.0
    )
    northing = _UTM_K0 * (
        m
        + n
        * tan_lat
        * (
            a_val * a_val / 2.0
            + (5.0 - t + 9.0 * c + 4.0 * c * c) * a_val**4 / 24.0
            + (61.0 - 58.0 * t + t * t + 600.0 * c - 330.0 * _WGS84_EP2)
            * a_val**6
            / 720.0
        )
    )
    if lat < 0.0:
        northing += 10000000.0

    set_idx = (zone - 1) % 3
    col_num = int(easting // 100000.0) - 1
    col_num = max(0, min(7, col_num))
    col_letter = _COL_SETS[set_idx][col_num]

    row_letters = _ROW_ODD if (zone % 2 == 1) else _ROW_EVEN
    row_num = int((northing // 100000.0) % 20)
    row_letter = row_letters[row_num]

    scale = 10 ** (5 - precision)
    e_rem = int((easting % 100000.0) // scale)
    n_rem = int((northing % 100000.0) // scale)
    return f"{zone:02d}{band} {col_letter}{row_letter} {e_rem:0{precision}d} {n_rem:0{precision}d}"


def format_point_coordinates(pos: Point) -> tuple[str, str]:
    """Return ``(ddm_text, mgrs_text)`` for a DCS ``Point`` safely."""
    try:
        ll = pos.latlng()
        return format_latlon_ddm(ll.lat, ll.lng), latlon_to_mgrs(ll.lat, ll.lng)
    except (AttributeError, ValueError, RuntimeError, TypeError):
        return "N/A", "N/A"
