import { IadsConnection, Tgo } from "../api/liberationApi";

export interface HoveredIadsConnection {
  id: string;
  node: string;
  connected: string;
}

const ROLE_LABELS: Record<string, string> = {
  Sam: "SAM",
  SamAsEwr: "LORAD / SAM-EWR",
  Ewr: "EWR",
  CommandCenter: "Command Center",
  ConnectionNode: "Comms Node",
  PowerSource: "Power Source",
  PD: "Point Defense",
  NoBehavior: "Unit",
};

export function formatIadsRole(role: string | null | undefined): string {
  if (!role) {
    return "Node";
  }
  return ROLE_LABELS[role] ?? role;
}

export function describeIadsConnection(
  conn: IadsConnection,
  tgosById: Record<string, Tgo | undefined>
): { linkType: string; endpoints: string; status: string } {
  const nodeTgo = tgosById[conn.node];
  const connectedTgo = tgosById[conn.connected];

  const srcName = conn.node_name ?? nodeTgo?.name ?? "Unknown node";
  const dstName = conn.connected_name ?? connectedTgo?.name ?? "Unknown node";
  const srcRole = formatIadsRole(conn.node_role);
  const dstRole = formatIadsRole(conn.connected_role);

  let linkType = "Communication Link";
  if (conn.is_power || conn.node_role === "PowerSource" || conn.connected_role === "PowerSource") {
    linkType = "Power Link";
  } else if (conn.node_role === "PD" || conn.connected_role === "PD") {
    linkType = "Point Defense Link";
  } else if (conn.node_role === "CommandCenter" || conn.connected_role === "CommandCenter") {
    linkType = "Command Link";
  } else if (conn.node_role === "ConnectionNode" || conn.connected_role === "ConnectionNode") {
    linkType = "Comms Relay Link";
  } else if (
    (conn.node_role === "Ewr" && conn.connected_role === "Sam") ||
    (conn.node_role === "Sam" && conn.connected_role === "Ewr") ||
    (conn.node_role === "SamAsEwr" && conn.connected_role === "Sam") ||
    (conn.node_role === "Sam" && conn.connected_role === "SamAsEwr")
  ) {
    linkType = "EWR → SAM Data Link";
  }

  const endpoints =
    conn.node === conn.connected
      ? `${srcName} (${srcRole} → ${dstRole})`
      : `${srcName} (${srcRole}) → ${dstName} (${dstRole})`;

  return {
    linkType,
    endpoints,
    status: conn.active ? "Active" : "Inactive",
  };
}

export function getConnectedIadsNodeIds(
  hoveredEmitterId: string | null,
  hoveredConn: HoveredIadsConnection | null,
  connections: IadsConnection[]
): { connectionIds: Set<string>; nodeIds: Set<string> } {
  const connectionIds = new Set<string>();
  const nodeIds = new Set<string>();

  if (hoveredConn != null) {
    nodeIds.add(hoveredConn.node);
    nodeIds.add(hoveredConn.connected);
    for (const conn of connections) {
      if (
        conn.id === hoveredConn.id ||
        conn.node === hoveredConn.node ||
        conn.connected === hoveredConn.node ||
        conn.node === hoveredConn.connected ||
        conn.connected === hoveredConn.connected
      ) {
        connectionIds.add(conn.id);
        if (conn.id === hoveredConn.id) {
          nodeIds.add(conn.node);
          nodeIds.add(conn.connected);
        }
      }
    }
    return { connectionIds, nodeIds };
  }

  if (hoveredEmitterId != null) {
    for (const conn of connections) {
      if (conn.node === hoveredEmitterId || conn.connected === hoveredEmitterId) {
        connectionIds.add(conn.id);
        nodeIds.add(conn.node);
        nodeIds.add(conn.connected);
      }
    }
  }

  return { connectionIds, nodeIds };
}
