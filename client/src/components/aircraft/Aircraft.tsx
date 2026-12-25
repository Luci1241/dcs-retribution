import { Flight } from "../../api/liberationApi";
import { Icon, Point } from "leaflet";
import ms from "milsymbol";
import { memo } from "react";
import { Marker } from "react-leaflet";

const iconCache = new Map<string, Icon>();

function iconForFlight(flight: Flight): Icon {
  const key = `${flight.sidc}:20`;
  const cached = iconCache.get(key);
  if (cached) {
    return cached;
  }
  const symbol = new ms.Symbol(flight.sidc, {
    size: 20,
  });
  const icon = new Icon({
    iconUrl: symbol.toDataURL(),
    iconAnchor: new Point(symbol.getAnchor().x, symbol.getAnchor().y),
  });
  iconCache.set(key, icon);
  return icon;
}

interface AircraftProps {
  flight: Flight;
}

function Aircraft(props: AircraftProps) {
  if (!props.flight.position) {
    return <></>;
  }

  return (
    <Marker
      position={props.flight.position}
      icon={iconForFlight(props.flight)}
    />
  );
}

export default memo(Aircraft);
