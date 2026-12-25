import { LazyOverlay } from "../liberationmap/LazyOverlay";
import { ThreatZoneFilter, ThreatZonesLayer } from "./ThreatZonesLayer";

interface CoalitionThreatZonesProps {
  blue: boolean;
}

export function CoalitionThreatZones(props: CoalitionThreatZonesProps) {
  const color = props.blue ? "Blue" : "Red";
  return (
    <>
      <LazyOverlay name={`${color} threat zones: full`}>
        <ThreatZonesLayer blue={props.blue} filter={ThreatZoneFilter.FULL} />
      </LazyOverlay>
      <LazyOverlay name={`${color} threat zones: aircraft`}>
        <ThreatZonesLayer
          blue={props.blue}
          filter={ThreatZoneFilter.AIRCRAFT}
        />
      </LazyOverlay>
      <LazyOverlay name={`${color} threat zones: air defenses`}>
        <ThreatZonesLayer
          blue={props.blue}
          filter={ThreatZoneFilter.AIR_DEFENSES}
        />
      </LazyOverlay>
      <LazyOverlay name={`${color} threat zones: radar SAMs`}>
        <ThreatZonesLayer
          blue={props.blue}
          filter={ThreatZoneFilter.RADAR_SAMS}
        />
      </LazyOverlay>
    </>
  );
}
