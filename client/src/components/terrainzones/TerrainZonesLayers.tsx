import backend from "../../api/backend";
import { MapZones } from "../../api/_liberationApi";
import { selectMapZones, setMapZones } from "../../api/mapZonesSlice";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import {
  DEBUG_CANVAS_PANE,
  useDebugCanvasRenderer,
} from "../liberationmap/DebugCanvasPane";
import { LazyOverlay } from "../liberationmap/LazyOverlay";
import { LatLngLiteral } from "leaflet";
import { useEffect } from "react";
import { LayerGroup, Polygon } from "react-leaflet";

interface TerrainZoneLayerProps {
  zones: LatLngLiteral[][][];
  color: string;
  fillColor: string;
}

function TerrainZoneLayer(props: TerrainZoneLayerProps) {
  const dispatch = useAppDispatch();
  const renderer = useDebugCanvasRenderer();
  const { loaded } = useAppSelector(selectMapZones);
  const hasGame = useAppSelector(
    (state) => Object.keys(state.controlPoints.controlPoints).length > 0
  );

  useEffect(() => {
    if (!hasGame || loaded) {
      return;
    }
    backend
      .get("/map-zones/terrain")
      .then((res) => {
        if (res.data) {
          dispatch(setMapZones(res.data as MapZones));
        }
      })
      .catch(() => {});
  }, [dispatch, hasGame, loaded]);

  return (
    <LayerGroup>
      {props.zones.map((poly, idx) => {
        return (
          <Polygon
            key={idx}
            positions={poly}
            color={props.color}
            fillColor={props.fillColor}
            fillOpacity={1}
            interactive={false}
            pane={DEBUG_CANVAS_PANE}
            renderer={renderer}
          />
        );
      })}
    </LayerGroup>
  );
}

export default function TerrainZonesLayers() {
  const { mapZones: zones } = useAppSelector(selectMapZones);
  var exclusion = <></>;
  var inclusion = <></>;
  var sea = <></>;

  if (zones) {
    exclusion = (
      <TerrainZoneLayer
        zones={zones.exclusion}
        color="#969696"
        fillColor="#303030"
      />
    );
    inclusion = (
      <TerrainZoneLayer
        zones={zones.inclusion}
        color="#969696"
        fillColor="#4b4b4b"
      />
    );
    sea = (
      <TerrainZoneLayer zones={zones.sea} color="#344455" fillColor="#344455" />
    );
  }
  return (
    <>
      <LazyOverlay name="Inclusion zones">{inclusion}</LazyOverlay>
      <LazyOverlay name="Exclusion zones">{exclusion}</LazyOverlay>
      <LazyOverlay name="Sea zones">{sea}</LazyOverlay>
    </>
  );
}
