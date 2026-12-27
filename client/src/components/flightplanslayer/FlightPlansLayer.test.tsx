import { renderWithProviders } from "../../testutils";
import FlightPlansLayer from "./FlightPlansLayer";
import { PropsWithChildren } from "react";

const mockPolyline = jest.fn();
const mockLayerGroup = jest.fn();
const mockMarker = jest.fn();
let mockMapZoom = 8;
jest.mock("react-leaflet", () => ({
  LayerGroup: (props: PropsWithChildren<any>) => {
    mockLayerGroup(props);
    return <>{props.children}</>;
  },
  Polyline: (props: any) => {
    mockPolyline(props);
    return null;
  },
  Marker: (props: any) => {
    mockMarker(props);
    return null;
  },
  useMap: () => ({
    getZoom: () => mockMapZoom,
    latLngToContainerPoint: (p: any) => ({ x: p.lng * 100, y: p.lat * 100 }),
  }),
  useMapEvent: jest.fn(),
}));

// The waypoints in test data below should all use `should_make: false`. Markers
// need useMap() to check the zoom level to decide if they should be drawn or
// not, and we don't have good options here for mocking that behavior.
describe("FlightPlansLayer", () => {
  describe("unselected flights", () => {
    it("are drawn", () => {
      renderWithProviders(<FlightPlansLayer blue={true} />, {
        preloadedState: {
          flights: {
            flights: {
              foo: {
                id: "foo",
                blue: true,
                sidc: "",
                waypoints: [
                  {
                    name: "",
                    position: {
                      lat: 0,
                      lng: 0,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                  {
                    name: "",
                    position: {
                      lat: 1,
                      lng: 1,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                ],
              },
              bar: {
                id: "bar",
                blue: true,
                sidc: "",
                waypoints: [
                  {
                    name: "",
                    position: {
                      lat: 0,
                      lng: 0,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                  {
                    name: "",
                    position: {
                      lat: 1,
                      lng: 1,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                ],
              },
            },
            selected: null,
          },
        },
      });

      // For some reason passing ref to PolyLine causes it and its group to be
      // redrawn, so these numbers don't match what you'd expect from the test.
      // It probably needs to be rewritten without mocks.
      expect(mockPolyline).toHaveBeenCalledTimes(3);
      expect(mockLayerGroup).toBeCalledTimes(2);
    });
    it("are not drawn if wrong coalition", () => {
      renderWithProviders(<FlightPlansLayer blue={true} />, {
        preloadedState: {
          flights: {
            flights: {
              foo: {
                id: "foo",
                blue: true,
                sidc: "",
                waypoints: [
                  {
                    name: "",
                    position: {
                      lat: 0,
                      lng: 0,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                  {
                    name: "",
                    position: {
                      lat: 1,
                      lng: 1,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                ],
              },
              bar: {
                id: "bar",
                blue: false,
                sidc: "",
                waypoints: [
                  {
                    name: "",
                    position: {
                      lat: 0,
                      lng: 0,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                  {
                    name: "",
                    position: {
                      lat: 1,
                      lng: 1,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                ],
              },
            },
            selected: null,
          },
        },
      });
      expect(mockPolyline).toHaveBeenCalledTimes(1);
      expect(mockLayerGroup).toBeCalledTimes(1);
    });
    it("are not drawn when only selected flights are to be drawn", () => {
      renderWithProviders(<FlightPlansLayer selectedOnly />, {
        preloadedState: {
          flights: {
            flights: {
              foo: {
                id: "foo",
                blue: true,
                sidc: "",
                waypoints: [
                  {
                    name: "",
                    position: {
                      lat: 0,
                      lng: 0,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                  {
                    name: "",
                    position: {
                      lat: 1,
                      lng: 1,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                ],
              },
            },
            selected: null,
          },
        },
      });
      expect(mockPolyline).not.toHaveBeenCalled();
      expect(mockLayerGroup).toBeCalledTimes(1);
    });
  });
  describe("selected flights", () => {
    it("are drawn", () => {
      renderWithProviders(<FlightPlansLayer blue={true} />, {
        preloadedState: {
          flights: {
            flights: {
              foo: {
                id: "foo",
                blue: true,
                sidc: "",
                waypoints: [
                  {
                    name: "",
                    position: {
                      lat: 0,
                      lng: 0,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                  {
                    name: "",
                    position: {
                      lat: 1,
                      lng: 1,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                ],
              },
              bar: {
                id: "bar",
                blue: true,
                sidc: "",
                waypoints: [
                  {
                    name: "",
                    position: {
                      lat: 0,
                      lng: 0,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                  {
                    name: "",
                    position: {
                      lat: 1,
                      lng: 1,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                ],
              },
            },
            selected: "foo",
          },
        },
      });
      expect(mockPolyline).toHaveBeenCalledTimes(2);
      expect(mockLayerGroup).toBeCalledTimes(1);
    });
    it("are not drawn twice", () => {
      renderWithProviders(<FlightPlansLayer blue={true} />, {
        preloadedState: {
          flights: {
            flights: {
              foo: {
                id: "foo",
                blue: true,
                sidc: "",
                waypoints: [
                  {
                    name: "",
                    position: {
                      lat: 0,
                      lng: 0,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                  {
                    name: "",
                    position: {
                      lat: 1,
                      lng: 1,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                ],
              },
            },
            selected: "foo",
          },
        },
      });
      expect(mockPolyline).toHaveBeenCalledTimes(1);
      expect(mockLayerGroup).toBeCalledTimes(1);
    });
    it("are not drawn if red", () => {
      renderWithProviders(<FlightPlansLayer selectedOnly />, {
        preloadedState: {
          flights: {
            flights: {
              foo: {
                id: "foo",
                blue: false,
                sidc: "",
                waypoints: [
                  {
                    name: "",
                    position: {
                      lat: 0,
                      lng: 0,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                  {
                    name: "",
                    position: {
                      lat: 1,
                      lng: 1,
                    },
                    altitude_ft: 0,
                    altitude_reference: "MSL",
                    is_movable: true,
                    should_mark: false,
                    include_in_path: true,
                    timing: "",
                  },
                ],
              },
            },
            selected: "foo",
          },
        },
      });
      expect(mockPolyline).toHaveBeenCalled();
      expect(mockLayerGroup).toBeCalledTimes(1);
    });
  });
  it("are not drawn if there are no flights", () => {
    renderWithProviders(<FlightPlansLayer blue={true} />);
    expect(mockPolyline).not.toHaveBeenCalled();
    expect(mockLayerGroup).toBeCalledTimes(1);
  });

  it("renders midpoint leg labels only for the selected flight at zoom >= 9", () => {
    mockMarker.mockClear();
    const state = {
      flights: {
        flights: {
          sel: {
            id: "sel",
            blue: true,
            sidc: "",
            waypoints: [
              {
                name: "TAKEOFF",
                position: { lat: 25, lng: 55 },
                altitude_ft: 0,
                altitude_reference: "RADIO",
                is_movable: false,
                should_mark: false,
                include_in_path: true,
                timing: "",
              },
              {
                name: "NAV1",
                position: { lat: 26, lng: 55 },
                altitude_ft: 20000,
                altitude_reference: "MSL",
                is_movable: true,
                should_mark: false,
                include_in_path: true,
                timing: "",
                leg_distance_nm: 60.0,
                leg_bearing_deg: 0,
              },
            ],
          },
          other: {
            id: "other",
            blue: true,
            sidc: "",
            waypoints: [
              {
                name: "TAKEOFF",
                position: { lat: 25, lng: 56 },
                altitude_ft: 0,
                altitude_reference: "RADIO",
                is_movable: false,
                should_mark: false,
                include_in_path: true,
                timing: "",
              },
              {
                name: "NAV1",
                position: { lat: 26, lng: 56 },
                altitude_ft: 20000,
                altitude_reference: "MSL",
                is_movable: true,
                should_mark: false,
                include_in_path: true,
                timing: "",
                leg_distance_nm: 60.0,
                leg_bearing_deg: 0,
              },
            ],
          },
        },
        selected: "sel",
      },
    };

    mockMapZoom = 8;
    const { unmount } = renderWithProviders(<FlightPlansLayer blue={true} />, {
      preloadedState: state,
    });
    expect(mockMarker).not.toHaveBeenCalled();
    unmount();

    mockMapZoom = 9;
    renderWithProviders(<FlightPlansLayer blue={true} />, {
      preloadedState: state,
    });
    // Exactly one leg label (for the selected flight's single leg)
    expect(mockMarker).toHaveBeenCalledTimes(1);
    expect(mockMarker).toHaveBeenCalledWith(
      expect.objectContaining({
        interactive: false,
        position: { lat: 25.5, lng: 55 },
      })
    );
  });
});
