/**
 * Layout of a small computation graph: where every node sits and how every
 * edge bends. A pure function of the graph and the available width, so it
 * can be tested without a browser.
 *
 * Nodes are arranged in levels along the direction of the forward pass and in
 * lanes across it. Wide boxes flow left to right; narrow ones (phones) flow
 * top to bottom, so text never has to shrink.
 */

export interface LayoutInput {
  id: number;
  parents: readonly number[];
}

export type Point = [number, number];
/** Cubic Bézier: start, two control points, end. */
export type Curve = [Point, Point, Point, Point];

export interface PlacedNode {
  id: number;
  /** Position along the forward direction: 0 for the earliest column (or row). */
  level: number;
  /** Position across it. May be fractional: a node sits between its parents. */
  lane: number;
  /** Center, in pixels. */
  x: number;
  y: number;
}

export interface PlacedEdge {
  /** Parent (where the value comes from). */
  from: number;
  /** Child (the operation that uses it). */
  to: number;
  /** Index of `from` among the child's parents (the same value can feed a node twice). */
  slot: number;
  /** From the parent's output side to the child's input side. */
  curve: Curve;
}

export interface GraphLayout {
  orientation: 'horizontal' | 'vertical';
  width: number;
  height: number;
  nodeW: number;
  nodeH: number;
  nodes: PlacedNode[];
  edges: PlacedEdge[];
}

export interface LayoutOptions {
  /** Force an orientation instead of choosing by width. */
  orientation?: 'horizontal' | 'vertical';
}

const MARGIN = 10;
const H = { nodeW: 82, nodeH: 58, minLevelPitch: 124, maxLevelPitch: 176, lanePitch: 84 };
const V = { nodeW: 74, nodeH: 62, levelPitch: 100, minLanePitch: 80, maxLanePitch: 132 };
/** How far apart two edges sit where they meet the same side of a node. */
const PORT_GAP = 12;
/** Free space kept between a long edge and a node it has to pass. */
const CLEARANCE = 16;

/**
 * Level and lane of every node, in abstract units.
 *
 * Levels: an operation sits one level after its deepest parent. An input sits
 * just before the first operation that uses it, not at the far start, so its
 * edge stays short.
 *
 * Lanes: the main chain of operations stays in a straight line. Inputs that
 * feed the first operations fan out on consecutive lanes; an input that joins
 * the chain later sits to the side of it.
 */
export function assignGrid(
  nodes: readonly LayoutInput[],
  root: number,
): { level: number[]; lane: number[] } {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const isLeaf = (id: number) => byId.get(id)!.parents.length === 0;

  const depth = new Map<number, number>();
  const depthOf = (id: number): number => {
    if (!depth.has(id)) {
      const parents = byId.get(id)!.parents;
      depth.set(id, parents.length ? 1 + Math.max(...parents.map(depthOf)) : 0);
    }
    return depth.get(id)!;
  };
  nodes.forEach((n) => depthOf(n.id));

  const level = new Array<number>(nodes.length).fill(0);
  for (const n of nodes) {
    if (!isLeaf(n.id)) {
      level[n.id] = depthOf(n.id);
      continue;
    }
    const consumers = nodes.filter((m) => m.parents.includes(n.id));
    level[n.id] = consumers.length ? Math.min(...consumers.map((m) => depthOf(m.id))) - 1 : 0;
  }

  const lane = new Array<number>(nodes.length).fill(Number.NaN);
  const placed = (id: number) => !Number.isNaN(lane[id]);
  const mean = (ids: readonly number[]) => ids.reduce((s, id) => s + lane[id], 0) / ids.length;
  let nextLane = 0;

  const place = (id: number): void => {
    if (placed(id)) return;
    const parents = [...new Set(byId.get(id)!.parents)];
    const opParents = parents.filter((p) => !isLeaf(p));
    opParents.forEach(place);
    const newLeaves = parents.filter((p) => isLeaf(p) && !placed(p));

    if (opParents.length === 0) {
      for (const leaf of newLeaves) lane[leaf] = nextLane++;
      lane[id] = mean(parents);
      return;
    }

    lane[id] = mean(opParents);
    newLeaves.forEach((leaf, k) => {
      // To the side of the chain: first below, then above, far enough to miss its neighbors.
      const direction = k % 2 === 0 ? 1 : -1;
      let candidate = lane[id] + direction * 1.5;
      const collides = () =>
        nodes.some(
          (m) =>
            placed(m.id) && level[m.id] === level[leaf] && Math.abs(lane[m.id] - candidate) < 1,
        );
      while (collides()) candidate += direction * 0.5;
      lane[leaf] = candidate;
      nextLane = Math.max(nextLane, Math.ceil(candidate) + 1);
    });
  };
  place(root);
  // Anything the root does not depend on (not the case in the lesson's graphs) goes last.
  for (const n of nodes) if (!placed(n.id)) lane[n.id] = nextLane++;

  const minLane = Math.min(...lane);
  return { level, lane: lane.map((l) => l - minLane) };
}

/** Point at parameter t (0..1) on a cubic Bézier. */
export function bezierPoint(curve: Curve, t: number): Point {
  const u = 1 - t;
  const a = u * u * u;
  const b = 3 * u * u * t;
  const c = 3 * u * t * t;
  const d = t * t * t;
  return [
    a * curve[0][0] + b * curve[1][0] + c * curve[2][0] + d * curve[3][0],
    a * curve[0][1] + b * curve[1][1] + c * curve[2][1] + d * curve[3][1],
  ];
}

/** SVG path data of a curve. */
export function curvePath(curve: Curve): string {
  const p = curve.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`);
  return `M${p[0]}C${p[1]} ${p[2]} ${p[3]}`;
}

/**
 * Places the graph in a box of the given width. The height follows from the
 * graph. Coordinates are pixels with the origin at the top left.
 */
export function layoutGraph(
  nodes: readonly LayoutInput[],
  root: number,
  width: number,
  options: LayoutOptions = {},
): GraphLayout {
  const { level, lane } = assignGrid(nodes, root);
  const levels = Math.max(...level) + 1;
  const laneSpan = Math.max(...lane);

  const fitsHorizontally = width >= 2 * MARGIN + H.nodeW + (levels - 1) * H.minLevelPitch;
  const orientation = options.orientation ?? (fitsHorizontally ? 'horizontal' : 'vertical');
  const horizontal = orientation === 'horizontal';

  const nodeW = horizontal ? H.nodeW : V.nodeW;
  const nodeH = horizontal ? H.nodeH : V.nodeH;
  /** Node size along the forward direction (main) and across it (cross). */
  const mainSize = horizontal ? nodeW : nodeH;
  const crossSize = horizontal ? nodeH : nodeW;

  let mainPitch: number;
  let crossPitch: number;
  if (horizontal) {
    const room = (width - 2 * MARGIN - nodeW) / Math.max(1, levels - 1);
    mainPitch = Math.min(H.maxLevelPitch, Math.max(H.minLevelPitch, room));
    crossPitch = H.lanePitch;
  } else {
    const room = (width - 2 * MARGIN - nodeW) / Math.max(1, laneSpan);
    mainPitch = V.levelPitch;
    crossPitch = Math.min(V.maxLanePitch, Math.max(V.minLanePitch, room));
  }

  // Work in (main, cross) coordinates; turn them into (x, y) at the very end.
  const main = (id: number) => level[id] * mainPitch;
  const cross = (id: number) => lane[id] * crossPitch;

  interface RawEdge {
    from: number;
    to: number;
    slot: number;
    /** Which way a long edge bows around the nodes in its path: -1, 0 (straight) or 1. */
    bow: number;
    /** Cross coordinate the bowed edge must reach to clear what blocks it. */
    bowTarget: number;
    /** The nodes it has to pass. */
    blockers: number[];
  }
  const raw: RawEdge[] = [];
  for (const node of nodes) {
    node.parents.forEach((from, slot) => {
      const edge: RawEdge = { from, to: node.id, slot, bow: 0, bowTarget: 0, blockers: [] };
      // A long edge may run into nodes on the levels it skips. Bow it around them.
      for (const other of nodes) {
        if (other.id === from || other.id === node.id) continue;
        if (level[other.id] <= level[from] || level[other.id] >= level[node.id]) continue;
        const t = (main(other.id) - main(from)) / (main(node.id) - main(from));
        const at = cross(from) + (cross(node.id) - cross(from)) * t;
        if (Math.abs(at - cross(other.id)) < crossSize / 2 + CLEARANCE) {
          edge.blockers.push(other.id);
          const side = at <= cross(other.id) ? -1 : 1;
          const target = cross(other.id) + side * (crossSize / 2 + CLEARANCE);
          if (edge.bow === 0 || side * target > side * edge.bowTarget) {
            edge.bow = side;
            edge.bowTarget = target;
          }
        }
      }
      raw.push(edge);
    });
  }

  // Spread the edges that share a side of a node, ordered so they do not cross on arrival.
  const heading = (edge: RawEdge, other: number, self: number) =>
    edge.bow !== 0 ? edge.bow * 1e6 : cross(other) - cross(self);
  const portOffset = (edges: RawEdge[], edge: RawEdge) =>
    (edges.indexOf(edge) - (edges.length - 1) / 2) * PORT_GAP;
  const outPorts = new Map<number, RawEdge[]>();
  const inPorts = new Map<number, RawEdge[]>();
  for (const edge of raw) {
    outPorts.set(edge.from, [...(outPorts.get(edge.from) ?? []), edge]);
    inPorts.set(edge.to, [...(inPorts.get(edge.to) ?? []), edge]);
  }
  for (const [id, edges] of outPorts)
    edges.sort((a, b) => heading(a, a.to, id) - heading(b, b.to, id));
  for (const [id, edges] of inPorts)
    edges.sort((a, b) => heading(a, a.from, id) - heading(b, b.from, id));

  type MC = [number, number]; // (main, cross)
  const pointMC = (curve: [MC, MC, MC, MC], t: number): MC => {
    const u = 1 - t;
    const w = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t];
    return [
      w.reduce((sum, wk, k) => sum + wk * curve[k][0], 0),
      w.reduce((sum, wk, k) => sum + wk * curve[k][1], 0),
    ];
  };
  /** True when the curve comes closer than half the clearance to one of the given nodes. */
  const hitsAny = (curve: [MC, MC, MC, MC], ids: readonly number[]): boolean => {
    const pad = CLEARANCE / 2;
    for (let i = 0; i <= 32; i++) {
      const [m, c] = pointMC(curve, i / 32);
      for (const id of ids) {
        if (
          Math.abs(m - main(id)) < mainSize / 2 + pad &&
          Math.abs(c - cross(id)) < crossSize / 2 + pad
        ) {
          return true;
        }
      }
    }
    return false;
  };
  const curvesMC = raw.map((edge): [MC, MC, MC, MC] => {
    const m0 = main(edge.from) + mainSize / 2;
    const m3 = main(edge.to) - mainSize / 2;
    const c0 = cross(edge.from) + portOffset(outPorts.get(edge.from)!, edge);
    const c3 = cross(edge.to) + portOffset(inPorts.get(edge.to)!, edge);
    if (edge.bow === 0) {
      const mid = (m0 + m3) / 2;
      return [
        [m0, c0],
        [mid, c0],
        [mid, c3],
        [m3, c3],
      ];
    }
    // Both control points at the same cross coordinate c: the curve's middle is at
    // (c0 + c3) / 8 + 6c / 8. Solve for the c that puts the middle on the target, then
    // push the target further out until the whole curve clears the nodes in its way.
    let target = edge.bowTarget;
    let curve: [MC, MC, MC, MC];
    for (let attempt = 0; ; attempt++) {
      const c = (8 * target - c0 - c3) / 6;
      curve = [
        [m0, c0],
        [m0 + (m3 - m0) / 3, c],
        [m0 + ((m3 - m0) * 2) / 3, c],
        [m3, c3],
      ];
      if (attempt >= 40 || !hitsAny(curve, edge.blockers)) break;
      target += edge.bow * 4;
    }
    return curve;
  });

  // Bounding box of everything, so bowed edges are never clipped.
  let minMain = Infinity;
  let maxMain = -Infinity;
  let minCross = Infinity;
  let maxCross = -Infinity;
  const grow = (m: number, c: number) => {
    minMain = Math.min(minMain, m);
    maxMain = Math.max(maxMain, m);
    minCross = Math.min(minCross, c);
    maxCross = Math.max(maxCross, c);
  };
  for (const n of nodes) {
    grow(main(n.id) - mainSize / 2, cross(n.id) - crossSize / 2);
    grow(main(n.id) + mainSize / 2, cross(n.id) + crossSize / 2);
  }
  for (const curve of curvesMC) {
    for (let i = 0; i <= 16; i++) grow(...pointMC(curve, i / 16));
  }

  const extentMain = maxMain - minMain;
  const extentCross = maxCross - minCross;
  // The graph is centered in the given width; the height is whatever it needs.
  const offsetX = horizontal
    ? Math.max(MARGIN, (width - extentMain) / 2) - minMain
    : Math.max(MARGIN, (width - extentCross) / 2) - minCross;
  const offsetY = MARGIN - (horizontal ? minCross : minMain);
  const toXY = ([m, c]: MC): Point =>
    horizontal ? [m + offsetX, c + offsetY] : [c + offsetX, m + offsetY];

  return {
    orientation,
    width,
    height: (horizontal ? extentCross : extentMain) + 2 * MARGIN,
    nodeW,
    nodeH,
    nodes: nodes.map((n) => {
      const [x, y] = toXY([main(n.id), cross(n.id)]);
      return { id: n.id, level: level[n.id], lane: lane[n.id], x, y };
    }),
    edges: raw.map((edge, i) => ({
      from: edge.from,
      to: edge.to,
      slot: edge.slot,
      curve: curvesMC[i].map(toXY) as Curve,
    })),
  };
}
