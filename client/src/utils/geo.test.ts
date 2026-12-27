import {
  computeFlightTotalNm,
  formatBearing,
  formatDurationMinutes,
  formatLatLonDdm,
  formatLegLabel,
  latLonToMgrs,
  legDistanceNmAndBearing,
  metersToNm,
  midpointLatLng,
  pointToSegmentDistancePx,
} from "./geo";

describe("geo helpers", () => {
  it("converts meters to nautical miles using 1852 m/nm", () => {
    expect(metersToNm(1852)).toBeCloseTo(1, 6);
    expect(metersToNm(18520)).toBeCloseTo(10, 6);
  });

  it("returns zero and null bearing for near-identical points", () => {
    const result = legDistanceNmAndBearing(
      { lat: 26.0, lng: 56.0 },
      { lat: 26.0, lng: 56.0 }
    );
    expect(result).toEqual({ distanceNm: 0, bearingDeg: null });
  });

  it("computes cardinal bearings and formats with 3 digits", () => {
    const north = legDistanceNmAndBearing(
      { lat: 25.0, lng: 55.0 },
      { lat: 26.0, lng: 55.0 }
    );
    expect(north.distanceNm).toBeCloseTo(60, 0);
    expect(north.bearingDeg).toBe(0);
    expect(formatBearing(north.bearingDeg)).toBe("000°");
    expect(formatBearing(359.6)).toBe("000°");
    expect(formatBearing(90)).toBe("090°");
    expect(formatBearing(null)).toBe("—");
  });

  it("formats leg labels and midpoints", () => {
    expect(formatLegLabel(12.34, 45)).toBe("12.3 nm / 045°");
    expect(formatLegLabel(5.0, null)).toBe("5.0 nm");
    expect(midpointLatLng({ lat: 24, lng: 54 }, { lat: 26, lng: 56 })).toEqual({
      lat: 25,
      lng: 55,
    });
  });

  it("computes total flight NM preferring backend leg_distance_nm", () => {
    const total = computeFlightTotalNm([
      {
        name: "TAKEOFF",
        position: { lat: 25, lng: 55 },
        altitude_ft: 0,
        altitude_reference: "RADIO",
        is_movable: false,
        should_mark: false,
        include_in_path: true,
        timing: "",
      },
      {
        name: "BULLSEYE",
        position: { lat: 30, lng: 60 },
        altitude_ft: 0,
        altitude_reference: "MSL",
        is_movable: false,
        should_mark: false,
        include_in_path: false,
        timing: "",
      },
      {
        name: "NAV1",
        position: { lat: 26, lng: 55 },
        altitude_ft: 20000,
        altitude_reference: "MSL",
        is_movable: true,
        should_mark: true,
        include_in_path: true,
        timing: "",
        leg_distance_nm: 42.5,
        leg_bearing_deg: 0,
      },
    ]);
    expect(total).toBeCloseTo(42.5, 5);
    expect(computeFlightTotalNm(null)).toBe(0);
    expect(computeFlightTotalNm([])).toBe(0);
  });

  it("formats durations cleanly", () => {
    expect(formatDurationMinutes(85)).toBe("1h 25m");
    expect(formatDurationMinutes(45)).toBe("45m");
    expect(formatDurationMinutes(60)).toBe("1h 00m");
    expect(formatDurationMinutes(null)).toBe("—");
    expect(formatDurationMinutes(-5)).toBe("—");
  });

  it("formats aviation DDM with 60-minute carry-over", () => {
    expect(formatLatLonDdm(26.20575, 56.14835)).toBe(
      "N 26° 12.345'  E 056° 08.901'"
    );
    expect(formatLatLonDdm(-33.999999, -118.0)).toBe(
      "S 34° 00.000'  W 118° 00.000'"
    );
    expect(formatLatLonDdm(Number.NaN, 56.0)).toBe("N/A");
  });

  it("converts WGS-84 lat/lon to MGRS matching Python coords.py", () => {
    expect(latLonToMgrs(26.20575, 56.14835)).toMatch(/^40R /);
    // Norway exception (zone 32 instead of 31)
    expect(latLonToMgrs(60.0, 4.0)).toMatch(/^32V /);
    // Svalbard exception (zone 31)
    expect(latLonToMgrs(78.0, 5.0)).toMatch(/^31X /);
    // Polar and NaN guards
    expect(latLonToMgrs(85.0, 0.0)).toBe("N/A (Polar)");
    expect(latLonToMgrs(-81.0, 0.0)).toBe("N/A (Polar)");
    expect(latLonToMgrs(Number.NaN, 0.0)).toBe("N/A");
  });

  it("computes point-to-segment distance in pixels", () => {
    expect(
      pointToSegmentDistancePx({ x: 5, y: 3 }, { x: 0, y: 0 }, { x: 10, y: 0 })
    ).toBeCloseTo(3, 6);
    expect(
      pointToSegmentDistancePx({ x: -4, y: 3 }, { x: 0, y: 0 }, { x: 10, y: 0 })
    ).toBeCloseTo(5, 6);
  });
});
