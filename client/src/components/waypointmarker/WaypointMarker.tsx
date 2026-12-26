import {
  Flight,
  Waypoint,
  useSetWaypointPositionMutation,
} from "../../api/liberationApi";
import { Icon, LatLng, Marker as LMarker } from "leaflet";
import icon from "leaflet/dist/images/marker-icon.png";
import iconShadow from "leaflet/dist/images/marker-shadow.png";
import { MutableRefObject, useCallback, useEffect, useRef } from "react";
import { Marker, Tooltip, useMap, useMapEvent } from "react-leaflet";

const WAYPOINT_ICON = new Icon({
  iconUrl: icon,
  shadowUrl: iconShadow,
  iconAnchor: [12, 41],
});

interface WaypointMarkerProps {
  number: number;
  waypoint: Waypoint;
  flight: Flight;
}

const WaypointMarker = (props: WaypointMarkerProps) => {
  // Most props of react-leaflet types are immutable and components will not
  // update to account for changes, so we can't simply use the `permanent`
  // property of the tooltip to control tooltip visibility based on the zoom
  // level.
  //
  // On top of that, listening for zoom changes and opening/closing is not
  // sufficient because clicking anywhere will close any opened tooltips (even
  // if they are permanent; once openTooltip has been called that seems to no
  // longer have any effect).
  //
  // Instead, listen for zoom changes and rebind the tooltip when the zoom level
  // changes.
  const map = useMap();
  const marker: MutableRefObject<LMarker | undefined> = useRef();
  const confirmedPositionRef = useRef<LatLng>(
    new LatLng(props.waypoint.position.lat, props.waypoint.position.lng)
  );
  const dragSeqRef = useRef(0);
  const positionVersionRef = useRef(0);
  const formatTooltipContentRef = useRef<() => string>(() => "");

  const [putDestination] = useSetWaypointPositionMutation();

  const formatTooltipContent = useCallback(() => {
    const waypoint = props.waypoint;
    // Backend prepends synthetic TAKEOFF at index 0, so props.number - 1
    // matches the DCS / QFlightWaypointList 0-based waypoint number (#304).
    return (
      `${props.number - 1} ${waypoint.name}<br />` +
      `${waypoint.altitude_ft.toFixed()} ft ${waypoint.altitude_reference}<br />` +
      waypoint.timing
    );
  }, [props.number, props.waypoint]);

  const rebindTooltip = useCallback(() => {
    if (marker.current === undefined) {
      return;
    }

    const tooltip = marker.current.getTooltip();
    if (tooltip === undefined) {
      return;
    }

    const permanent = map.getZoom() >= 9;
    marker.current
      .unbindTooltip()
      .bindTooltip(tooltip, { permanent: permanent });
  }, [map]);
  useMapEvent("zoomend", rebindTooltip);

  useEffect(() => {
    positionVersionRef.current += 1;
    confirmedPositionRef.current = new LatLng(
      props.waypoint.position.lat,
      props.waypoint.position.lng
    );
  }, [props.waypoint.position.lat, props.waypoint.position.lng]);

  useEffect(() => {
    formatTooltipContentRef.current = formatTooltipContent;
    marker.current?.setTooltipContent(formatTooltipContent());
  }, [formatTooltipContent]);

  const waypoint = props.waypoint;
  return (
    <Marker
      position={waypoint.position}
      icon={WAYPOINT_ICON}
      draggable={waypoint.is_movable}
      eventHandlers={{
        dragstart: (e) => {
          const m: LMarker = e.target;
          dragSeqRef.current += 1;
          m.setTooltipContent("Waiting to recompute TOT...");
        },
        dragend: async (e) => {
          const m: LMarker = e.target;
          const seq = dragSeqRef.current;
          const posVersion = positionVersionRef.current;
          const destination = m.getLatLng();
          try {
            await putDestination({
              flightId: props.flight.id,
              waypointIdx: props.number,
              leafletPoint: { lat: destination.lat, lng: destination.lng },
            }).unwrap();
            if (
              seq === dragSeqRef.current &&
              posVersion === positionVersionRef.current
            ) {
              confirmedPositionRef.current = destination;
            }
          } catch (error) {
            console.error("Failed to set waypoint position", error);
            if (seq === dragSeqRef.current) {
              m.setLatLng(confirmedPositionRef.current);
              m.setTooltipContent(formatTooltipContentRef.current());
            }
          }
        },
      }}
      ref={(ref) => {
        if (ref != null) {
          marker.current = ref;
        }
      }}
    >
      <Tooltip position={waypoint.position} />
    </Marker>
  );
};

export default WaypointMarker;
