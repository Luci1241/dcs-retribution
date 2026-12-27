import { renderWithProviders } from "../../testutils";
import AirDefenseRangeLayer, { colorFor } from "./AirDefenseRangeLayer";
import { PropsWithChildren } from "react";

const mockLayerGroup = jest.fn();
const mockCircle = jest.fn();
const mockCircleMarker = jest.fn();
const mockTooltip = jest.fn();
jest.mock("react-leaflet", () => ({
  LayerGroup: (props: PropsWithChildren<any>) => {
    mockLayerGroup(props);
    return <>{props.children}</>;
  },
  Circle: (props: PropsWithChildren<any>) => {
    mockCircle(props);
    return <>{props.children}</>;
  },
  CircleMarker: (props: any) => {
    mockCircleMarker(props);
    return null;
  },
  Tooltip: (props: PropsWithChildren<any>) => {
    mockTooltip(props);
    return <>{props.children}</>;
  },
}));

describe("colorFor", () => {
  it("has a unique color for each configuration", () => {
    const params = [
      [false, false],
      [false, true],
      [true, false],
      [true, true],
    ];
    var colors = new Set<string>();
    for (const [blue, detection] of params) {
      colors.add(colorFor(blue, detection));
    }
    expect(colors.size).toEqual(4);
  });
});

describe("AirDefenseRangeLayer", () => {
  it("draws nothing when there are no TGOs", () => {
    renderWithProviders(<AirDefenseRangeLayer blue={true} />);
    expect(mockLayerGroup).toHaveBeenCalledTimes(1);
    expect(mockCircle).not.toHaveBeenCalled();
  });

  it("does not draw wrong range types", () => {
    renderWithProviders(<AirDefenseRangeLayer blue={true} />, {
      preloadedState: {
        tgos: {
          tgos: {
            foo: {
              id: "foo",
              name: "Foo",
              control_point_name: "Bar",
              category: "AA",
              blue: false,
              position: {
                lat: 0,
                lng: 0,
              },
              units: [],
              threat_ranges: [],
              detection_ranges: [20],
              dead: false,
              sidc: "",
              mobile: false,
            },
          },
        },
      },
    });
    expect(mockLayerGroup).toHaveBeenCalledTimes(1);
    expect(mockCircle).not.toHaveBeenCalled();
  });

  it("draws threat ranges", () => {
    renderWithProviders(<AirDefenseRangeLayer blue={true} />, {
      preloadedState: {
        tgos: {
          tgos: {
            foo: {
              id: "foo",
              name: "Foo",
              control_point_name: "Bar",
              category: "AA",
              blue: true,
              position: {
                lat: 10,
                lng: 20,
              },
              units: [],
              threat_ranges: [10],
              detection_ranges: [20],
              dead: false,
              sidc: "",
              mobile: false,
            },
          },
        },
      },
    });
    expect(mockLayerGroup).toHaveBeenCalledTimes(1);
    expect(mockCircle).toHaveBeenCalledWith(
      expect.objectContaining({
        center: {
          lat: 10,
          lng: 20,
        },
        radius: 10,
        color: colorFor(true, false),
      })
    );
  });

  it("draws detection ranges", () => {
    renderWithProviders(<AirDefenseRangeLayer blue={true} detection />, {
      preloadedState: {
        tgos: {
          tgos: {
            foo: {
              id: "foo",
              name: "Foo",
              control_point_name: "Bar",
              category: "AA",
              blue: true,
              position: {
                lat: 10,
                lng: 20,
              },
              units: [],
              threat_ranges: [10],
              detection_ranges: [20],
              dead: false,
              sidc: "",
              mobile: false,
            },
          },
        },
      },
    });
    expect(mockLayerGroup).toHaveBeenCalledTimes(1);
    expect(mockCircle).toHaveBeenCalledWith(
      expect.objectContaining({
        center: {
          lat: 10,
          lng: 20,
        },
        radius: 20,
        color: colorFor(true, true),
      })
    );
  });

  it("filters rings by altitude class and drops zero-radius entries", () => {
    mockCircle.mockClear();
    renderWithProviders(<AirDefenseRangeLayer blue={false} />, {
      preloadedState: {
        map: {
          center: { lat: 0, lng: 0 },
          hoveredEmitterId: null,
          hoveredEmitterSource: null,
          highlightEmitters: true,
          samAltitudeFilter: "high",
          hoveredIadsConnection: null,
          contextMenu: null,
        },
        tgos: {
          tgos: {
            lorad: {
              id: "lorad",
              name: "SA-21",
              control_point_name: "CP",
              category: "aa",
              blue: false,
              position: { lat: 26, lng: 56 },
              units: ["0001 | SA-21 LN"],
              threat_ranges: [120 * 1852, 0],
              detection_ranges: [],
              dead: false,
              sidc: "",
              task: ["LORAD", "AntiAir"],
              mobile: false,
            },
            shorad: {
              id: "shorad",
              name: "SA-15",
              control_point_name: "CP",
              category: "aa",
              blue: false,
              position: { lat: 26, lng: 56 },
              units: ["0002 | SA-15 Tor"],
              threat_ranges: [6 * 1852],
              detection_ranges: [],
              dead: false,
              sidc: "",
              task: ["SHORAD", "AntiAir"],
              mobile: false,
            },
          },
        },
      },
    });
    // Only the positive-radius LORAD ring renders (visible + hit ring = 2 Circle calls)
    expect(mockCircle).toHaveBeenCalledTimes(2);
    expect(mockCircle).toHaveBeenCalledWith(
      expect.objectContaining({ radius: 120 * 1852 })
    );
    expect(mockTooltip).toHaveBeenCalled();
  });
});
