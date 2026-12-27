import { selectMapCenter, setHighlightEmitters } from "../../api/mapSlice";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import {
  BasemapId,
  DEFAULT_LAYER_VISIBILITY,
  LayerKey,
  LayerPreset,
  LayerVisibility,
} from "../../utils/layerPresets";
import AircraftLayer from "../aircraftlayer";
import AirDefenseRangeLayer from "../airdefenserangelayer";
import CombatLayer from "../combatlayer";
import ControlPointsLayer from "../controlpointslayer";
import CullingExclusionZones from "../cullingexclusionzones/CullingExclusionZones";
import RouteHudBadge from "../flightplan/RouteHudBadge";
import FlightPlansLayer from "../flightplanslayer";
import FrontLinesLayer from "../frontlineslayer";
import Iadsnetworklayer from "../iadsnetworklayer";
import NavMeshLayer from "../navmesh/NavMeshLayer";
import LeafletRuler from "../ruler/Ruler";
import SupplyRoutesLayer from "../supplyrouteslayer";
import TerrainZonesLayers from "../terrainzones/TerrainZonesLayers";
import TgosLayer from "../tgoslayer/TgosLayer";
import { CoalitionThreatZones } from "../threatzones";
import { WaypointDebugZonesControls } from "../waypointdebugzones/WaypointDebugZonesControls";
import { DebugCanvasProvider } from "./DebugCanvasPane";
import LayerDrawer from "./LayerDrawer";
import { LazyOverlay } from "./LazyOverlay";
import "./LiberationMap.css";
import MapContextMenu from "./MapContextMenu";
import { Map } from "leaflet";
import { useCallback, useEffect, useRef, useState } from "react";
import { BasemapLayer } from "react-esri-leaflet";
import { LayersControl, MapContainer, ScaleControl, useMapEvent } from "react-leaflet";

function SuppressNativeContextMenu() {
  useMapEvent("contextmenu", (e) => {
    e.originalEvent.preventDefault();
  });
  return null;
}

const CAT_AA = ["aa"];
const CAT_FACTORY = ["factory"];
const CAT_SHIP = ["ship"];
const CAT_OTHER = ["aa", "factory", "ship"];

export default function LiberationMap() {
  const map = useRef<Map>(null);
  const dispatch = useAppDispatch();
  const mapCenter = useAppSelector(selectMapCenter);
  const [basemap, setBasemap] = useState<BasemapId>("ImageryClarity");
  const [layers, setLayers] = useState<LayerVisibility>(
    DEFAULT_LAYER_VISIBILITY
  );

  useEffect(() => {
    map.current?.setView(mapCenter, map.current?.getZoom() ?? 8, {
      animate: true,
      duration: 1,
    });
  }, [mapCenter]);

  useEffect(() => {
    dispatch(setHighlightEmitters(layers.highlightEmitters));
  }, [dispatch, layers.highlightEmitters]);

  const handleToggleLayer = useCallback((key: LayerKey) => {
    setLayers((prev) => ({ ...prev, [key]: !prev[key] }));
  }, []);

  const handleApplyPreset = useCallback((preset: LayerPreset) => {
    setLayers({ ...preset.layers });
  }, []);

  return (
    <MapContainer zoom={map.current?.getZoom() ?? 8} zoomControl={false} ref={map}>
      <DebugCanvasProvider>
        <BasemapLayer key={basemap} name={basemap} />
        <ScaleControl />
        <LeafletRuler />
        <LayerDrawer
          basemap={basemap}
          onChangeBasemap={setBasemap}
          layers={layers}
          onToggleLayer={handleToggleLayer}
          onApplyPreset={handleApplyPreset}
        />
        <RouteHudBadge />
        <MapContextMenu />
        <SuppressNativeContextMenu />

        {layers.controlPoints && <ControlPointsLayer />}
        {layers.aircraft && <AircraftLayer />}
        {layers.activeCombat && <CombatLayer />}
        {layers.tgoAirDefenses && <TgosLayer categories={CAT_AA} />}
        {layers.tgoLorad && <TgosLayer categories={CAT_AA} task={"LORAD"} />}
        {layers.tgoMerad && <TgosLayer categories={CAT_AA} task={"MERAD"} />}
        {layers.tgoShorad && <TgosLayer categories={CAT_AA} task={"SHORAD"} />}
        {layers.tgoAaa && <TgosLayer categories={CAT_AA} task={"AAA"} />}
        {layers.tgoFactories && <TgosLayer categories={CAT_FACTORY} />}
        {layers.tgoShips && <TgosLayer categories={CAT_SHIP} />}
        {layers.tgoOther && <TgosLayer categories={CAT_OTHER} exclude />}
        {layers.supplyRoutes && <SupplyRoutesLayer />}
        {layers.frontLines && <FrontLinesLayer />}
        {layers.enemySamThreat && <AirDefenseRangeLayer blue={false} />}
        {layers.enemySamDetection && (
          <AirDefenseRangeLayer blue={false} detection />
        )}
        {layers.enemyIads && <Iadsnetworklayer blue={false} />}
        {layers.alliedSamThreat && <AirDefenseRangeLayer blue={true} />}
        {layers.alliedSamDetection && (
          <AirDefenseRangeLayer blue={true} detection />
        )}
        {layers.alliedIads && <Iadsnetworklayer blue={true} />}
        {layers.selectedFlightPlan && (
          <FlightPlansLayer
            selectedOnly
            frontLinesVisible={layers.frontLines}
          />
        )}
        {layers.allBlueFlightPlans && (
          <FlightPlansLayer blue={true} frontLinesVisible={layers.frontLines} />
        )}
        {layers.allRedFlightPlans && (
          <FlightPlansLayer
            blue={false}
            frontLinesVisible={layers.frontLines}
          />
        )}

        <LayersControl position="topleft">
          <CoalitionThreatZones blue={true} />
          <CoalitionThreatZones blue={false} />
          <LazyOverlay name="Blue navmesh">
            <NavMeshLayer blue={true} />
          </LazyOverlay>
          <LazyOverlay name="Red navmesh">
            <NavMeshLayer blue={false} />
          </LazyOverlay>
          <TerrainZonesLayers />
          <CullingExclusionZones />
          <WaypointDebugZonesControls />
        </LayersControl>
      </DebugCanvasProvider>
    </MapContainer>
  );
}
