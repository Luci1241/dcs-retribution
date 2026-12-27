import {
  DEFAULT_LAYER_VISIBILITY,
  LAYER_PRESETS,
  detectActivePreset,
} from "./layerPresets";

describe("layerPresets", () => {
  it("recognizes each preset cleanly and returns null after an individual override", () => {
    for (const preset of LAYER_PRESETS) {
      expect(detectActivePreset(preset.layers, preset.samFilter)).toBe(
        preset.id
      );
      const modified = {
        ...preset.layers,
        supplyRoutes: !preset.layers.supplyRoutes,
      };
      expect(detectActivePreset(modified, preset.samFilter)).toBeNull();
      expect(detectActivePreset(preset.layers, "high")).toBeNull();
    }
  });

  it("includes Strike, SEAD/IADS, and Clean Briefing presets", () => {
    const ids = LAYER_PRESETS.map((p) => p.id);
    expect(ids).toEqual(["strike", "sead_iads", "clean_briefing"]);

    const sead = LAYER_PRESETS.find((p) => p.id === "sead_iads")!;
    expect(sead.layers.enemySamThreat).toBe(true);
    expect(sead.layers.enemySamDetection).toBe(true);
    expect(sead.layers.enemyIads).toBe(true);
    expect(sead.layers.alliedIads).toBe(true);

    const clean = LAYER_PRESETS.find((p) => p.id === "clean_briefing")!;
    expect(clean.layers.selectedFlightPlan).toBe(true);
    expect(clean.layers.allBlueFlightPlans).toBe(false);
    expect(clean.layers.enemySamThreat).toBe(false);
    expect(clean.layers.frontLines).toBe(true);
    expect(DEFAULT_LAYER_VISIBILITY.controlPoints).toBe(true);
  });
});
