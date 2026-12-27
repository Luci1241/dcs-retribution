import { renderWithProviders } from "../../testutils";
import FlightPlan from "./FlightPlan";
import { PropsWithChildren } from "react";

const mockUseGetCommitBoundaryForFlightQuery = jest.fn();

jest.mock("../../api/liberationApi", () => ({
  ...jest.requireActual("../../api/liberationApi"),
  useGetCommitBoundaryForFlightQuery: (...args: any[]) =>
    mockUseGetCommitBoundaryForFlightQuery(...args),
}));

jest.mock("react-leaflet", () => ({
  LayerGroup: (props: PropsWithChildren<any>) => <>{props.children}</>,
  Polyline: () => null,
  Marker: () => null,
  useMap: () => ({
    getZoom: () => 8,
    latLngToContainerPoint: (p: any) => ({ x: p.lng * 100, y: p.lat * 100 }),
  }),
  useMapEvent: jest.fn(),
}));

const sampleFlight = {
  id: "flight-deleted-1",
  blue: true,
  sidc: "",
  waypoints: [
    {
      name: "WP1",
      position: { lat: 0, lng: 0 },
      altitude_ft: 10000,
      altitude_reference: "MSL",
      is_movable: true,
      should_mark: false,
      include_in_path: true,
      timing: "",
    },
    {
      name: "WP2",
      position: { lat: 1, lng: 1 },
      altitude_ft: 10000,
      altitude_reference: "MSL",
      is_movable: true,
      should_mark: false,
      include_in_path: true,
      timing: "",
    },
  ],
};

describe("FlightPlan CommitBoundary error handling", () => {
  afterEach(() => {
    jest.restoreAllMocks();
    mockUseGetCommitBoundaryForFlightQuery.mockReset();
  });

  it("silently ignores HTTP 404 errors without console.error", () => {
    const errorSpy = jest.spyOn(console, "error").mockImplementation(() => {});
    mockUseGetCommitBoundaryForFlightQuery.mockReturnValue({
      data: undefined,
      error: { status: 404, data: { detail: "Flight not found" } },
      isLoading: false,
    });

    renderWithProviders(
      <FlightPlan flight={sampleFlight} selected={true} highlight={false} />
    );

    expect(mockUseGetCommitBoundaryForFlightQuery).toHaveBeenCalled();
    const commitBoundaryErrors = errorSpy.mock.calls.filter(
      (args) =>
        typeof args[0] === "string" &&
        args[0].includes("Error loading commit boundary")
    );
    expect(commitBoundaryErrors).toHaveLength(0);
  });

  it("logs console.error for non-404 errors", () => {
    const errorSpy = jest.spyOn(console, "error").mockImplementation(() => {});
    const err = { status: 500, data: "Internal Server Error" };
    mockUseGetCommitBoundaryForFlightQuery.mockReturnValue({
      data: undefined,
      error: err,
      isLoading: false,
    });

    renderWithProviders(
      <FlightPlan flight={sampleFlight} selected={true} highlight={false} />
    );

    expect(errorSpy).toHaveBeenCalledWith(
      "Error loading commit boundary for flight-deleted-1",
      err
    );
  });
});
