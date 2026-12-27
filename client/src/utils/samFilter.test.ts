import { Tgo } from "../api/liberationApi";
import {
  classifySamRing,
  formatSamRingSummary,
  matchesSamFilter,
  summarizeLiveUnits,
} from "./samFilter";

function makeTgo(overrides: Partial<Tgo>): Tgo {
  return {
    id: "tgo-1",
    name: "SAM SITE",
    control_point_name: "CP",
    category: "aa",
    blue: false,
    position: { lat: 26, lng: 56 },
    units: [],
    threat_ranges: [],
    detection_ranges: [],
    dead: false,
    sidc: "",
    mobile: false,
    ...overrides,
  };
}

describe("samFilter helpers", () => {
  it("classifies HDS Ultimate, CurrentHill, and Naval SAMs sensibly", () => {
    const s400 = makeTgo({
      name: "SA-21/S-400",
      task: ["LORAD", "AntiAir"],
      threat_ranges: [200 * 1852],
    });
    expect(classifySamRing(s400, 200 * 1852)).toBe("high");

    const patriotKat1 = makeTgo({
      name: "MIM-104 Patriot (KAT1)",
      task: ["LORAD", "AntiAir"],
      threat_ranges: [86 * 1852],
    });
    expect(classifySamRing(patriotKat1, 86 * 1852)).toBe("high");

    const bukM3 = makeTgo({
      name: "BUK M3",
      task: ["MERAD", "AntiAir"],
      threat_ranges: [30 * 1852],
    });
    expect(classifySamRing(bukM3, 30 * 1852)).toBe("medium");

    const pantsir = makeTgo({
      name: "Pantsir-SM SHORAD",
      task: ["SHORAD", "AntiAir"],
      threat_ranges: [8 * 1852],
    });
    expect(classifySamRing(pantsir, 8 * 1852)).toBe("low");

    const skyshield = makeTgo({
      name: "Skyshield C-RAM",
      task: ["AAA", "AntiAir"],
      threat_ranges: [2.5 * 1852],
    });
    expect(classifySamRing(skyshield, 2.5 * 1852)).toBe("low");

    const navalLong = makeTgo({
      name: "CH_F124",
      category: "ship",
      task: ["Navy", "Naval"],
      threat_ranges: [60 * 1852],
    });
    expect(classifySamRing(navalLong, 60 * 1852)).toBe("high");

    const navalMid = makeTgo({
      name: "Frigate",
      category: "ship",
      task: ["Navy", "Naval"],
      threat_ranges: [20 * 1852],
    });
    expect(classifySamRing(navalMid, 20 * 1852)).toBe("medium");

    const navalShort = makeTgo({
      name: "Corvette",
      category: "ship",
      task: ["Navy", "Naval"],
      threat_ranges: [5 * 1852],
    });
    expect(classifySamRing(navalShort, 5 * 1852)).toBe("low");
  });

  it("classifies inner point-defense rings on LORAD TGOs as low", () => {
    const loradWithPd = makeTgo({
      name: "SA-20B",
      task: ["LORAD", "AntiAir"],
      threat_ranges: [108 * 1852, 6 * 1852],
    });
    expect(classifySamRing(loradWithPd, 108 * 1852)).toBe("high");
    expect(classifySamRing(loradWithPd, 6 * 1852)).toBe("low");
  });

  it("filters out zero or negative radii even when filter is all", () => {
    const tgo = makeTgo({ task: ["LORAD", "AntiAir"], threat_ranges: [0] });
    expect(matchesSamFilter(tgo, 0, "all")).toBe(false);
    expect(matchesSamFilter(tgo, -100, "all")).toBe(false);
    expect(matchesSamFilter(tgo, 50 * 1852, "high")).toBe(true);
    expect(matchesSamFilter(tgo, 50 * 1852, "low")).toBe(false);
  });

  it("formats rich tooltips and strips unit ids and dead units", () => {
    const tgo = makeTgo({
      name: "HARAMBE",
      task: ["MERAD", "AntiAir"],
      units: [
        "0001 | SA-11 Buk SR",
        "0002 | SA-11 Buk LN",
        "0003 | SA-11 Buk LN",
        "0004 | SA-11 Buk LN [DEAD]",
      ],
    });
    expect(summarizeLiveUnits(tgo.units)).toBe(
      "1× SA-11 Buk SR, 2× SA-11 Buk LN"
    );
    const threatSummary = formatSamRingSummary(tgo, 27 * 1852, false);
    expect(threatSummary.header).toBe("HARAMBE — MERAD (27.0 nm)");
    expect(threatSummary.unitsSummary).toBe("1× SA-11 Buk SR, 2× SA-11 Buk LN");

    const detSummary = formatSamRingSummary(tgo, 54 * 1852, true);
    expect(detSummary.header).toBe("HARAMBE — MERAD Detection (54.0 nm)");
  });
});
