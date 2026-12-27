import { selectSelectedFlight } from "../../api/flightsSlice";
import { useAppSelector } from "../../app/hooks";
import FlightPlan from "../flightplan";
import { LayerGroup } from "react-leaflet";

interface FlightPlansLayerProps {
  blue?: boolean;
  selectedOnly?: true;
  frontLinesVisible?: boolean;
}

function SelectedFlightPlan(props: FlightPlansLayerProps) {
  const flight = useAppSelector(selectSelectedFlight);
  if (!flight) {
    return <></>;
  }

  return (
    <FlightPlan
      key={flight.id}
      flight={flight}
      selected={true}
      highlight={!props.selectedOnly}
      frontLinesVisible={props.frontLinesVisible}
    />
  );
}

function UnselectedFlightPlans(props: FlightPlansLayerProps) {
  const flights = useAppSelector((state) => state.flights.flights);
  const selectedId = useAppSelector((state) => state.flights.selected);

  if (props.selectedOnly) {
    return <></>;
  }

  return (
    <>
      {Object.values(flights)
        .filter((flight) => flight.id !== selectedId && props.blue === flight.blue)
        .map((flight) => {
          return (
            <FlightPlan
              key={flight.id}
              flight={flight}
              selected={false}
              frontLinesVisible={props.frontLinesVisible}
            />
          );
        })}
    </>
  );
}

export default function FlightPlansLayer(props: FlightPlansLayerProps) {
  return (
    <LayerGroup>
      <UnselectedFlightPlans {...props} />
      <SelectedFlightPlan {...props} />
    </LayerGroup>
  );
}
