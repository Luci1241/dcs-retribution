import { Flight, Waypoint } from "../../api/liberationApi";
import { renderWithProviders } from "../../testutils";
import WaypointMarker from "./WaypointMarker";
import { act } from "@testing-library/react";
import { LatLng } from "leaflet";
import React, { PropsWithChildren } from "react";

const mockPutUnwrap = jest.fn();
const mockPutDestination = jest.fn(() => ({ unwrap: mockPutUnwrap }));
let mockCapturedMarkerProps: any = null;
const mockZoom = 10;

jest.mock("../../api/liberationApi", () => ({
  ...jest.requireActual("../../api/liberationApi"),
  useSetWaypointPositionMutation: () => [mockPutDestination],
}));

jest.mock("react-leaflet", () => {
  const react = require("react");
  return {
    Marker: react.forwardRef(
      (props: PropsWithChildren<any>, ref: any) => {
        mockCapturedMarkerProps = props;
        const fakeMarker = {
          getLatLng: jest.fn(() => mockCurrentLatLng),
          setLatLng: jest.fn((latlng: LatLng) => {
            mockCurrentLatLng = latlng;
          }),
          setTooltipContent: jest.fn((content: string) => {
            mockLastTooltip = content;
          }),
          getTooltip: jest.fn(() => ({})),
          unbindTooltip: jest.fn(() => ({ bindTooltip: jest.fn() })),
          dragging: { _draggable: { finishDrag: mockFinishDrag } },
        };
        if (typeof ref === "function") {
          ref(fakeMarker);
        } else if (ref && "current" in ref) {
          ref.current = fakeMarker;
        }
        return <>{props.children}</>;
      }
    ),
    Tooltip: () => null,
    useMap: () => ({ getZoom: () => mockZoom }),
    useMapEvent: jest.fn(),
  };
});

const mockFinishDrag = jest.fn();
let mockCurrentLatLng = new LatLng(26.0, 56.0);
let mockLastTooltip = "";

const baseFlight: Flight = {
  id: "flight-1",
  blue: true,
  sidc: "",
};

const baseWaypoint: Waypoint = {
  name: "NAV1",
  position: { lat: 26.0, lng: 56.0 },
  altitude_ft: 20000,
  altitude_reference: "MSL",
  is_movable: true,
  should_mark: true,
  include_in_path: true,
  timing: "TOT 12:30:00",
};

describe("WaypointMarker", () => {
  beforeEach(() => {
    mockCapturedMarkerProps = null;
    mockCurrentLatLng = new LatLng(26.0, 56.0);
    mockLastTooltip = "";
    mockPutDestination.mockClear();
    mockPutUnwrap.mockReset();
    mockFinishDrag.mockClear();
  });

  it("preserves WP-1 0-based tooltip numbering and draggable={waypoint.is_movable}", () => {
    const { rerender } = renderWithProviders(
      <WaypointMarker number={3} waypoint={baseWaypoint} flight={baseFlight} />
    );
    expect(mockCapturedMarkerProps.draggable).toBe(true);
    expect(mockLastTooltip).toContain("2 NAV1");
    expect(mockLastTooltip).toContain("20000 ft MSL");

    rerender(
      <WaypointMarker
        number={3}
        waypoint={{ ...baseWaypoint, is_movable: false }}
        flight={baseFlight}
      />
    );
    expect(mockCapturedMarkerProps.draggable).toBe(false);
  });

  it("shows live NM/BRG tooltip during drag and cancels cleanly on Escape without calling API", async () => {
    const onLive = jest.fn();
    renderWithProviders(
      <WaypointMarker
        number={2}
        waypoint={baseWaypoint}
        flight={baseFlight}
        prevPosition={{ lat: 25.0, lng: 56.0 }}
        nextPosition={{ lat: 27.0, lng: 56.0 }}
        onLivePositionChange={onLive}
      />
    );

    const fakeMarker = {
      getLatLng: jest.fn(() => mockCurrentLatLng),
      setLatLng: jest.fn((latlng: LatLng) => {
        mockCurrentLatLng = latlng;
      }),
      setTooltipContent: jest.fn((content: string) => {
        mockLastTooltip = content;
      }),
      dragging: { _draggable: { finishDrag: mockFinishDrag } },
    };

    act(() => {
      mockCapturedMarkerProps.eventHandlers.dragstart({ target: fakeMarker });
    });
    expect(mockLastTooltip).toContain("In:");
    expect(mockLastTooltip).toContain("Out:");
    expect(mockLastTooltip).toContain("Esc to cancel");

    mockCurrentLatLng = new LatLng(26.5, 56.0);
    act(() => {
      mockCapturedMarkerProps.eventHandlers.drag({ target: fakeMarker });
    });
    expect(onLive).toHaveBeenCalledWith(2, { lat: 26.5, lng: 56.0 });
    expect(mockLastTooltip).toContain("90.1 nm / 000°");
    expect(mockLastTooltip).toContain("30.0 nm / 000°");

    // Press Escape while dragging
    act(() => {
      window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    });
    expect(fakeMarker.setLatLng).toHaveBeenCalledWith(new LatLng(26.0, 56.0));
    expect(onLive).toHaveBeenLastCalledWith(2, null);
    expect(mockLastTooltip).toContain("1 NAV1");
    expect(mockFinishDrag).toHaveBeenCalledWith(true);

    // Even if Leaflet subsequently fires dragend, API MUST NOT be called.
    await act(async () => {
      await mockCapturedMarkerProps.eventHandlers.dragend({ target: fakeMarker });
    });
    expect(mockPutDestination).not.toHaveBeenCalled();
  });

  it("rolls back marker, polyline, and tooltip on API failure", async () => {
    const onLive = jest.fn();
    mockPutUnwrap.mockRejectedValueOnce(new Error("boom"));
    const errorSpy = jest.spyOn(console, "error").mockImplementation(() => {});

    renderWithProviders(
      <WaypointMarker
        number={2}
        waypoint={baseWaypoint}
        flight={baseFlight}
        onLivePositionChange={onLive}
      />
    );

    const fakeMarker = {
      getLatLng: jest.fn(() => mockCurrentLatLng),
      setLatLng: jest.fn((latlng: LatLng) => {
        mockCurrentLatLng = latlng;
      }),
      setTooltipContent: jest.fn((content: string) => {
        mockLastTooltip = content;
      }),
      dragging: { _draggable: { finishDrag: mockFinishDrag } },
    };

    act(() => {
      mockCapturedMarkerProps.eventHandlers.dragstart({ target: fakeMarker });
    });
    mockCurrentLatLng = new LatLng(26.3, 56.3);
    await act(async () => {
      await mockCapturedMarkerProps.eventHandlers.dragend({ target: fakeMarker });
    });

    expect(mockPutDestination).toHaveBeenCalledTimes(1);
    expect(fakeMarker.setLatLng).toHaveBeenCalledWith(new LatLng(26.0, 56.0));
    expect(onLive).toHaveBeenLastCalledWith(2, null);
    expect(mockLastTooltip).toContain("1 NAV1");
    errorSpy.mockRestore();
  });

  it("cleans up keydown listener when unmounted mid-drag", () => {
    const removeSpy = jest.spyOn(window, "removeEventListener");
    const { unmount } = renderWithProviders(
      <WaypointMarker number={2} waypoint={baseWaypoint} flight={baseFlight} />
    );
    const fakeMarker = {
      getLatLng: jest.fn(() => mockCurrentLatLng),
      setLatLng: jest.fn(),
      setTooltipContent: jest.fn(),
      dragging: { _draggable: { finishDrag: mockFinishDrag } },
    };

    act(() => {
      mockCapturedMarkerProps.eventHandlers.dragstart({ target: fakeMarker });
    });
    unmount();
    expect(removeSpy).toHaveBeenCalledWith("keydown", expect.any(Function));
    removeSpy.mockRestore();
  });
});
