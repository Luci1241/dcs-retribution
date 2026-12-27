import { selectFrontLines } from "../../api/frontLinesSlice";
import {
  Flight,
  useGetCommitBoundaryForFlightQuery,
  useOpenNewFrontLinePackageDialogMutation,
  useSelectFlightMutation,
} from "../../api/liberationApi";
import { closeContextMenu, openContextMenu } from "../../api/mapSlice";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import {
  formatLegLabel,
  legDistanceNmAndBearing,
  midpointLatLng,
  pointToSegmentDistancePx,
} from "../../utils/geo";
import WaypointMarker from "../waypointmarker";
import L, {
  DivIcon,
  LatLngLiteral,
  LeafletMouseEvent,
  Polyline as LPolyline,
} from "leaflet";
import {
  MutableRefObject,
  ReactElement,
  memo,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { Marker, Polyline, useMap, useMapEvent } from "react-leaflet";

const BLUE_PATH = "#0084ff";
const RED_PATH = "#c85050";
const SELECTED_PATH = "#ffff00";
const LEG_LABEL_MIN_ZOOM = 9;
const FRONTLINE_HIT_TOLERANCE_PX = 8;

interface FlightPlanProps {
  flight: Flight;
  selected: boolean;
  highlight?: boolean;
  frontLinesVisible?: boolean;
}

const pathColor = (props: FlightPlanProps) => {
  if (props.selected && props.highlight) {
    return SELECTED_PATH;
  } else if (props.flight.blue) {
    return BLUE_PATH;
  } else {
    return RED_PATH;
  }
};

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function SelectedFlightLegLabels({ flight }: { flight: Flight }) {
  const map = useMap();
  const [zoom, setZoom] = useState<number>(() => map.getZoom());

  useMapEvent("zoomend", () => {
    setZoom(map.getZoom());
  });

  const legs = useMemo(() => {
    const waypoints = flight.waypoints;
    if (!waypoints || waypoints.length < 2) {
      return [];
    }
    const items: {
      key: string;
      position: LatLngLiteral;
      icon: DivIcon;
    }[] = [];
    let prev = null as typeof waypoints[number] | null;
    for (let idx = 0; idx < waypoints.length; idx += 1) {
      const curr = waypoints[idx];
      if (!curr.include_in_path) {
        continue;
      }
      if (prev != null) {
        let distanceNm = curr.leg_distance_nm ?? null;
        let bearingDeg = curr.leg_bearing_deg ?? null;
        if (distanceNm == null) {
          const computed = legDistanceNmAndBearing(prev.position, curr.position);
          distanceNm = computed.distanceNm;
          bearingDeg = computed.bearingDeg;
        }
        if (distanceNm >= 0.01) {
          const label = formatLegLabel(distanceNm, bearingDeg);
          items.push({
            key: `${idx}-${prev.position.lat}-${prev.position.lng}-${curr.position.lat}-${curr.position.lng}-${label}`,
            position: midpointLatLng(prev.position, curr.position),
            icon: L.divIcon({
              className: "flight-leg-label-icon",
              html: `<span class="flight-leg-label">${escapeHtml(label)}</span>`,
              iconSize: [0, 0],
              iconAnchor: [0, 0],
            }),
          });
        }
      }
      prev = curr;
    }
    return items;
  }, [flight.waypoints]);

  if (zoom < LEG_LABEL_MIN_ZOOM || legs.length === 0) {
    return null;
  }

  return (
    <>
      {legs.map((leg) => (
        <Marker
          key={leg.key}
          position={leg.position}
          icon={leg.icon}
          interactive={false}
          keyboard={false}
          bubblingMouseEvents={false}
          zIndexOffset={-500}
        />
      ))}
    </>
  );
}

interface FlightPlanPathProps extends FlightPlanProps {
  polylineRef: MutableRefObject<LPolyline | null>;
}

function FlightPlanPath(props: FlightPlanPathProps) {
  const color = pathColor(props);
  const waypoints = props.flight.waypoints;
  const [selectFlight] = useSelectFlightMutation();
  const [openNewFrontLinePackage] = useOpenNewFrontLinePackageDialogMutation();
  const dispatch = useAppDispatch();
  const map = useMap();
  const frontLines = useAppSelector(selectFrontLines).fronts;

  // Flight paths should be drawn under everything else. There seems to be an
  // issue where `interactive: false` doesn't do as its told (there's nuance,
  // see the bug for details). It looks better if we draw the other elements on
  // top of the flight plans anyway, so just push the flight plan to the back.
  //
  // https://github.com/dcs-liberation/dcs_liberation/issues/3295
  const hasWaypoints = waypoints != null;
  useEffect(() => {
    if (!hasWaypoints) {
      return;
    }
    if (props.selected) {
      props.polylineRef.current?.bringToFront();
    } else {
      props.polylineRef.current?.bringToBack();
    }
  }, [props.selected, hasWaypoints, props.polylineRef]);

  if (waypoints == null) {
    return <></>;
  }
  const points = waypoints
    .filter((waypoint) => waypoint.include_in_path)
    .map((waypoint) => waypoint.position);

  // Only blue flight plans are interactive: hovering highlights the route in
  // yellow and clicking selects the owning package (and flight) in the Qt
  // sidebar via a round-trip through the server.
  const interactive = props.flight.blue;

  const handleContextMenu = (e: LeafletMouseEvent) => {
    // Preserve front-line right-click package creation underneath blue routes,
    // only when the front lines layer is actually visible.
    if (props.frontLinesVisible !== false) {
      const clickPx = e.containerPoint;
      for (const fl of Object.values(frontLines)) {
        const extents = fl.extents;
        for (let i = 0; i < extents.length - 1; i += 1) {
          const a = map.latLngToContainerPoint(extents[i]);
          const b = map.latLngToContainerPoint(extents[i + 1]);
          if (
            pointToSegmentDistancePx(clickPx, a, b) <=
            FRONTLINE_HIT_TOLERANCE_PX
          ) {
            e.originalEvent.preventDefault();
            e.originalEvent.stopPropagation();
            L.DomEvent.stop(e);
            dispatch(closeContextMenu());
            openNewFrontLinePackage({ frontLineId: fl.id });
            return;
          }
        }
      }
    }

    e.originalEvent.preventDefault();
    e.originalEvent.stopPropagation();
    L.DomEvent.stop(e);
    dispatch(
      openContextMenu({
        screenX: e.containerPoint.x,
        screenY: e.containerPoint.y,
        target: {
          kind: "flight",
          id: props.flight.id,
          name: props.flight.callsign || props.flight.aircraft || "Flight",
          subtitle: props.flight.task || undefined,
          position: { lat: e.latlng.lat, lng: e.latlng.lng },
        },
      })
    );
  };

  return (
    <Polyline
      positions={points}
      pathOptions={{ color: color, interactive: interactive }}
      ref={props.polylineRef}
      eventHandlers={
        interactive
          ? {
              mouseover: () => {
                props.polylineRef.current?.setStyle({ color: SELECTED_PATH });
                props.polylineRef.current?.bringToFront();
              },
              mouseout: () => {
                if (!props.selected) {
                  props.polylineRef.current?.setStyle({ color: color });
                  props.polylineRef.current?.bringToBack();
                }
              },
              click: () => {
                selectFlight({ flightId: props.flight.id });
              },
              contextmenu: handleContextMenu,
            }
          : undefined
      }
    />
  );
}

interface WaypointMarkersProps extends FlightPlanProps {
  onLivePositionChange: (
    waypointIdx: number,
    pos: LatLngLiteral | null
  ) => void;
}

const WaypointMarkers = (props: WaypointMarkersProps) => {
  if (!props.selected || props.flight.waypoints == null) {
    return <></>;
  }

  const waypoints = props.flight.waypoints;
  const markers: ReactElement[] = [];
  waypoints.forEach((p, idx) => {
    if (p.should_mark) {
      let prevPosition: LatLngLiteral | null = null;
      for (let i = idx - 1; i >= 0; i -= 1) {
        if (waypoints[i].include_in_path) {
          prevPosition = waypoints[i].position;
          break;
        }
      }
      let nextPosition: LatLngLiteral | null = null;
      for (let i = idx + 1; i < waypoints.length; i += 1) {
        if (waypoints[i].include_in_path) {
          nextPosition = waypoints[i].position;
          break;
        }
      }

      markers.push(
        <WaypointMarker
          key={idx}
          number={idx}
          waypoint={p}
          flight={props.flight}
          prevPosition={prevPosition}
          nextPosition={nextPosition}
          onLivePositionChange={props.onLivePositionChange}
        />
      );
    }
  });

  return <>{markers}</>;
};

interface CommitBoundaryProps {
  flightId: string;
  selected: boolean;
}

function CommitBoundary(props: CommitBoundaryProps) {
  const { data, error, isLoading } = useGetCommitBoundaryForFlightQuery(
    {
      flightId: props.flightId,
    },
    { refetchOnMountOrArgChange: true }
  );
  if (isLoading) {
    return <></>;
  }
  if (error) {
    // Flights deleted during package rebuilds/cancellations can briefly race
    // with commit-boundary fetches and return 404; treat that silently.
    if ("status" in error && error.status === 404) {
      return <></>;
    }
    console.error(`Error loading commit boundary for ${props.flightId}`, error);
    return <></>;
  }
  if (!data) {
    console.log(
      `Null response data when loading commit boundary for ${props.flightId}`
    );
    return <></>;
  }
  return (
    <Polyline positions={data} color="#ffff00" weight={1} interactive={false} />
  );
}

function CommitBoundaryIfSelected(props: CommitBoundaryProps) {
  if (!props.selected) {
    return <></>;
  }
  return <CommitBoundary {...props} />;
}

function FlightPlan(props: FlightPlanProps) {
  const polylineRef = useRef<LPolyline | null>(null);
  const [isDraggingWaypoint, setIsDraggingWaypoint] = useState(false);

  useEffect(() => {
    setIsDraggingWaypoint(false);
  }, [props.flight.waypoints]);

  const handleLivePositionChange = useCallback(
    (waypointIdx: number, pos: LatLngLiteral | null) => {
      const dragging = pos != null;
      setIsDraggingWaypoint((prev) => (prev === dragging ? prev : dragging));
      const waypoints = props.flight.waypoints;
      if (!waypoints || !polylineRef.current) {
        return;
      }
      const nextPoints = waypoints
        .map((wp, idx) => ({ wp, idx }))
        .filter(({ wp }) => wp.include_in_path)
        .map(({ wp, idx }) =>
          pos != null && idx === waypointIdx ? pos : wp.position
        );
      polylineRef.current.setLatLngs(nextPoints);
    },
    [props.flight.waypoints]
  );

  return (
    <>
      <FlightPlanPath {...props} polylineRef={polylineRef} />
      {props.selected && !isDraggingWaypoint && (
        <SelectedFlightLegLabels flight={props.flight} />
      )}
      <WaypointMarkers
        {...props}
        onLivePositionChange={handleLivePositionChange}
      />
      <CommitBoundaryIfSelected
        flightId={props.flight.id}
        selected={props.selected}
      />
    </>
  );
}

export default memo(FlightPlan);
