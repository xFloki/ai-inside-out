/**
 * Types, layout helpers and edge geometry for `FlowDiagram.svelte`.
 *
 * The helpers place the common shapes, so a lesson rarely writes coordinates by hand:
 *
 *   const ids = ['question', 'embed', 'store', 'answer'];
 *   const nodes = placeNodes(defs, rowLayout(ids, { gap: 1, compact: 2 }));
 *   const edges = chainEdges(ids);
 *
 *   const ring = loopLayout(['think', 'act', 'observe']);
 *   const cycle = chainEdges(['think', 'act', 'observe'], { loop: true, curve: 0.18 });
 *
 * The geometry half (routes, lengths, points along a path) is plain arithmetic
 * with no DOM, so a message's position is a pure function of the time.
 */
import type { ColorKind } from './kinds';

export type FlowSide = 'top' | 'right' | 'bottom' | 'left';
export type FlowShape = 'box' | 'pill' | 'store' | 'actor';

export interface FlowNode {
  id: string;
  label: string;
  /** Second line, in quieter ink: what the box holds or does. */
  sub?: string;
  /** What flows out of the node. Colours the tab, and the node when it is active. */
  kind?: ColorKind;
  /** Column of the node's centre, in grid units (one unit is one column; fractions are fine). */
  x: number;
  /** Row of the node's centre, in grid units. */
  y: number;
  /** Width as a multiple of the standard node width. Default 1. */
  w?: number;
  /** "box" a step, "pill" a start or an end, "store" a database, "actor" a person or a program. */
  shape?: FlowShape;
  /** Column in the compact layout used on narrow screens. Give `cx` and `cy` on every node. */
  cx?: number;
  /** Row in the compact layout. */
  cy?: number;
}

export interface FlowEdge {
  from: string;
  to: string;
  /** Printed at the middle of the edge when there is room for it. */
  label?: string;
  kind?: ColorKind;
  dashed?: boolean;
  /**
   * Bend the edge into an arc: the height of the arc as a fraction of the distance, to the left
   * of the direction of travel. Give both edges of an A ⇄ B pair the same value to get a lens.
   */
  curve?: number;
  /** Side of `from` the edge leaves. Default: the side that faces `to`. */
  fromSide?: FlowSide;
  /** Side of `to` the edge enters. */
  toSide?: FlowSide;
}

export interface FlowMessage {
  /** Index into `edges`, or the [from, to] ids of the edge to travel. */
  edge: number | readonly [from: string, to: string];
  /** Time at which the message leaves, in the same unit as the diagram's `t`. */
  at: number;
  /** How long it travels. Default 1. */
  duration?: number;
  label?: string;
  /** Default: the edge's kind, else the kind of the node it leaves. */
  kind?: ColorKind;
}

export interface FlowPos {
  x: number;
  y: number;
  cx?: number;
  cy?: number;
}

export interface RowLayoutOptions {
  /** Distance between neighbours in grid units. Default 1. */
  gap?: number;
  /** Start a new row after this many nodes. Rows alternate direction, like a snake. */
  wrap?: number;
  /** Distance between rows. Default 1. */
  rowGap?: number;
  /**
   * Columns of the compact (narrow screen) layout, also a snake. Default 2. Pass 1 for a single
   * column, or 0 for no compact layout (the diagram then turns a row into a column by itself).
   */
  compact?: number;
}

function snake(
  count: number,
  perRow: number,
  gap: number,
  rowGap: number,
): { x: number; y: number }[] {
  const n = Math.max(1, Math.floor(perRow));
  return Array.from({ length: count }, (_, i) => {
    const row = Math.floor(i / n);
    const col = i % n;
    return { x: (row % 2 === 0 ? col : n - 1 - col) * gap, y: row * rowGap };
  });
}

/** Nodes side by side, in reading order: a pipeline. */
export function rowLayout(
  ids: readonly string[],
  options: RowLayoutOptions = {},
): Record<string, FlowPos> {
  const { gap = 1, wrap = ids.length, rowGap = 1, compact = 2 } = options;
  const wide = snake(ids.length, wrap || ids.length, gap, rowGap);
  const narrow = compact > 0 ? snake(ids.length, compact, 1, 1) : null;
  const out: Record<string, FlowPos> = {};
  ids.forEach((id, i) => {
    out[id] = narrow ? { ...wide[i], cx: narrow[i].x, cy: narrow[i].y } : wide[i];
  });
  return out;
}

export interface LoopLayoutOptions {
  /** Horizontal radius in grid units. Default grows with the number of nodes. */
  rx?: number;
  /** Vertical radius in grid units. */
  ry?: number;
  /** Go round anticlockwise. */
  reverse?: boolean;
}

/**
 * Nodes around a loop, clockwise from the top (from the left for two nodes, from the top left
 * for four): think → act → observe → think.
 */
export function loopLayout(
  ids: readonly string[],
  options: LoopLayoutOptions = {},
): Record<string, FlowPos> {
  const n = ids.length;
  const rx = options.rx ?? Math.max(0.75, n / 5);
  const ry = options.ry ?? (n <= 2 ? 0 : Math.max(0.6, n / 6));
  const start = -Math.PI / 2 - (n % 2 === 0 ? Math.PI / n : 0);
  const turn = options.reverse ? -1 : 1;
  const out: Record<string, FlowPos> = {};
  ids.forEach((id, i) => {
    const a = start + (turn * i * 2 * Math.PI) / Math.max(1, n);
    out[id] = { x: round3(rx * Math.cos(a)), y: round3(ry * Math.sin(a)) };
  });
  return out;
}

/** Adds the positions of a layout to node definitions written without coordinates. */
export function placeNodes(
  defs: readonly Omit<FlowNode, 'x' | 'y' | 'cx' | 'cy'>[],
  layout: Record<string, FlowPos>,
): FlowNode[] {
  return defs.map((def) => ({ ...def, ...(layout[def.id] ?? { x: 0, y: 0 }) }));
}

/** Edges from each id to the next; with `loop`, also from the last back to the first. */
export function chainEdges(
  ids: readonly string[],
  options: { loop?: boolean } & Omit<FlowEdge, 'from' | 'to'> = {},
): FlowEdge[] {
  const { loop = false, ...rest } = options;
  const out: FlowEdge[] = [];
  for (let i = 0; i + 1 < ids.length; i++) out.push({ from: ids[i], to: ids[i + 1], ...rest });
  if (loop && ids.length > 1) out.push({ from: ids[ids.length - 1], to: ids[0], ...rest });
  return out;
}

const round3 = (v: number) => Math.round(v * 1000) / 1000;

/* ── Geometry ─────────────────────────────────────────────────────────── */

export interface Pt {
  x: number;
  y: number;
}

/** A box by its top left corner. */
export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** An edge as drawn: a polyline, with what is needed to walk along it. */
export interface EdgePath {
  pts: Pt[];
  /** Length from the start to each point. */
  cum: number[];
  len: number;
  /** The edge runs more across than down: decides where a travelling label sits. */
  horizontal: boolean;
  /** How far the middle of the path lies below (+) or above (−) the straight line between its ends. */
  bulge: number;
  /** The same sideways: right (+) or left (−) of that line. */
  bulgeX: number;
}

const isHorizontal = (side: FlowSide) => side === 'left' || side === 'right';
const NORMAL: Record<FlowSide, Pt> = {
  top: { x: 0, y: -1 },
  right: { x: 1, y: 0 },
  bottom: { x: 0, y: 1 },
  left: { x: -1, y: 0 },
};

export const centreOf = (r: Rect): Pt => ({ x: r.x + r.w / 2, y: r.y + r.h / 2 });

/** The side as seen after swapping x and y (a row turned into a column). */
export function transposeSide(side: FlowSide): FlowSide {
  return ({ top: 'left', left: 'top', bottom: 'right', right: 'bottom' } as const)[side];
}

/** Middle of a side of a box, moved along the side by `offset`. */
export function sidePoint(r: Rect, side: FlowSide, offset = 0): Pt {
  const c = centreOf(r);
  switch (side) {
    case 'top':
      return { x: c.x + offset, y: r.y };
    case 'bottom':
      return { x: c.x + offset, y: r.y + r.h };
    case 'left':
      return { x: r.x, y: c.y + offset };
    default:
      return { x: r.x + r.w, y: c.y + offset };
  }
}

/** The pair of sides that face each other for an edge from box a to box b. */
export function autoSides(a: Rect, b: Rect): [FlowSide, FlowSide] {
  const ca = centreOf(a);
  const cb = centreOf(b);
  const dx = cb.x - ca.x;
  const dy = cb.y - ca.y;
  const gapX = Math.abs(dx) - (a.w + b.w) / 2;
  const gapY = Math.abs(dy) - (a.h + b.h) / 2;
  const across = gapX > 0 ? gapY <= 0 || gapX >= gapY : gapY <= 0 && Math.abs(dx) >= Math.abs(dy);
  if (across) return dx >= 0 ? ['right', 'left'] : ['left', 'right'];
  return dy >= 0 ? ['bottom', 'top'] : ['top', 'bottom'];
}

/** A free lane between two spans on one axis, or null when they overlap. */
function laneBetween(a0: number, a1: number, b0: number, b1: number): number | null {
  if (a1 + 8 <= b0) return (a1 + b0) / 2;
  if (b1 + 8 <= a0) return (b1 + a0) / 2;
  return null;
}

/** How far an edge travels straight out of a box before it turns. */
const STUB = 22;
/** How far outside the boxes an edge runs when it goes round them: clear of a travelling label. */
const LANE = 34;

/** Corner points of a right-angled route from p0 (leaving side s0 of a) to p1 (entering side s1 of b). */
export function orthogonalRoute(
  p0: Pt,
  s0: FlowSide,
  p1: Pt,
  s1: FlowSide,
  a: Rect,
  b: Rect,
): Pt[] {
  const h0 = isHorizontal(s0);
  const h1 = isHorizontal(s1);
  if (h0 && h1) {
    if (s0 !== s1) {
      const facing = s0 === 'right' ? p1.x >= p0.x : p1.x <= p0.x;
      if (facing) {
        if (Math.abs(p0.y - p1.y) < 0.5) return [p0, p1];
        const mx = (p0.x + p1.x) / 2;
        return [p0, { x: mx, y: p0.y }, { x: mx, y: p1.y }, p1];
      }
      const x0 = p0.x + NORMAL[s0].x * STUB;
      const x1 = p1.x + NORMAL[s1].x * STUB;
      const lane =
        laneBetween(a.y, a.y + a.h, b.y, b.y + b.h) ?? Math.max(a.y + a.h, b.y + b.h) + STUB;
      return [
        p0,
        { x: x0, y: p0.y },
        { x: x0, y: lane },
        { x: x1, y: lane },
        { x: x1, y: p1.y },
        p1,
      ];
    }
    const ex = s0 === 'right' ? Math.max(a.x + a.w, b.x + b.w) + STUB : Math.min(a.x, b.x) - STUB;
    return [p0, { x: ex, y: p0.y }, { x: ex, y: p1.y }, p1];
  }
  if (!h0 && !h1) {
    if (s0 !== s1) {
      const facing = s0 === 'bottom' ? p1.y >= p0.y : p1.y <= p0.y;
      if (facing) {
        if (Math.abs(p0.x - p1.x) < 0.5) return [p0, p1];
        const my = (p0.y + p1.y) / 2;
        return [p0, { x: p0.x, y: my }, { x: p1.x, y: my }, p1];
      }
      const y0 = p0.y + NORMAL[s0].y * STUB;
      const y1 = p1.y + NORMAL[s1].y * STUB;
      const lane =
        laneBetween(a.x, a.x + a.w, b.x, b.x + b.w) ?? Math.max(a.x + a.w, b.x + b.w) + STUB;
      return [
        p0,
        { x: p0.x, y: y0 },
        { x: lane, y: y0 },
        { x: lane, y: y1 },
        { x: p1.x, y: y1 },
        p1,
      ];
    }
    const ey = s0 === 'bottom' ? Math.max(a.y + a.h, b.y + b.h) + LANE : Math.min(a.y, b.y) - LANE;
    return [p0, { x: p0.x, y: ey }, { x: p1.x, y: ey }, p1];
  }
  // One side is horizontal and the other vertical: a single corner.
  return h0 ? [p0, { x: p1.x, y: p0.y }, p1] : [p0, { x: p0.x, y: p1.y }, p1];
}

/** Replaces each corner of a polyline with a short arc, as points. */
export function roundCorners(pts: readonly Pt[], radius = 8): Pt[] {
  if (pts.length < 3) return pts.slice();
  const out: Pt[] = [pts[0]];
  for (let i = 1; i < pts.length - 1; i++) {
    const p = pts[i];
    const a = pts[i - 1];
    const b = pts[i + 1];
    const la = Math.hypot(a.x - p.x, a.y - p.y);
    const lb = Math.hypot(b.x - p.x, b.y - p.y);
    const r = Math.min(radius, la / 2, lb / 2);
    if (r < 1) {
      out.push(p);
      continue;
    }
    const s = { x: p.x + ((a.x - p.x) * r) / la, y: p.y + ((a.y - p.y) * r) / la };
    const e = { x: p.x + ((b.x - p.x) * r) / lb, y: p.y + ((b.y - p.y) * r) / lb };
    for (let k = 0; k <= 4; k++) out.push(quadratic(s, p, e, k / 4));
  }
  out.push(pts[pts.length - 1]);
  return out;
}

function quadratic(a: Pt, c: Pt, b: Pt, t: number): Pt {
  const u = 1 - t;
  return {
    x: u * u * a.x + 2 * u * t * c.x + t * t * b.x,
    y: u * u * a.y + 2 * u * t * c.y + t * t * b.y,
  };
}

function cubic(a: Pt, c1: Pt, c2: Pt, b: Pt, t: number): Pt {
  const u = 1 - t;
  return {
    x: u * u * u * a.x + 3 * u * u * t * c1.x + 3 * u * t * t * c2.x + t * t * t * b.x,
    y: u * u * u * a.y + 3 * u * u * t * c1.y + 3 * u * t * t * c2.y + t * t * t * b.y,
  };
}

/** Where the ray from the centre of a box towards a point leaves the box. */
export function boundaryToward(r: Rect, target: Pt): Pt {
  const c = centreOf(r);
  const dx = target.x - c.x;
  const dy = target.y - c.y;
  if (Math.abs(dx) < 1e-6 && Math.abs(dy) < 1e-6) return { x: c.x, y: r.y };
  const k = Math.min(
    Math.abs(dx) > 1e-6 ? r.w / 2 / Math.abs(dx) : Infinity,
    Math.abs(dy) > 1e-6 ? r.h / 2 / Math.abs(dy) : Infinity,
  );
  return { x: c.x + dx * k, y: c.y + dy * k };
}

/**
 * An arc from box a to box b. `curve` is the height of the arc as a fraction of the distance,
 * to the left of the direction of travel. With p0 and p1 the arc joins those points; without,
 * it leaves and enters the boxes where it meets their outlines.
 */
export function curveRoute(a: Rect, b: Rect, curve: number, p0?: Pt, p1?: Pt): Pt[] {
  const from = p0 ?? centreOf(a);
  const to = p1 ?? centreOf(b);
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  const d = Math.hypot(dx, dy) || 1;
  const ctrl = {
    x: (from.x + to.x) / 2 + (dy / d) * curve * d * 2,
    y: (from.y + to.y) / 2 - (dx / d) * curve * d * 2,
  };
  const start = p0 ?? boundaryToward(a, ctrl);
  const end = p1 ?? boundaryToward(b, ctrl);
  const steps = Math.round(Math.min(64, Math.max(14, d / 6)));
  return Array.from({ length: steps + 1 }, (_, i) => quadratic(start, ctrl, end, i / steps));
}

/** A loop that leaves a box and comes back to the same side: the node talks to itself. */
export function selfLoop(r: Rect, side: FlowSide = 'top'): Pt[] {
  const n = NORMAL[side];
  const along = { x: -n.y, y: n.x };
  const mid = sidePoint(r, side);
  const reach = 14;
  const start = { x: mid.x - along.x * reach, y: mid.y - along.y * reach };
  const end = { x: mid.x + along.x * reach, y: mid.y + along.y * reach };
  const c1 = { x: start.x + n.x * 36 - along.x * 20, y: start.y + n.y * 36 - along.y * 20 };
  const c2 = { x: end.x + n.x * 36 + along.x * 20, y: end.y + n.y * 36 + along.y * 20 };
  return Array.from({ length: 25 }, (_, i) => cubic(start, c1, c2, end, i / 24));
}

/** Measures a polyline so it can be walked by length. */
export function measurePath(pts: Pt[]): EdgePath {
  const cum = [0];
  for (let i = 1; i < pts.length; i++) {
    cum.push(cum[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y));
  }
  const len = cum[cum.length - 1];
  const first = pts[0];
  const last = pts[pts.length - 1];
  const path: EdgePath = { pts, cum, len, horizontal: true, bulge: 0, bulgeX: 0 };
  const mid = pointAt(path, len / 2);
  path.horizontal = Math.abs(last.x - first.x) >= Math.abs(last.y - first.y);
  path.bulge = mid.y - (first.y + last.y) / 2;
  path.bulgeX = mid.x - (first.x + last.x) / 2;
  return path;
}

/** The point at distance s from the start of a path. */
export function pointAt(path: EdgePath, s: number): Pt {
  const { pts, cum, len } = path;
  if (pts.length === 1 || s <= 0) return pts[0];
  if (s >= len) return pts[pts.length - 1];
  let i = 1;
  while (i < cum.length - 1 && cum[i] < s) i++;
  const span = cum[i] - cum[i - 1] || 1;
  const t = (s - cum[i - 1]) / span;
  return {
    x: pts[i - 1].x + (pts[i].x - pts[i - 1].x) * t,
    y: pts[i - 1].y + (pts[i].y - pts[i - 1].y) * t,
  };
}

/** The part of a path between two distances, as points. */
export function slicePath(path: EdgePath, from: number, to: number): Pt[] {
  const a = Math.max(0, from);
  const b = Math.min(path.len, to);
  const out: Pt[] = [pointAt(path, a)];
  for (let i = 0; i < path.pts.length; i++) {
    if (path.cum[i] > a && path.cum[i] < b) out.push(path.pts[i]);
  }
  out.push(pointAt(path, b));
  return out;
}

/** True when a polyline comes within `margin` of a box. Exact for right-angled routes. */
export function crossesRect(pts: readonly Pt[], r: Rect, margin = 0): boolean {
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1];
    const b = pts[i];
    if (
      Math.min(a.x, b.x) < r.x + r.w + margin &&
      Math.max(a.x, b.x) > r.x - margin &&
      Math.min(a.y, b.y) < r.y + r.h + margin &&
      Math.max(a.y, b.y) > r.y - margin
    ) {
      return true;
    }
  }
  return false;
}

export function rectsOverlap(a: Rect, b: Rect, margin = 0): boolean {
  return (
    a.x < b.x + b.w + margin &&
    a.x + a.w > b.x - margin &&
    a.y < b.y + b.h + margin &&
    a.y + a.h > b.y - margin
  );
}

/** SVG path data for a polyline. */
export function toPathData(pts: readonly Pt[]): string {
  return pts.map((p, i) => `${i ? 'L' : 'M'}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join('');
}

/** Breaks text into lines of at most `max` characters, at spaces where it can. */
export function wrapText(text: string, max: number, maxLines = 3): string[] {
  const limit = Math.max(3, Math.floor(max));
  const lines: string[] = [];
  let current = '';
  for (let word of text.split(/\s+/).filter(Boolean)) {
    while (word.length > limit) {
      if (current) {
        lines.push(current);
        current = '';
      }
      lines.push(word.slice(0, limit));
      word = word.slice(limit);
    }
    if (!current) current = word;
    else if (current.length + 1 + word.length <= limit) current += ` ${word}`;
    else {
      lines.push(current);
      current = word;
    }
  }
  if (current) lines.push(current);
  if (lines.length <= maxLines) return lines.length ? lines : [''];
  const kept = lines.slice(0, maxLines);
  const last = kept[maxLines - 1];
  kept[maxLines - 1] = `${last.slice(0, Math.max(1, limit - 1)).trimEnd()}…`;
  return kept;
}
