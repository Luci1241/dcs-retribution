import { IadsConnection, Tgo } from "../api/liberationApi";
import { describeIadsConnection, getConnectedIadsNodeIds } from "./iads";

const tgoA: Tgo = {
  id: "a",
  name: "SA-10 ALPHA",
  control_point_name: "CP",
  category: "aa",
  blue: false,
  position: { lat: 26, lng: 56 },
  units: [],
  threat_ranges: [],
  detection_ranges: [],
  dead: false,
  sidc: "",
  mobile: false,
};

const tgoB: Tgo = {
  ...tgoA,
  id: "b",
  name: "COMMS TOWER",
  category: "comms",
};

describe("iads helpers", () => {
  it("describes power, comms, command, PD, and EWR links with graceful fallbacks", () => {
    const powerConn: IadsConnection = {
      id: "c1",
      points: [
        { lat: 0, lng: 0 },
        { lat: 1, lng: 1 },
      ],
      node: "a",
      connected: "b",
      active: true,
      blue: false,
      is_power: true,
      node_name: "SA-10 ALPHA",
      connected_name: "POWER PLANT",
      node_role: "SamAsEwr",
      connected_role: "PowerSource",
    };
    expect(describeIadsConnection(powerConn, { a: tgoA })).toEqual({
      linkType: "Power Link",
      endpoints: "SA-10 ALPHA (LORAD / SAM-EWR) → POWER PLANT (Power Source)",
      status: "Active",
    });

    const missingConn: IadsConnection = {
      id: "c2",
      points: [],
      node: "missing-1",
      connected: "missing-2",
      active: false,
      blue: false,
      is_power: false,
    };
    expect(describeIadsConnection(missingConn, {})).toEqual({
      linkType: "Communication Link",
      endpoints: "Unknown node (Node) → Unknown node (Node)",
      status: "Inactive",
    });
  });

  it("collects connected nodes and links when hovering an emitter or link", () => {
    const conns: IadsConnection[] = [
      {
        id: "c1",
        points: [],
        node: "a",
        connected: "b",
        active: true,
        blue: false,
        is_power: false,
      },
      {
        id: "c2",
        points: [],
        node: "b",
        connected: "c",
        active: true,
        blue: false,
        is_power: false,
      },
      {
        id: "c3",
        points: [],
        node: "x",
        connected: "y",
        active: true,
        blue: false,
        is_power: false,
      },
    ];

    const fromEmitter = getConnectedIadsNodeIds("a", null, conns);
    expect(Array.from(fromEmitter.connectionIds)).toEqual(["c1"]);
    expect(Array.from(fromEmitter.nodeIds).sort()).toEqual(["a", "b"]);

    const fromLink = getConnectedIadsNodeIds(
      null,
      { id: "c1", node: "a", connected: "b" },
      conns
    );
    expect(Array.from(fromLink.connectionIds).sort()).toEqual(["c1", "c2"]);
    expect(Array.from(fromLink.nodeIds).sort()).toEqual(["a", "b"]);
    expect(tgoB.id).toBe("b");
  });
});
