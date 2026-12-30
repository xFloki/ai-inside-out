<!--
  FlowDiagram: boxes, arrows, and messages that travel along the arrows.
  Pipelines (RAG), loops (an agent thinking, acting, observing) and
  protocols between a few parties.

    <FlowDiagram label="A RAG pipeline" {nodes} {edges}
                 messages={[{ edge: ['embed', 'store'], at: 1.2, duration: 0.8, label: 'query vector' }]}
                 t={tl.t} active={['store']} done={['question', 'embed']} bind:selected />

  Nodes sit on a grid (x is the column, y the row, fractions allowed) and the
  diagram fits the grid to its width; `rowLayout`, `loopLayout`, `placeNodes`
  and `chainEdges` from `flow-layout.ts` cover the common shapes. On a narrow
  screen it uses the nodes' compact coordinates (`cx`, `cy`) when they have
  them, and otherwise turns a row that no longer fits into a column.

  The picture is a function of the props: a message is on its edge while
  `at ≤ t < at + duration`, and `active` / `done` light up the stages, so a
  Scene drives the whole diagram from its timeline. Tab moves through the
  nodes and Enter selects.
-->
<script module lang="ts">
  import type {
    FlowEdge,
    FlowMessage,
    FlowNode,
    FlowShape,
    Pt,
    Rect,
    EdgePath,
  } from './flow-layout';

  export type { FlowEdge, FlowMessage, FlowNode } from './flow-layout';

  /** Node width as a fraction of the distance between two columns. */
  const NODE_SHARE = 0.78;
  /** Largest distance between two columns, so three boxes on a wide screen do not drift apart. */
  const COLUMN_MAX = 224;
  const NODE_MIN = 56;
  const NODE_MAX = 176;
  /** Below this node width the diagram changes layout: compact coordinates, or a row turned into a column. */
  const NODE_READABLE = 88;
  /** Free space between two rows: room for an arrow and a travelling label. */
  const ROW_GAP = 46;
  const PAD = 10;
  const TAG_H = 20;
  /** Opacity of edges that do not touch the node in focus. */
  const DIM = 0.3;

  interface Placed {
    node: FlowNode;
    shape: FlowShape;
    rect: Rect;
    lines: string[];
    sub: string[];
  }
  interface Routed {
    index: number;
    edge: FlowEdge;
    path: EdgePath;
    /** Path data of the whole edge, and of the edge without the part under the arrowhead. */
    full: string;
    shaft: string;
    head: string;
    label: { x: number; y: number; w: number; text: string } | null;
  }
  interface Layout {
    placed: Placed[];
    routed: (Routed | null)[];
    height: number;
    fs: number;
    fsSub: number;
    /** A node at its readable minimum: the caller may want to turn the row. */
    cramped: boolean;
  }

  const union = (
    b: { x0: number; y0: number; x1: number; y1: number },
    x: number,
    y: number,
    m = 0,
  ) => {
    b.x0 = Math.min(b.x0, x - m);
    b.y0 = Math.min(b.y0, y - m);
    b.x1 = Math.max(b.x1, x + m);
    b.y1 = Math.max(b.y1, y + m);
  };
</script>

<script lang="ts">
  import { clamp, easeInOut } from '@core/math';
  import { ElementSize } from './chart/size.svelte';
  import { kindVar, type ColorKind } from './kinds';
  import {
    autoSides,
    centerOf,
    crossesRect,
    curveRoute,
    measurePath,
    orthogonalRoute,
    pointAt,
    rectsOverlap,
    roundCorners,
    selfLoop,
    sidePoint,
    slicePath,
    toPathData,
    transposeSide,
    wrapText,
    type FlowSide,
  } from './flow-layout';

  interface Props {
    /** Says what is shown, for screen readers. */
    label: string;
    /** The boxes. `x` and `y` are the column and the row of a node's center. */
    nodes: readonly FlowNode[];
    /** The arrows, by node id. */
    edges: readonly FlowEdge[];
    /** Things that travel along edges, each during [at, at + duration). */
    messages?: readonly FlowMessage[];
    /** The current time, in the unit of the messages' `at`. Usually a Timeline's `t`. */
    t?: number;
    /** Ids of the nodes that are lit: the stage that is working now. */
    active?: readonly string[];
    /** Ids of the nodes that are finished: quieter, with a check mark. */
    done?: readonly string[];
    /** Id of the selected node (bindable). Selecting it again clears the selection. */
    selected?: string | null;
    /** Called when a node is selected, and with null when the selection is cleared. */
    onselect?: (id: string | null) => void;
    /** Called when the pointer or the keyboard enters a node, and with null when it leaves. */
    onhover?: (id: string | null) => void;
    /** Height in px. Default: as tall as the rows need. */
    height?: number;
    /** Force the compact layout on or off. Default: on below `compactBelow` when every node has cx and cy. */
    compact?: boolean;
    /** Width in px below which the compact layout is used. */
    compactBelow?: number;
  }

  let {
    label,
    nodes,
    edges,
    messages = [],
    t,
    active = [],
    done = [],
    selected = $bindable(null),
    onselect,
    onhover,
    height,
    compact,
    compactBelow = 560,
  }: Props = $props();

  const box = new ElementSize(640, 240);
  const W = $derived(box.width);
  let hot = $state<string | null>(null);

  const hasCompact = $derived(
    nodes.length > 0 && nodes.every((n) => n.cx !== undefined && n.cy !== undefined),
  );
  const useCompact = $derived(hasCompact && (compact ?? W < compactBelow));

  function edgeIndexOf(ref: FlowMessage['edge']): number {
    if (typeof ref === 'number') return ref;
    return edges.findIndex((e) => e.from === ref[0] && e.to === ref[1]);
  }

  const tagWidth = (text: string, fs: number) => Math.ceil(text.length * fs * 0.6) + 28;

  /** Where the label of a travelling message sits when its dot is at distance s along the path. */
  function tagBox(
    path: EdgePath,
    s: number,
    w: number,
    a: Rect,
    b: Rect,
  ): { left: number; top: number; dot: Pt; side: 'above' | 'below' | 'beside' } {
    const dot = pointAt(path, s);
    if (!path.horizontal) {
      return {
        left: path.bulgeX < -4 ? dot.x - 13 - w : dot.x + 13,
        top: dot.y - TAG_H / 2,
        dot,
        side: 'beside',
      };
    }
    if (path.bulge > 4) {
      return {
        left: dot.x - w / 2,
        top: Math.max(dot.y + 11, a.y + a.h + 6, b.y + b.h + 6),
        dot,
        side: 'below',
      };
    }
    return {
      left: dot.x - w / 2,
      top: Math.min(dot.y - 11, a.y - 6, b.y - 6) - TAG_H,
      dot,
      side: 'above',
    };
  }

  /** Lays the diagram out for a width. Pure arithmetic: no DOM is measured. */
  function build(width: number, compactCoords: boolean, transposed: boolean): Layout {
    if (nodes.length === 0) {
      return {
        placed: [],
        routed: [],
        height: height ?? 2 * PAD,
        fs: 13,
        fsSub: 12,
        cramped: false,
      };
    }
    const avail = Math.max(120, width - 2 * PAD);
    const coords = nodes.map((n) => {
      const x = compactCoords ? (n.cx ?? n.x) : n.x;
      const y = compactCoords ? (n.cy ?? n.y) : n.y;
      return transposed ? { x: y, y: x } : { x, y };
    });
    const minX = Math.min(...coords.map((c) => c.x));
    const minY = Math.min(...coords.map((c) => c.y));
    const spanX = Math.max(...coords.map((c) => c.x)) - minX;
    const spanY = Math.max(...coords.map((c) => c.y)) - minY;
    const widest = Math.max(1, ...nodes.map((n) => n.w ?? 1));

    let ux = spanX > 0 ? Math.min(COLUMN_MAX, avail / (spanX + NODE_SHARE * widest)) : 0;
    let lone = Math.min(avail / widest, 200);
    let squeezeY = 1;
    let placed: Placed[] = [];
    let routed: (Routed | null)[] = [];
    let fs = 13;
    let fsSub = 12;
    const bounds = { x0: 0, y0: 0, x1: 0, y1: 0 };

    for (let pass = 0; pass < 6; pass++) {
      const base = spanX > 0 ? clamp(NODE_SHARE * ux, NODE_MIN, NODE_MAX) : lone;
      fs = base >= 108 ? 13 : base >= 84 ? 12 : 11;
      fsSub = fs >= 13 ? 12 : 11;
      const lh = fs + 4;
      const lhSub = fsSub + 3;

      // Text first: the tallest node sets the height of all of them, so rows stay level.
      const drafts = nodes.map((node) => {
        // Even sizes, so centers fall on whole pixels and neighbors line up exactly.
        const w = Math.round((base * (node.w ?? 1)) / 2) * 2;
        const shape = node.shape ?? 'box';
        const inset = (shape === 'pill' ? 26 : shape === 'actor' ? 32 : 14) + 10;
        const lines = wrapText(node.label, (w - inset) / (fs * 0.6), 3);
        const sub = node.sub ? wrapText(node.sub, (w - inset) / (fsSub * 0.6), 2) : [];
        const h =
          16 +
          lines.length * lh +
          (sub.length ? 1 + sub.length * lhSub : 0) +
          (shape === 'store' ? 8 : 0);
        return { node, w, lines, sub, h: Math.ceil(h / 2) * 2 };
      });
      // A pill (a start or an end) keeps its own height; a tall pill reads as a blob.
      const nodeH = Math.max(34, ...drafts.map((dr) => dr.h));
      const heightOf = (dr: (typeof drafts)[number]) =>
        (dr.node.shape ?? 'box') === 'pill' ? Math.max(34, dr.h) : nodeH;
      let uy = nodeH + ROW_GAP;
      if (height !== undefined && spanY > 0) uy = Math.min(uy, (height - 2 * PAD - nodeH) / spanY);
      uy = Math.max(nodeH + 8, uy * squeezeY);

      placed = drafts.map((dr, i) => ({
        node: dr.node,
        shape: dr.node.shape ?? 'box',
        lines: dr.lines,
        sub: dr.sub,
        rect: {
          x: Math.round((coords[i].x - minX) * ux) - dr.w / 2,
          y: Math.round((coords[i].y - minY) * uy) - heightOf(dr) / 2,
          w: dr.w,
          h: heightOf(dr),
        },
      }));
      const rectOf = new Map(placed.map((p) => [p.node.id, p.rect]));
      const middleX =
        (Math.min(...placed.map((p) => p.rect.x)) +
          Math.max(...placed.map((p) => p.rect.x + p.rect.w))) /
        2;

      // Which side of its boxes each edge uses.
      const plans = edges.map((edge) => {
        const a = rectOf.get(edge.from);
        const b = rectOf.get(edge.to);
        if (!a || !b) return null;
        const given0 = edge.fromSide && (transposed ? transposeSide(edge.fromSide) : edge.fromSide);
        const given1 = edge.toSide && (transposed ? transposeSide(edge.toSide) : edge.toSide);
        const curve = (edge.curve ?? 0) * (transposed ? -1 : 1);
        if (edge.from === edge.to) {
          // A loop sits on the first side of its box that no other edge uses.
          const taken = new Set<FlowSide>();
          for (const other of edges) {
            if (other.from === other.to || (other.from !== edge.from && other.to !== edge.from))
              continue;
            const ra = rectOf.get(other.from);
            const rb = rectOf.get(other.to);
            if (!ra || !rb) continue;
            const [o0, o1] = autoSides(ra, rb);
            const explicit = other.from === edge.from ? other.fromSide : other.toSide;
            taken.add(
              explicit
                ? transposed
                  ? transposeSide(explicit)
                  : explicit
                : other.from === edge.from
                  ? o0
                  : o1,
            );
          }
          const side =
            given0 ??
            (['top', 'right', 'bottom', 'left'] as const).find((sd) => !taken.has(sd)) ??
            'top';
          return { a, b, type: 'self' as const, s0: side, s1: side, curve };
        }
        if (curve !== 0 && !given0 && !given1)
          return { a, b, type: 'arc' as const, s0: null, s1: null, curve };
        let [auto0, auto1] = autoSides(a, b);
        if (curve === 0 && !given0 && !given1) {
          // A straight run that would cut through another box goes round the outside instead.
          const blocked = (s0: FlowSide, s1: FlowSide) => {
            const route = orthogonalRoute(sidePoint(a, s0), s0, sidePoint(b, s1), s1, a, b);
            return placed.some(
              (p) => p.rect !== a && p.rect !== b && crossesRect(route, p.rect, 4),
            );
          };
          if (blocked(auto0, auto1)) {
            const leftHalf = (centerOf(a).x + centerOf(b).x) / 2 <= middleX;
            const detours: FlowSide[] =
              auto0 === 'left' || auto0 === 'right'
                ? ['top', 'bottom']
                : leftHalf
                  ? ['left', 'right']
                  : ['right', 'left'];
            auto0 = auto1 = detours.find((side) => !blocked(side, side)) ?? detours[0];
          }
        }
        return {
          a,
          b,
          type: curve !== 0 ? ('arc' as const) : ('ortho' as const),
          s0: given0 ?? auto0,
          s1: given1 ?? auto1,
          curve,
        };
      });

      // Edges that share a side of a box are spread along it instead of piling up on its middle.
      const sides = new Map<string, { index: number; end: 0 | 1; key: number }[]>();
      plans.forEach((plan, index) => {
        if (!plan || plan.type === 'self' || !plan.s0 || !plan.s1) return;
        const edge = edges[index];
        const ends: [string, FlowSide, Rect][] = [
          [edge.from, plan.s0, plan.b],
          [edge.to, plan.s1, plan.a],
        ];
        ends.forEach(([id, side, other], end) => {
          const c = centerOf(other);
          const list = sides.get(`${id}|${side}`) ?? [];
          list.push({
            index,
            end: end as 0 | 1,
            key: side === 'left' || side === 'right' ? c.y : c.x,
          });
          sides.set(`${id}|${side}`, list);
        });
      });
      const offsets = edges.map(() => [0, 0]);
      for (const [key, list] of sides) {
        if (list.length < 2) continue;
        const [id, side] = key.split('|') as [string, FlowSide];
        const rect = rectOf.get(id)!;
        const room = (side === 'left' || side === 'right' ? rect.h : rect.w) - 14;
        const step = Math.min(14, room / list.length);
        list.sort((p, q) => p.key - q.key || p.index - q.index);
        list.forEach(
          (item, k) => (offsets[item.index][item.end] = (k - (list.length - 1) / 2) * step),
        );
      }

      bounds.x0 = bounds.y0 = Infinity;
      bounds.x1 = bounds.y1 = -Infinity;
      for (const p of placed) {
        union(bounds, p.rect.x, p.rect.y);
        union(bounds, p.rect.x + p.rect.w, p.rect.y + p.rect.h);
      }

      routed = plans.map((plan, index) => {
        if (!plan) return null;
        const edge = edges[index];
        let pts: Pt[];
        if (plan.type === 'self') pts = selfLoop(plan.a, plan.s0);
        else if (plan.s0 && plan.s1) {
          const p0 = sidePoint(plan.a, plan.s0, offsets[index][0]);
          const p1 = sidePoint(plan.b, plan.s1, offsets[index][1]);
          if (plan.type === 'ortho' && plan.s0 !== plan.s1) {
            // Two boxes that face each other are joined by a straight line where their sides allow it.
            const across = plan.s0 === 'left' || plan.s0 === 'right';
            const vertical = plan.s0 === 'top' || plan.s0 === 'bottom';
            if (across && (plan.s1 === 'left' || plan.s1 === 'right')) {
              const lo = Math.max(plan.a.y, plan.b.y) + 6;
              const hi = Math.min(plan.a.y + plan.a.h, plan.b.y + plan.b.h) - 6;
              if (lo <= hi) p0.y = p1.y = clamp((p0.y + p1.y) / 2, lo, hi);
            } else if (vertical && (plan.s1 === 'top' || plan.s1 === 'bottom')) {
              const lo = Math.max(plan.a.x, plan.b.x) + 6;
              const hi = Math.min(plan.a.x + plan.a.w, plan.b.x + plan.b.w) - 6;
              if (lo <= hi) p0.x = p1.x = clamp((p0.x + p1.x) / 2, lo, hi);
            }
          }
          pts =
            plan.type === 'arc'
              ? curveRoute(plan.a, plan.b, plan.curve, p0, p1)
              : roundCorners(orthogonalRoute(p0, plan.s0, p1, plan.s1, plan.a, plan.b));
        } else pts = curveRoute(plan.a, plan.b, plan.curve);
        const path = measurePath(pts);
        for (const p of pts) union(bounds, p.x, p.y, 5);
        return { index, edge, path, full: '', shaft: '', head: '', label: null };
      });

      // Room for the labels that travel with messages.
      for (const m of messages) {
        const r = routed[edgeIndexOf(m.edge)];
        if (!r || !m.label) continue;
        const a = rectOf.get(r.edge.from)!;
        const b = rectOf.get(r.edge.to)!;
        for (const k of [0, 0.25, 0.5, 0.75, 1]) {
          const tag = tagBox(r.path, k * r.path.len, 0, a, b);
          union(bounds, tag.dot.x, tag.top - 2);
          union(bounds, tag.dot.x, tag.top + TAG_H + 2);
        }
      }

      const overX = (bounds.x1 - bounds.x0) / avail;
      const overY =
        height !== undefined ? (bounds.y1 - bounds.y0) / Math.max(40, height - 2 * PAD) : 0;
      if (overX > 1.002 && pass < 5 && (spanX > 0 ? ux > 1 : lone > NODE_MIN)) {
        if (spanX > 0) ux /= overX * 1.01;
        else lone = Math.max(NODE_MIN, lone / (overX * 1.01));
        continue;
      }
      if (overY > 1.002 && spanY > 0 && pass < 5 && uy > nodeH + 8) {
        squeezeY /= overY * 1.01;
        continue;
      }
      break;
    }

    // Move everything so the drawing is centerd, on whole pixels.
    const dx = Math.round(PAD + (avail - (bounds.x1 - bounds.x0)) / 2 - bounds.x0);
    const total = height ?? Math.ceil(bounds.y1 - bounds.y0 + 2 * PAD);
    const dy = Math.round(
      height !== undefined ? (height - (bounds.y1 - bounds.y0)) / 2 - bounds.y0 : PAD - bounds.y0,
    );
    for (const p of placed) {
      p.rect.x += dx;
      p.rect.y += dy;
    }
    const fsEdge = fs >= 13 ? 12 : 11;
    // Labels of edges that join the same two boxes are staggered along them, so they do not stack.
    const twins = new Map<string, number[]>();
    for (const r of routed) {
      if (!r?.edge.label) continue;
      const pair = [r.edge.from, r.edge.to].sort().join('|');
      twins.set(pair, [...(twins.get(pair) ?? []), r.index]);
    }
    const plates: Rect[] = [];
    for (const r of routed) {
      if (!r) continue;
      for (const p of r.path.pts) {
        p.x += dx;
        p.y += dy;
      }
      const { path } = r;
      const tip = path.pts[path.pts.length - 1];
      const back = pointAt(path, path.len - 7);
      const ang = Math.atan2(tip.y - back.y, tip.x - back.x);
      const wing = (side: number) => {
        const a = ang + Math.PI + side * 0.42;
        return `${(tip.x + Math.cos(a) * 9).toFixed(1)},${(tip.y + Math.sin(a) * 9).toFixed(1)}`;
      };
      r.full = toPathData(path.pts);
      r.shaft = toPathData(path.len > 14 ? slicePath(path, 0, path.len - 6) : path.pts);
      r.head = `${tip.x.toFixed(1)},${tip.y.toFixed(1)} ${wing(1)} ${wing(-1)}`;
      if (r.edge.label) {
        const w = Math.ceil(r.edge.label.length * fsEdge * 0.6) + 10;
        const group = twins.get([r.edge.from, r.edge.to].sort().join('|')) ?? [r.index];
        const share = (group.indexOf(r.index) + 1) / (group.length + 1);
        // Twins run in opposite directions as often as not: measure the share from the same end.
        const along = group.length > 1 && r.edge.from > r.edge.to ? 1 - share : share;
        const mid = pointAt(path, path.len * along);
        // A label needs a stretch of edge to sit on, clear of the boxes; otherwise the edge keeps only its arrow.
        const plate = { x: mid.x - w / 2, y: mid.y - 9, w, h: 18 };
        const fits = path.horizontal ? w <= path.len - 18 : path.len >= 34;
        const clear =
          plate.x >= 0 &&
          plate.x + w <= width &&
          !placed.some((p) => rectsOverlap(plate, p.rect, 2)) &&
          !plates.some((other) => rectsOverlap(plate, other, 1));
        if (fits && clear) {
          r.label = { x: mid.x, y: mid.y, w, text: r.edge.label };
          plates.push(plate);
        }
      }
    }

    return {
      placed,
      routed,
      height: total,
      fs,
      fsSub,
      cramped: spanX > 0 && spanX > spanY && NODE_SHARE * ux < NODE_READABLE,
    };
  }

  const layout = $derived.by(() => {
    const first = build(W, useCompact, false);
    if (!first.cramped) return first;
    // Boxes too narrow to read: use the compact coordinates if there are any, else turn the row into a column.
    return hasCompact && compact === undefined && !useCompact
      ? build(W, true, false)
      : build(W, useCompact, true);
  });

  const rects = $derived(new Map(layout.placed.map((p) => [p.node.id, p.rect])));
  const kindOf = $derived(new Map(nodes.map((n) => [n.id, n.kind])));
  const fsTag = $derived(layout.fs >= 13 ? 12 : 11);

  /** The messages that are on their way at time t. */
  const live = $derived.by(() => {
    if (t === undefined) return [];
    const out: {
      key: number;
      index: number;
      kind: ColorKind;
      /** The edge's path, and the dash pattern that draws it up to the message. */
      route: string;
      dash: string;
      dot: Pt;
      opacity: number;
      tag: {
        left: number;
        top: number;
        w: number;
        text: string;
        leadX: number;
        leadY: number;
      } | null;
    }[] = [];
    messages.forEach((m, key) => {
      const index = edgeIndexOf(m.edge);
      const r = layout.routed[index];
      if (!r) return;
      const raw = (t - m.at) / (m.duration ?? 1);
      if (!(raw >= 0 && raw < 1)) return;
      const s = easeInOut(raw) * r.path.len;
      const kind: ColorKind = m.kind ?? r.edge.kind ?? kindOf.get(r.edge.from) ?? 'neutral';
      const opacity = clamp(Math.min(raw / 0.08, (1 - raw) / 0.08), 0, 1);
      const dot = pointAt(r.path, s);
      let tag = null;
      if (m.label) {
        const w = tagWidth(m.label, fsTag);
        const at = tagBox(r.path, s, w, rects.get(r.edge.from)!, rects.get(r.edge.to)!);
        let left = at.left;
        if (at.side === 'beside') {
          // Beside a vertical edge, on the side it bends towards; on the other side if that one is taken.
          const mid = pointAt(r.path, r.path.len / 2);
          const free = (x: number) =>
            x >= 2 &&
            x + w <= W - 2 &&
            !layout.placed.some((p) =>
              rectsOverlap({ x, y: mid.y - TAG_H / 2, w, h: TAG_H }, p.rect, 2),
            );
          const right = dot.x + 13;
          const leftSide = dot.x - 13 - w;
          const [first, second] = at.left < dot.x ? [leftSide, right] : [right, leftSide];
          const offset = dot.x - mid.x;
          left = !free(first - offset) && free(second - offset) ? second : first;
        }
        left = clamp(left, 2, Math.max(2, W - w - 2));
        tag = {
          left,
          top: at.top,
          w,
          text: m.label,
          leadX: clamp(dot.x, left + 5, left + w - 5),
          leadY: at.side === 'above' ? at.top + TAG_H : at.side === 'below' ? at.top : dot.y,
        };
      }
      const dash = `${Math.max(0.01, s).toFixed(1)} ${(r.path.len + 10).toFixed(1)}`;
      out.push({ key, index, kind, route: r.full, dash, dot, opacity, tag });
    });
    return out;
  });

  function edgeLook(r: Routed): { stroke: string; width: number; opacity: number } {
    const touches = hot !== null && (r.edge.from === hot || r.edge.to === hot);
    return {
      stroke:
        touches && !r.edge.kind
          ? 'var(--text)'
          : r.edge.kind
            ? kindVar(r.edge.kind)
            : 'var(--text-3)',
      width: touches ? 2.25 : r.edge.kind ? 2 : 1.5,
      opacity: hot !== null && !touches ? DIM : 1,
    };
  }

  const wires = $derived(
    layout.routed.filter((r) => r !== null).map((r) => ({ r, look: edgeLook(r) })),
  );

  /** Finished, and not working again right now (a loop comes back to its nodes). */
  const isDone = (id: string) => done.includes(id) && !active.includes(id);

  function enter(id: string) {
    hot = id;
    onhover?.(id);
  }

  function leave(id: string) {
    if (hot !== id) return;
    hot = null;
    onhover?.(null);
  }

  function select(id: string) {
    const next = selected === id ? null : id;
    selected = next;
    onselect?.(next);
  }

  const summary = $derived(
    `Connections: ${edges.map((e) => `${e.from} to ${e.to}${e.label ? ` (${e.label})` : ''}`).join(', ')}`,
  );

  function describe(node: FlowNode): string {
    const state = active.includes(node.id) ? ', active' : done.includes(node.id) ? ', done' : '';
    return `${node.label}${node.sub ? `: ${node.sub}` : ''}${state}`;
  }
</script>

<div
  class="flow-diagram"
  use:box.observe
  role="group"
  aria-label={label}
  style:height={`${layout.height}px`}
  style:--fs={`${layout.fs}px`}
  style:--fs-sub={`${layout.fsSub}px`}
  style:--fs-tag={`${fsTag}px`}
>
  <svg class="wires" width={W} height={layout.height} role="img" aria-label={summary}>
    {#each wires as { r, look } (r.index)}
      <g opacity={look.opacity}>
        <path
          d={r.shaft}
          fill="none"
          stroke={look.stroke}
          stroke-width={look.width}
          stroke-linejoin="round"
          stroke-dasharray={r.edge.dashed ? '5 4' : undefined}
        />
        <polygon points={r.head} fill={look.stroke} />
      </g>
    {/each}

    <!-- The stretch a message has covered so far, lit in its color. -->
    {#each live as m (m.key)}
      <path
        d={m.route}
        fill="none"
        stroke={kindVar(m.kind)}
        stroke-width="2.5"
        stroke-linejoin="round"
        stroke-linecap="round"
        stroke-dasharray={m.dash}
        opacity={m.opacity * 0.9}
      />
    {/each}

    {#each wires as { r, look } (r.index)}
      {#if r.label}
        <g opacity={look.opacity}>
          <rect
            x={r.label.x - r.label.w / 2}
            y={r.label.y - 9}
            width={r.label.w}
            height="18"
            rx="3"
            fill="var(--surface)"
          />
          <text
            class="edge-label"
            x={r.label.x}
            y={r.label.y}
            text-anchor="middle"
            dominant-baseline="central"
          >
            {r.label.text}
          </text>
        </g>
      {/if}
    {/each}
  </svg>

  {#each layout.placed as p (p.node.id)}
    <button
      type="button"
      class={[
        'node',
        `is-${p.shape}`,
        {
          'is-active': active.includes(p.node.id),
          'is-done': isDone(p.node.id),
          'is-selected': selected === p.node.id,
          'is-hot': hot === p.node.id,
        },
      ]}
      style:left={`${p.rect.x}px`}
      style:top={`${p.rect.y}px`}
      style:width={`${p.rect.w}px`}
      style:height={`${p.rect.h}px`}
      style:--k={kindVar(p.node.kind ?? 'neutral')}
      aria-label={describe(p.node)}
      aria-pressed={selected === p.node.id}
      aria-current={active.includes(p.node.id) ? 'step' : undefined}
      onpointerenter={() => enter(p.node.id)}
      onpointerleave={() => leave(p.node.id)}
      onfocus={() => enter(p.node.id)}
      onblur={() => leave(p.node.id)}
      onclick={() => select(p.node.id)}
    >
      {#if p.shape === 'store'}
        <span class="lid" aria-hidden="true"></span>
      {:else if p.shape === 'pill'}
        <span class="bead" aria-hidden="true"></span>
      {:else if p.shape === 'actor'}
        <svg class="glyph" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
          <circle cx="8" cy="5" r="3" />
          <path d="M2.5 15c0-3.3 2.4-5.5 5.5-5.5s5.5 2.2 5.5 5.5z" />
        </svg>
      {:else}
        <span class="tab" aria-hidden="true"></span>
      {/if}
      <span class="words">
        {#each p.lines as line, k (k)}<span class="label">{line}{' '}</span>{/each}
        {#each p.sub as line, k (k)}<span class="sub">{line}{' '}</span>{/each}
      </span>
      {#if isDone(p.node.id)}
        <svg class="check" viewBox="0 0 12 12" aria-hidden="true">
          <path
            d="M2 6.5 4.8 9 10 3.2"
            fill="none"
            stroke="currentColor"
            stroke-width="1.6"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      {/if}
    </button>
  {/each}

  {#if live.length}
    <div class="traffic" aria-hidden="true">
      <svg width={W} height={layout.height}>
        {#each live as m (m.key)}
          <g opacity={m.opacity}>
            {#if m.tag && (m.tag.leadY < m.dot.y - 6 || m.tag.leadY > m.dot.y + 6)}
              <line
                x1={m.tag.leadX}
                y1={m.tag.leadY}
                x2={m.dot.x}
                y2={m.dot.y}
                stroke={kindVar(m.kind)}
                stroke-width="1"
                stroke-opacity="0.7"
              />
            {/if}
            <circle cx={m.dot.x} cy={m.dot.y} r="9" fill={kindVar(m.kind)} fill-opacity="0.22" />
            <circle
              cx={m.dot.x}
              cy={m.dot.y}
              r="5"
              fill={kindVar(m.kind)}
              stroke="var(--surface)"
              stroke-width="2"
            />
          </g>
        {/each}
      </svg>
      {#each live as m (m.key)}
        {#if m.tag}
          <span
            class="tag"
            style:left={`${m.tag.left.toFixed(1)}px`}
            style:top={`${m.tag.top.toFixed(1)}px`}
            style:min-width={`${m.tag.w}px`}
            style:opacity={m.opacity}
            style:--k={kindVar(m.kind)}
          >
            <i></i>{m.tag.text}
          </span>
        {/if}
      {/each}
    </div>
  {/if}
</div>

<style>
  /* Not `flow`: base.css has a utility of that name, which adds margins between children. */
  .flow-diagram {
    position: relative;
    width: 100%;
    min-width: 0;
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
  }
  svg {
    display: block;
  }
  .wires,
  .traffic,
  .traffic > svg {
    position: absolute;
    inset: 0;
  }
  .traffic {
    pointer-events: none;
  }
  .edge-label {
    font-family: var(--font-mono);
    font-size: var(--fs-tag);
    fill: var(--text-2);
  }

  .node {
    position: absolute;
    box-sizing: border-box;
    margin: 0;
    padding: 0 9px 0 13px;
    display: flex;
    align-items: center;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    text-align: left;
    cursor: pointer;
    transition: border-color var(--t-fast) var(--ease);
  }
  .words {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  .label {
    font-size: var(--fs);
    line-height: calc(var(--fs) + 4px);
    font-weight: 500;
    white-space: nowrap;
  }
  .sub {
    font-size: var(--fs-sub);
    line-height: calc(var(--fs-sub) + 3px);
    color: var(--text-2);
    white-space: nowrap;
  }
  .label + .sub {
    margin-top: 1px;
  }

  /* The swatch that says what kind of thing the node gives out. */
  .tab {
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    width: 3px;
    border-radius: calc(var(--r-ctl) - 1px) 0 0 calc(var(--r-ctl) - 1px);
    background: var(--k);
  }
  .is-pill {
    border-radius: 999px;
    padding-left: 26px;
  }
  .bead {
    position: absolute;
    left: 11px;
    top: 50%;
    width: 8px;
    height: 8px;
    margin-top: -4px;
    border-radius: 50%;
    background: var(--k);
  }
  .is-actor {
    padding-left: 32px;
  }
  .glyph {
    position: absolute;
    left: 9px;
    top: 50%;
    margin-top: -8px;
    fill: var(--k);
  }
  .is-store {
    border-radius: 50% / 9px;
    padding-top: 9px;
  }
  .lid {
    position: absolute;
    left: -1px;
    right: -1px;
    top: -1px;
    height: 18px;
    border-radius: 50%;
    border: 1px solid color-mix(in oklab, var(--k) 60%, var(--line));
    background: color-mix(in oklab, var(--k) 26%, var(--surface-raised));
  }

  .node:hover,
  .node.is-hot {
    border-color: var(--line-strong);
    box-shadow: 0 0 0 3px color-mix(in oklab, var(--text) 12%, transparent);
  }
  .node.is-active {
    border-color: var(--k);
    background: color-mix(in oklab, var(--k) 15%, var(--surface-raised));
    box-shadow:
      0 0 0 1px var(--k),
      0 0 22px -8px var(--k);
  }
  .node.is-active .tab {
    width: 4px;
  }
  .node.is-active .lid {
    border-color: var(--k);
    background: color-mix(in oklab, var(--k) 45%, var(--surface-raised));
  }
  .node.is-done .label {
    color: var(--text-2);
  }
  .node.is-done .tab,
  .node.is-done .bead,
  .node.is-done .glyph {
    opacity: 0.55;
  }
  /* A small stamp on the corner, clear of the words. */
  .check {
    position: absolute;
    right: -6px;
    top: -6px;
    box-sizing: border-box;
    width: 16px;
    height: 16px;
    padding: 2.5px;
    border: 1px solid var(--line);
    border-radius: 50%;
    background: var(--surface-raised);
    color: var(--text);
  }
  .is-pill .check {
    right: 4px;
  }
  .is-store .check {
    right: 0;
    top: -3px;
  }
  .node.is-selected {
    box-shadow:
      0 0 0 2px var(--surface),
      0 0 0 4px var(--text);
  }
  .node:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .node.is-selected:focus-visible {
    outline-offset: 5px;
  }

  .tag {
    position: absolute;
    box-sizing: border-box;
    height: 20px;
    padding: 0 7px 0 6px;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    border: 1px solid color-mix(in oklab, var(--k) 55%, var(--line));
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    color: var(--text);
    font-size: var(--fs-tag);
    line-height: 1;
    white-space: nowrap;
  }
  .tag i {
    flex: none;
    width: 6px;
    height: 6px;
    border-radius: 1px;
    background: var(--k);
  }

  @media (prefers-reduced-motion: reduce) {
    .node {
      transition: none;
    }
  }
  :global(html.is-capture) .node {
    transition: none;
  }
</style>
