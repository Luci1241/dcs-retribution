import { RootState } from "../app/store";
import { gameLoaded, gameUnloaded } from "./actions";
import { PayloadAction, createSlice } from "@reduxjs/toolkit";
import { MapZones } from "./_liberationApi";

interface MapZonesState {
  mapZones: MapZones;
  loaded?: boolean;
}

const initialState: MapZonesState = {
  mapZones: { inclusion: [], exclusion: [], sea: [] },
  loaded: false,
};

const mapZonesSlice = createSlice({
  name: "map",
  initialState: initialState,
  reducers: {
    setMapZones: (state, action: PayloadAction<MapZones>) => {
      state.mapZones = action.payload;
      state.loaded = true;
    },
  },
  extraReducers: (builder) => {
    builder.addCase(gameLoaded, (state, action) => {
      if (action.payload != null) {
        const mz = action.payload.map_zones;
        state.mapZones = mz;
        state.loaded =
          mz.inclusion.length > 0 ||
          mz.exclusion.length > 0 ||
          mz.sea.length > 0;
      }
    });
    builder.addCase(gameUnloaded, (state) => {
      state.mapZones = initialState.mapZones;
      state.loaded = false;
    });
  },
});

export const { setMapZones } = mapZonesSlice.actions;

export const selectMapZones = (state: RootState) => state.mapZones;

export default mapZonesSlice.reducer;
