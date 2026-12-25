import { RootState } from "../app/store";
import { gameLoaded, gameUnloaded } from "./actions";
import { ThreatZoneContainer, ThreatZones } from "./liberationApi";
import { PayloadAction, createSlice } from "@reduxjs/toolkit";

interface ThreatZonesState {
  zones: ThreatZoneContainer;
  loaded?: boolean;
}

const initialState: ThreatZonesState = {
  loaded: false,
  zones: {
    blue: {
      full: [],
      aircraft: [],
      air_defenses: [],
      radar_sams: [],
    },
    red: {
      full: [],
      aircraft: [],
      air_defenses: [],
      radar_sams: [],
    },
  },
};

export interface IThreatZoneUpdate {
  blue: boolean;
  zones: ThreatZones;
}

export const threatZonesSlice = createSlice({
  name: "threatZonesState",
  initialState,
  reducers: {
    setThreatZones: (state, action: PayloadAction<ThreatZoneContainer>) => {
      state.zones = action.payload;
      state.loaded = true;
    },
    updated: (state, action: PayloadAction<IThreatZoneUpdate[]>) => {
      for (const [blue, zones] of Object.entries(action.payload)) {
        const data = {blue: (blue === "true"), zones: zones} as unknown as IThreatZoneUpdate
        if (data.blue) {
          state.zones.blue = data.zones;
        } else {
          state.zones.red = data.zones;
        }
      }
    },
  },
  extraReducers: (builder) => {
    builder.addCase(gameLoaded, (state, action) => {
      const z = action.payload.threat_zones;
      state.zones = z;
      state.loaded =
        z.blue.full.length > 0 ||
        z.red.full.length > 0 ||
        z.blue.aircraft.length > 0 ||
        z.red.aircraft.length > 0;
    });
    builder.addCase(gameUnloaded, (state) => {
      state.zones = initialState.zones;
      state.loaded = false;
    });
  },
});

export const { updated: threatZonesUpdated, setThreatZones } = threatZonesSlice.actions;

export const selectThreatZones = (state: RootState) => state.threatZones;

export default threatZonesSlice.reducer;
