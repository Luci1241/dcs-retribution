import { Flight, Waypoint } from "../../api/liberationApi";
import { renderWithProviders } from "../../testutils";
import WaypointMarker from "./WaypointMarker";
import { act } from "@testing-library/react";
import { LatLng } from "leaflet";
import React, { PropsWithChildren } from "react";

const mockPutUnwrap = jest.fn();
const mockPutDestination = jest.fn(() => ({ unwrap: mockPutUnwrap }));
let mockCapturedMarkerProps: any = null;
let mockCapturedTooltipProps: any = null;
let mockZoom = 8;
let mockMapEvents: Record<string, () => void> = {};

const mockOpenTooltip = jest.fn();
const mockCloseTooltip = jest.fn();
const mockIsTooltipOpen = jest.fn(() => false);
const mockBindTooltip = jest.fn();
const mockUnbindTooltip = jest.fn(() => ({ bindTooltip: mockBindTooltip }));
let mockLatestMarkerInstance: any = null;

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
          openTooltip: mockOpenTooltip,
          closeTooltip: mockCloseTooltip,
          isTooltipOpen: mockIsTooltipOpen,
          unbindTooltip: mockUnbindTooltip,
          dragging: { _draggable: { finishDrag: mockFinishDrag } },
        };
        mockLatestMarkerInstance = fakeMarker;
        if (typeof ref === "function") {
          ref(fakeMarker);
        } else if (ref && "current" in ref) {
          ref.current = fakeMarker;
        }
        return <>{props.children}</>;
      }
    ),
    Tooltip: (props: any) => {
      mockCapturedTooltipProps = props;
      return null;
    },
    useMap: () => ({ getZoom: () => mockZoom }),
    useMapEvent: (eventName: string, handler: () => void) => {
      mockMapEvents[eventName] = handler;
    },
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
    mockCapturedTooltipProps = null;
    mockLatestMarkerInstance = null;
    mockZoom = 8;
    mockMapEvents = {};
    mockCurrentLatLng = new LatLng(26.0, 56.0);
    mockLastTooltip = "";
    mockPutDestination.mockReset().mockImplementation(() => ({
      unwrap: mockPutUnwrap,
    }));
    mockPutUnwrap.mockReset();
    mockFinishDrag.mockClear();
    mockOpenTooltip.mockClear();
    mockCloseTooltip.mockClear();
    mockIsTooltipOpen.mockReset().mockReturnValue(false);
    mockBindTooltip.mockClear();
    mockUnbindTooltip.mockReset().mockImplementation(() => ({
      bindTooltip: mockBindTooltip,
    }));
  });

  it("preserves WP-1 0-based tooltip numbering, hover-only tooltip, and draggable={waypoint.is_movable}", () => {
    const { rerender } = renderWithProviders(
      <WaypointMarker number={3} waypoint={baseWaypoint} flight={baseFlight} />
    );
    expect(mockCapturedMarkerProps.draggable).toBe(true);
    expect(mockCapturedTooltipProps.permanent).toBe(false);
    expect(mockLastTooltip).toContain("2 NAV1");
    expect(mockLastTooltip).toContain("20000 ft MSL");
    expect(mockOpenTooltip).not.toHaveBeenCalled();

    rerender(
      <WaypointMarker
        number={3}
        waypoint={{ ...baseWaypoint, is_movable: false }}
        flight={baseFlight}
      />
    );
    expect(mockCapturedMarkerProps.draggable).toBe(false);
    expect(mockOpenTooltip).not.toHaveBeenCalled();
  });

  it("never opens waypoint tooltips on map zoom (including 8 <-> 9) and closes open hover tooltips on zoomstart", () => {
    const { rerender } = renderWithProviders(
      <WaypointMarker number={2} waypoint={baseWaypoint} flight={baseFlight} />
    );

    // Simulate zooming across 8 -> 9 -> 10 -> 8 -> 7 -> 9 with React re-renders
    for (const nextZoom of [9, 10, 8, 7, 9]) {
      act(() => {
        mockMapEvents["zoomstart"]?.();
      });
      mockZoom = nextZoom;
      act(() => {
        mockMapEvents["zoomend"]?.();
      });
      rerender(
        <WaypointMarker
          number={2}
          waypoint={{ ...baseWaypoint, timing: `TOT 12:30:0${nextZoom % 10}` }}
          flight={baseFlight}
        />
      );
    }

    expect(mockOpenTooltip).not.toHaveBeenCalled();
    expect(mockUnbindTooltip).not.toHaveBeenCalled();
    expect(mockBindTooltip).not.toHaveBeenCalled();
    expect(mockCloseTooltip).toHaveBeenCalledTimes(5);
    expect(mockMapEvents["zoomend"]).toBeUndefined();
  });

  it("does not close the live drag tooltip if zoomstart fires while actively dragging", () => {
    renderWithProviders(
      <WaypointMarker
        number={2}
        waypoint={baseWaypoint}
        flight={baseFlight}
        prevPosition={{ lat: 25.0, lng: 56.0 }}
        nextPosition={{ lat: 27.0, lng: 56.0 }}
      />
    );

    act(() => {
      mockCapturedMarkerProps.eventHandlers.dragstart({
        target: mockLatestMarkerInstance,
      });
    });
    expect(mockOpenTooltip).toHaveBeenCalledTimes(1);
    mockCloseTooltip.mockClear();

    act(() => {
      mockMapEvents["zoomstart"]?.();
    });
    expect(mockCloseTooltip).not.toHaveBeenCalled();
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
      openTooltip: mockOpenTooltip,
      closeTooltip: mockCloseTooltip,
      isTooltipOpen: mockIsTooltipOpen,
      dragging: { _draggable: { finishDrag: mockFinishDrag } },
    };

    act(() => {
      mockCapturedMarkerProps.eventHandlers.dragstart({ target: fakeMarker });
    });
    expect(mockOpenTooltip).toHaveBeenCalledTimes(1);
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
    expect(mockCloseTooltip).toHaveBeenCalled();
    expect(mockFinishDrag).toHaveBeenCalledWith(true);

    // Even if Leaflet subsequently fires dragend, API MUST NOT be called.
    await act(async () => {
      await mockCapturedMarkerProps.eventHandlers.dragend({ target: fakeMarker });
    });
    expect(mockPutDestination).not.toHaveBeenCalled();
  });

  it("closes tooltip cleanly on successful dragend", async () => {
    mockPutUnwrap.mockResolvedValueOnce(undefined);
    renderWithProviders(
      <WaypointMarker number={2} waypoint={baseWaypoint} flight={baseFlight} />
    );

    const fakeMarker = {
      getLatLng: jest.fn(() => mockCurrentLatLng),
      setLatLng: jest.fn(),
      setTooltipContent: jest.fn((content: string) => {
        mockLastTooltip = content;
      }),
      openTooltip: mockOpenTooltip,
      closeTooltip: mockCloseTooltip,
      isTooltipOpen: mockIsTooltipOpen,
      dragging: { _draggable: { finishDrag: mockFinishDrag } },
    };

    act(() => {
      mockCapturedMarkerProps.eventHandlers.dragstart({ target: fakeMarker });
    });
    mockCurrentLatLng = new LatLng(26.2, 56.2);
    await act(async () => {
      await mockCapturedMarkerProps.eventHandlers.dragend({ target: fakeMarker });
    });

    expect(mockPutDestination).toHaveBeenCalledTimes(1);
    expect(mockCloseTooltip).toHaveBeenCalled();
    expect(mockLastTooltip).toContain("1 NAV1");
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
      openTooltip: mockOpenTooltip,
      closeTooltip: mockCloseTooltip,
      isTooltipOpen: mockIsTooltipOpen,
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
    expect(mockCloseTooltip).toHaveBeenCalled();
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
      openTooltip: mockOpenTooltip,
      closeTooltip: mockCloseTooltip,
      isTooltipOpen: mockIsTooltipOpen,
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
