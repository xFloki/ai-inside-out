<!--
  Scatter: points in 2D on a canvas, with pan, zoom and hover. Embedding maps,
  datasets, anything up to tens of thousands of points.

    <Scatter
      label="Word embeddings projected to two dimensions"
      points={words}            // { x, y, label, group }
      groups={[{ id: 'animal', label: 'animals', kind: 'vector' }, …]}
      axes={false}
      bind:selected
      highlight={[selected, ...neighbours]}
      links={neighbours.map((j) => [selected, j])}
      labels="highlight"
    />

  Hover shows the nearest point in a tooltip; a click selects it. Zoom with the
  +/− buttons, a pinch, Ctrl + wheel, or the plain wheel once the map has been
  clicked (so it never traps the page's scroll); drag to pan; double-click or
  "Reset view" to go back. With focus on the map: + and − zoom, arrows pan,
  Shift + arrows walk from point to point, Enter selects, 0 resets.

  Colours are the kit's tokens, read from the canvas element's computed style,
  so the map follows the surface it sits on and the theme.
-->
<script module lang="ts">
  import type { ColorKind } from './kinds';

  /** One point of a Scatter. */
  export interface ScatterPoint {
    x: number;
    y: number;
    /** Shown in the tooltip, and next to the point when `labels` says so. */
    label?: string;
    /** Id of the group it belongs to (see `groups`). */
    group?: string | number;
    /** Colour of this point; wins over its group's kind. */
    kind?: ColorKind;
    /** Radius in pixels; default depends on how many points are in view. */
    r?: number;
  }

  /** A named group of points and the colour it wears. */
  export interface ScatterGroup {
    id: string | number;
    label: string;
    kind: ColorKind;
  }
</script>

<script lang="ts">
  import { onMount } from 'svelte';
  import { scaleLinear } from 'd3-scale';
  import { fmtAuto } from '@core/format';
  import { clamp } from '@core/math';
  import { DATA_KINDS, kindVar } from './kinds';
  import { ElementSize } from './chart/size.svelte';
  import Tooltip from './chart/Tooltip.svelte';
  import Legend from './Legend.svelte';
  import Axes, {
    axisMargin,
    monoWidth,
    pickTicks,
    tickCount,
    tickFormatter,
  } from './chart/Axes.svelte';

  interface Props {
    /** The points. Non-finite coordinates are skipped. */
    points: readonly ScatterPoint[];
    /** What the map shows, for screen readers. */
    label: string;
    /** Colour of points that have neither a `kind` nor a group. */
    kind?: ColorKind;
    /** Maps a point's `group` to a colour and a name, and adds a legend. */
    groups?: readonly ScatterGroup[];
    /** Height in pixels. The width follows the container. */
    height?: number;
    /** Title of the x axis. */
    xLabel?: string;
    /** Title of the y axis. */
    yLabel?: string;
    /** False for maps whose coordinates mean nothing (embeddings): no axes, only a faint grid. */
    axes?: boolean;
    /** Allow zooming and panning. */
    zoomable?: boolean;
    /** Index of the selected point, or null. Bindable; a click sets it. */
    selected?: number | null;
    /** Indices drawn emphasised (with their labels); every other point is dimmed. */
    highlight?: readonly number[];
    /** Pairs of indices joined by a thin line, e.g. a point and its nearest neighbours. */
    links?: readonly (readonly [number, number])[];
    /** Where labels appear: nowhere, in the hover tooltip, also next to highlighted points, or next to every point that has room. */
    labels?: 'none' | 'hover' | 'highlight' | 'all';
    /** Called when the point under the pointer changes. */
    onhover?: (index: number | null) => void;
    /** Called when a click (or Enter) selects a point, or clears the selection. */
    onselect?: (index: number | null) => void;
    /** Fixed x range. Default: the extent of the data with a little air. */
    xDomain?: readonly [number, number];
    /** Fixed y range. Default: the extent of the data with a little air. */
    yDomain?: readonly [number, number];
    /** "equal" gives one data unit the same length on both axes, so angles and distances are true. */
    aspect?: 'fill' | 'equal';
  }

  let {
    points,
    label,
    kind = 'vector',
    groups,
    height = 420,
    xLabel,
    yLabel,
    axes = true,
    zoomable = true,
    selected = $bindable(null),
    highlight,
    links,
    labels = 'hover',
    onhover,
    onselect,
    xDomain,
    yDomain,
    aspect = 'fill',
  }: Props = $props();

  const KINDS: readonly ColorKind[] = [...DATA_KINDS, 'neutral', 'neg', 'pos'];
  const MAX_ZOOM = 40;
  /** Up to this many points in view, each one gets a surface ring and is drawn in order. */
  const SPARSE = 1500;
  const HIT_RADIUS = 22;
  const HIT_RADIUS_TOUCH = 30;

  // svelte-ignore state_referenced_locally
  const box = new ElementSize(640, height);
  const width = $derived(box.width);

  // ── Layout: domains, margins, scales ───────────────────────────────────
  function extentOf(pick: (p: ScatterPoint) => number): [number, number] {
    let lo = Infinity;
    let hi = -Infinity;
    for (const p of points) {
      if (!Number.isFinite(p.x) || !Number.isFinite(p.y)) continue;
      const v = pick(p);
      if (v < lo) lo = v;
      if (v > hi) hi = v;
    }
    if (!(lo <= hi)) return [0, 1];
    if (lo === hi) return [lo - 0.5, hi + 0.5];
    return [lo, hi];
  }

  /** The data's own range: rounded outwards under axes, padded by a few percent without. */
  function autoDomain(pick: (p: ScatterPoint) => number, lengthPx: number, axis: 'x' | 'y') {
    const [lo, hi] = extentOf(pick);
    const pad = (hi - lo) * 0.05;
    if (!axes) return [lo - pad, hi + pad];
    return scaleLinear()
      .domain([lo - pad * 0.4, hi + pad * 0.4])
      .nice(tickCount(lengthPx, axis))
      .domain();
  }

  const frame = $derived(axisMargin({ xLabel, yLabel, labels: axes }));
  const plotTop = $derived(frame.top);
  const plotBottom = $derived(Math.max(frame.top + 40, height - frame.bottom));

  const yDom0 = $derived(
    yDomain ? [yDomain[0], yDomain[1]] : autoDomain((p) => p.y, plotBottom - plotTop, 'y'),
  );
  // ── View: zoom factor and the window's offset, as fractions of the plot ─
  let view = $state.raw({ k: 1, ox: 0, oy: 0 });
  const zoomed = $derived(view.k > 1.0001);

  /**
   * The left margin fits the unzoomed y tick labels plus one character, so zooming does not
   * shift the plot; it only grows when a deep zoom needs longer labels than that.
   */
  const margin = $derived.by(() => {
    if (!axes) return frame;
    const count = tickCount(plotBottom - plotTop, 'y');
    const whole = scaleLinear().domain(yDom0).range([plotBottom, plotTop]);
    const wholeTicks = pickTicks(whole, count);
    const m = axisMargin({
      yTickLabels: wholeTicks.map(tickFormatter(wholeTicks)),
      xLabel,
      yLabel,
    });
    const span = (yDom0[1] - yDom0[0]) / view.k;
    const y1 = yDom0[1] - view.oy * (yDom0[1] - yDom0[0]);
    const now = pickTicks(whole.copy().domain([y1 - span, y1]), count);
    const needed = axisMargin({ yTickLabels: now.map(tickFormatter(now)), xLabel, yLabel }).left;
    return { ...m, left: Math.max(m.left + Math.ceil(monoWidth('0')), needed) };
  });
  const plotLeft = $derived(margin.left);
  const plotRight = $derived(Math.max(margin.left + 40, width - margin.right));
  const plotW = $derived(plotRight - plotLeft);
  const plotH = $derived(plotBottom - plotTop);

  const xDom0 = $derived(xDomain ? [xDomain[0], xDomain[1]] : autoDomain((p) => p.x, plotW, 'x'));

  /** Domains after the aspect rule: "equal" widens one of them around its centre. */
  const domains = $derived.by(() => {
    let [x0, x1] = xDom0;
    let [y0, y1] = yDom0;
    if (aspect === 'equal') {
      const perX = plotW / (x1 - x0);
      const perY = plotH / (y1 - y0);
      if (perX > perY) {
        const half = plotW / perY / 2;
        const mid = (x0 + x1) / 2;
        [x0, x1] = [mid - half, mid + half];
      } else {
        const half = plotH / perX / 2;
        const mid = (y0 + y1) / 2;
        [y0, y1] = [mid - half, mid + half];
      }
    }
    return { x: [x0, x1], y: [y0, y1] };
  });

  /** Unzoomed scales: data → pixels of the plot box. */
  const baseX = $derived(scaleLinear().domain(domains.x).range([plotLeft, plotRight]));
  const baseY = $derived(scaleLinear().domain(domains.y).range([plotBottom, plotTop]));

  /** Screen = base × k + t. */
  const tx = $derived(plotLeft * (1 - view.k) - view.ox * plotW * view.k);
  const ty = $derived(plotTop * (1 - view.k) - view.oy * plotH * view.k);

  function setView(k: number, nextTx: number, nextTy: number) {
    k = clamp(k, 1, MAX_ZOOM);
    const room = 1 - 1 / k;
    view = {
      k,
      ox: clamp((plotLeft * (1 - k) - nextTx) / (plotW * k), 0, room),
      oy: clamp((plotTop * (1 - k) - nextTy) / (plotH * k), 0, room),
    };
  }

  function zoomAt(px: number, py: number, factor: number) {
    const k = clamp(view.k * factor, 1, MAX_ZOOM);
    const f = k / view.k;
    setView(k, px - (px - tx) * f, py - (py - ty) * f);
  }

  function panBy(dx: number, dy: number) {
    setView(view.k, tx + dx, ty + dy);
  }

  /** Back to the whole map. */
  export function resetView() {
    view = { k: 1, ox: 0, oy: 0 };
  }

  /** Zoomed scales, for the axes and the tooltip's coordinates. */
  const viewX = $derived(
    baseX
      .copy()
      .domain([baseX.invert((plotLeft - tx) / view.k), baseX.invert((plotRight - tx) / view.k)]),
  );
  const viewY = $derived(
    baseY
      .copy()
      .domain([baseY.invert((plotBottom - ty) / view.k), baseY.invert((plotTop - ty) / view.k)]),
  );
  /** Without axes the grid is a map grid: the same spacing in pixels both ways. */
  const gridTicks = $derived(
    axes
      ? null
      : {
          x: pickTicks(viewX, clamp(Math.round(plotW / 72), 2, 16)),
          y: pickTicks(viewY, clamp(Math.round(plotH / 72), 2, 16)),
        },
  );

  // ── Points: colours, base positions, spatial index ─────────────────────
  /** Index into KINDS for every point. */
  const kindIndex = $derived.by(() => {
    const byGroup = new Map<string | number, number>();
    for (const g of groups ?? []) byGroup.set(g.id, KINDS.indexOf(g.kind));
    const fallback = KINDS.indexOf(kind);
    const out = new Uint8Array(points.length);
    for (let i = 0; i < points.length; i++) {
      const p = points[i];
      out[i] = p.kind
        ? KINDS.indexOf(p.kind)
        : ((p.group !== undefined ? byGroup.get(p.group) : undefined) ?? fallback);
    }
    return out;
  });

  /** Unzoomed pixel positions (NaN for points that cannot be drawn). */
  const base = $derived.by(() => {
    const n = points.length;
    const x = new Float32Array(n);
    const y = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const p = points[i];
      const okay = Number.isFinite(p.x) && Number.isFinite(p.y);
      x[i] = okay ? baseX(p.x) : NaN;
      y[i] = okay ? baseY(p.y) : NaN;
    }
    return { x, y };
  });

  /** A uniform grid over the base positions: hover only looks at the cells around the pointer. */
  const grid = $derived.by(() => {
    const { x, y } = base;
    const n = x.length;
    let x0 = Infinity;
    let y0 = Infinity;
    let x1 = -Infinity;
    let y1 = -Infinity;
    for (let i = 0; i < n; i++) {
      if (Number.isNaN(x[i])) continue;
      if (x[i] < x0) x0 = x[i];
      if (x[i] > x1) x1 = x[i];
      if (y[i] < y0) y0 = y[i];
      if (y[i] > y1) y1 = y[i];
    }
    if (!(x0 <= x1)) return null;
    let cell = 28;
    while (((x1 - x0) / cell + 1) * ((y1 - y0) / cell + 1) > 250000) cell *= 2;
    const cols = Math.floor((x1 - x0) / cell) + 1;
    const rows = Math.floor((y1 - y0) / cell) + 1;
    const cellOf = (i: number) =>
      Math.floor((y[i] - y0) / cell) * cols + Math.floor((x[i] - x0) / cell);
    const start = new Uint32Array(cols * rows + 1);
    for (let i = 0; i < n; i++) if (!Number.isNaN(x[i])) start[cellOf(i) + 1]++;
    for (let c = 0; c < cols * rows; c++) start[c + 1] += start[c];
    const fill = start.slice(0, cols * rows);
    const items = new Uint32Array(n);
    for (let i = 0; i < n; i++) if (!Number.isNaN(x[i])) items[fill[cellOf(i)]++] = i;
    return { x0, y0, cell, cols, rows, start, items };
  });

  /** The point nearest to a screen position, within `radius` pixels. */
  function nearest(sx: number, sy: number, radius: number): number | null {
    if (!grid) return null;
    if (sx < plotLeft - 6 || sx > plotRight + 6 || sy < plotTop - 6 || sy > plotBottom + 6)
      return null;
    const { x, y } = base;
    const qx = (sx - tx) / view.k;
    const qy = (sy - ty) / view.k;
    const r = radius / view.k;
    const c0 = clamp(Math.floor((qx - r - grid.x0) / grid.cell), 0, grid.cols - 1);
    const c1 = clamp(Math.floor((qx + r - grid.x0) / grid.cell), 0, grid.cols - 1);
    const r0 = clamp(Math.floor((qy - r - grid.y0) / grid.cell), 0, grid.rows - 1);
    const r1 = clamp(Math.floor((qy + r - grid.y0) / grid.cell), 0, grid.rows - 1);
    let best: number | null = null;
    let bestD = r * r;
    for (let row = r0; row <= r1; row++) {
      for (let col = c0; col <= c1; col++) {
        const c = row * grid.cols + col;
        for (let j = grid.start[c]; j < grid.start[c + 1]; j++) {
          const i = grid.items[j];
          const d = (x[i] - qx) ** 2 + (y[i] - qy) ** 2;
          if (d <= bestD) {
            bestD = d;
            best = i;
          }
        }
      }
    }
    return best;
  }

  // ── Tokens → canvas colours ────────────────────────────────────────────
  interface Tokens {
    surface: string;
    text: string;
    text2: string;
    attention: string;
    kinds: string[];
    font: string;
  }

  let canvas: HTMLCanvasElement | undefined = $state();
  let tokens = $state.raw<Tokens | null>(null);
  /** Bumped when the device pixel ratio or the loaded fonts change, to redraw. */
  let epoch = $state(0);

  function readTokens() {
    if (!canvas) return;
    const style = getComputedStyle(canvas);
    const get = (name: string) => style.getPropertyValue(name).trim();
    tokens = {
      surface: get('--surface'),
      text: get('--text'),
      text2: get('--text-2'),
      attention: get('--c-attention'),
      kinds: KINDS.map((k) => get(`--c-${k}`)),
      font: `${style.fontSize} ${style.fontFamily}`,
    };
  }

  onMount(() => {
    readTokens();
    const redraw = () => epoch++;
    window.addEventListener('aio:theme', readTokens);
    window.addEventListener('resize', redraw);
    let alive = true;
    document.fonts?.ready.then(() => alive && redraw());
    return () => {
      alive = false;
      window.removeEventListener('aio:theme', readTokens);
      window.removeEventListener('resize', redraw);
    };
  });

  // ── Drawing ────────────────────────────────────────────────────────────
  const TAU = Math.PI * 2;

  /** Default radius: 8px dots while the view is sparse, smaller as it fills up. */
  function radiusFor(visible: number): number {
    if (visible <= 600) return 4;
    if (visible <= SPARSE) return 4 - 0.5 * (Math.log(visible / 600) / Math.log(SPARSE / 600));
    return Math.max(2, 3.5 - 1.5 * (Math.log(visible / SPARSE) / Math.log(20000 / SPARSE)));
  }

  function draw() {
    void epoch;
    const ctx = canvas?.getContext('2d');
    const t = tokens;
    if (!canvas || !ctx || !t) return;

    const w = width;
    const h = height;
    const dpr = window.devicePixelRatio || 1;
    const pw = Math.max(1, Math.round(w * dpr));
    const ph = Math.max(1, Math.round(h * dpr));
    if (canvas.width !== pw || canvas.height !== ph) {
      canvas.width = pw;
      canvas.height = ph;
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const n = points.length;
    const k = view.k;
    const ox = tx;
    const oy = ty;
    const { x: bx, y: by } = base;
    const L = plotLeft;
    const R = plotRight;
    const T = plotTop;
    const B = plotBottom;

    ctx.save();
    ctx.beginPath();
    // A little past the plot box, so a point on its edge is drawn whole.
    ctx.rect(L - 7, T - 7, R - L + 14, B - T + 14);
    ctx.clip();

    const emphasis = new Set<number>();
    for (const i of highlight ?? []) if (i >= 0 && i < n && !Number.isNaN(bx[i])) emphasis.add(i);
    const dimRest = emphasis.size > 0;
    const chosen =
      selected !== null && selected >= 0 && selected < n && !Number.isNaN(bx[selected])
        ? selected
        : null;
    if (chosen !== null) emphasis.add(chosen);

    // Which points are in view, and where.
    const sx = new Float32Array(n);
    const sy = new Float32Array(n);
    const seen: number[] = [];
    for (let i = 0; i < n; i++) {
      const px = bx[i] * k + ox;
      const py = by[i] * k + oy;
      sx[i] = px;
      sy[i] = py;
      if (px >= L - 12 && px <= R + 12 && py >= T - 12 && py <= B + 12) seen.push(i);
    }
    const r0 = radiusFor(seen.length);
    const radius = (i: number) => points[i].r ?? r0;

    // 1. Ordinary points.
    if (seen.length <= SPARSE && !dimRest) {
      // Sparse: in order, each with a ring of the surface colour so neighbours stay apart.
      for (const i of seen) {
        if (emphasis.has(i)) continue;
        const r = radius(i);
        ctx.beginPath();
        ctx.arc(sx[i], sy[i], r + 1.5, 0, TAU);
        ctx.fillStyle = t.surface;
        ctx.fill();
        ctx.beginPath();
        ctx.arc(sx[i], sy[i], r, 0, TAU);
        ctx.fillStyle = t.kinds[kindIndex[i]];
        ctx.fill();
      }
    } else {
      // Dense or dimmed: one path per colour, in a few slices of the data so that no colour
      // ends up on top of all the others.
      ctx.globalAlpha = dimRest ? 0.4 : 0.85;
      const slices = clamp(Math.ceil(seen.length / 2500), 1, 12);
      const per = Math.ceil(seen.length / slices);
      for (let from = 0; from < seen.length; from += per) {
        const buckets: number[][] = KINDS.map(() => []);
        const to = Math.min(seen.length, from + per);
        for (let j = from; j < to; j++)
          if (!emphasis.has(seen[j])) buckets[kindIndex[seen[j]]].push(seen[j]);
        for (let c = 0; c < buckets.length; c++) {
          const bucket = buckets[c];
          if (!bucket.length) continue;
          ctx.beginPath();
          for (const i of bucket) {
            const r = radius(i);
            ctx.moveTo(sx[i] + r, sy[i]);
            ctx.arc(sx[i], sy[i], r, 0, TAU);
          }
          ctx.fillStyle = t.kinds[c];
          ctx.fill();
        }
      }
      ctx.globalAlpha = 1;
    }

    // 2. Links, under the emphasised points they join.
    if (links?.length) {
      ctx.beginPath();
      for (const [a, b] of links) {
        if (!(a >= 0 && a < n && b >= 0 && b < n) || Number.isNaN(bx[a]) || Number.isNaN(bx[b]))
          continue;
        ctx.moveTo(sx[a], sy[a]);
        ctx.lineTo(sx[b], sy[b]);
      }
      ctx.strokeStyle = t.attention;
      ctx.lineWidth = 1.5;
      ctx.lineCap = 'round';
      ctx.stroke();
    }

    // 3. Emphasised points, the selected one last.
    const emphasised = [...emphasis].filter((i) => i !== chosen);
    if (chosen !== null) emphasised.push(chosen);
    const big = (i: number) => Math.max(4.5, radius(i) + 1);
    for (const i of emphasised) {
      const r = big(i);
      ctx.beginPath();
      ctx.arc(sx[i], sy[i], r + 2, 0, TAU);
      ctx.fillStyle = t.surface;
      ctx.fill();
      ctx.beginPath();
      ctx.arc(sx[i], sy[i], r, 0, TAU);
      ctx.fillStyle = t.kinds[kindIndex[i]];
      ctx.fill();
    }
    if (chosen !== null) {
      ctx.beginPath();
      ctx.arc(sx[chosen], sy[chosen], big(chosen) + 4, 0, TAU);
      ctx.strokeStyle = t.text;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    // 4. Labels: emphasised points first, then (labels="all") whoever still has room.
    if (labels !== 'none') {
      ctx.font = t.font;
      ctx.textBaseline = 'middle';
      ctx.lineJoin = 'round';
      const charW = ctx.measureText('0').width;
      const LINE = 15;
      // Occupied rectangles, bucketed so an overlap test looks at a handful of them.
      const BW = 128;
      const BH = 32;
      const cols = Math.ceil(w / BW) + 2;
      const taken = new Map<number, number[]>();
      const rects: number[] = [];
      const visit = (
        x0: number,
        y0: number,
        x1: number,
        y1: number,
        fn: (bucket: number) => boolean,
      ) => {
        for (let gy = Math.floor(y0 / BH); gy <= Math.floor(y1 / BH); gy++) {
          for (let gx = Math.floor(x0 / BW); gx <= Math.floor(x1 / BW); gx++) {
            if (fn((gy + 1) * cols + gx + 1)) return true;
          }
        }
        return false;
      };
      const free = (x0: number, y0: number, x1: number, y1: number) =>
        !visit(x0, y0, x1, y1, (bucket) => {
          const list = taken.get(bucket);
          if (!list) return false;
          for (const j of list) {
            if (x0 < rects[j + 2] && x1 > rects[j] && y0 < rects[j + 3] && y1 > rects[j + 1])
              return true;
          }
          return false;
        });
      const take = (x0: number, y0: number, x1: number, y1: number) => {
        const j = rects.length;
        rects.push(x0, y0, x1, y1);
        visit(x0, y0, x1, y1, (bucket) => {
          const list = taken.get(bucket);
          if (list) list.push(j);
          else taken.set(bucket, [j]);
          return false;
        });
      };
      // With labels="all", a coarse bitmap of where the dots are: ordinary labels stay off them.
      const CELL = 4;
      const gw = Math.ceil(w / CELL) + 1;
      const gh = Math.ceil(h / CELL) + 1;
      const dotsAt = labels === 'all' ? new Uint8Array(gw * gh) : null;
      if (dotsAt) {
        for (const i of seen) {
          const r = radius(i);
          const gx0 = Math.max(0, Math.floor((sx[i] - r) / CELL));
          const gx1 = Math.min(gw - 1, Math.floor((sx[i] + r) / CELL));
          const gy0 = Math.max(0, Math.floor((sy[i] - r) / CELL));
          const gy1 = Math.min(gh - 1, Math.floor((sy[i] + r) / CELL));
          for (let gy = gy0; gy <= gy1; gy++)
            for (let gx = gx0; gx <= gx1; gx++) dotsAt[gy * gw + gx] = 1;
        }
      }
      const offDots = (x0: number, y0: number, x1: number, y1: number) => {
        if (!dotsAt) return true;
        const gx1 = Math.min(gw - 1, Math.floor(x1 / CELL));
        const gy1 = Math.min(gh - 1, Math.floor(y1 / CELL));
        for (let gy = Math.max(0, Math.floor(y0 / CELL)); gy <= gy1; gy++) {
          for (let gx = Math.max(0, Math.floor(x0 / CELL)); gx <= gx1; gx++) {
            if (dotsAt[gy * gw + gx]) return false;
          }
        }
        return true;
      };
      const write = (text: string, x: number, y: number, strong: boolean) => {
        ctx.lineWidth = 3.5;
        ctx.strokeStyle = t.surface;
        ctx.strokeText(text, x, y);
        ctx.fillStyle = strong ? t.text : t.text2;
        ctx.fillText(text, x, y);
      };
      /**
       * Tries the spots around a point. A strong label also tries further out (joined to
       * its point by a leader), and with `must` is placed even when nothing is free.
       */
      const place = (i: number, r: number, strong: boolean, must: boolean) => {
        const text = points[i].label;
        if (!text) return;
        const tw = text.length * charW;
        const px = sx[i];
        const py = sy[i];
        const half = LINE / 2;
        const put = (x: number, y: number, leader: boolean) => {
          take(x - 3, y - half, x + tw + 3, y + half);
          if (leader) {
            const ex = clamp(px, x, x + tw);
            const ey = clamp(py, y - half + 3, y + half - 3);
            const d = Math.max(1, Math.hypot(ex - px, ey - py));
            ctx.beginPath();
            ctx.moveTo(px + ((ex - px) / d) * (r + 1), py + ((ey - py) / d) * (r + 1));
            ctx.lineTo(ex, ey);
            ctx.strokeStyle = t.text2;
            ctx.lineWidth = 1;
            ctx.stroke();
          }
          write(text, x, y, strong);
        };
        for (const extra of strong ? [0, 12, 26, 42] : [0]) {
          const gap = r + 5 + extra;
          const diag = gap * 0.72;
          const spots: [number, number][] = [
            [px + gap, py],
            [px - gap - tw, py],
          ];
          if (strong) {
            spots.push(
              [px - tw / 2, py - gap - half + 2],
              [px - tw / 2, py + gap + half - 2],
              [px + diag, py - diag],
              [px + diag, py + diag],
              [px - diag - tw, py - diag],
              [px - diag - tw, py + diag],
            );
          }
          for (const [x, y] of spots) {
            if (x < L + 2 || x + tw > R - 2 || y - half < T || y + half > B) continue;
            if (!free(x - 3, y - half, x + tw + 3, y + half)) continue;
            if (!strong && !offDots(x + 1, y - half + 3, x + tw - 1, y + half - 3)) continue;
            put(x, y, extra > 0);
            return;
          }
        }
        if (must) put(clamp(px + r + 5, L + 2, Math.max(L + 2, R - 2 - tw)), py, false);
      };

      // Labels stay out from under the zoom buttons.
      if (zoomable) take(R - (zoomed ? 172 : 72), T, R, T + 44);
      // Emphasised dots are obstacles for every label.
      for (const i of emphasised) {
        const r = big(i) + 2;
        take(sx[i] - r, sy[i] - r, sx[i] + r, sy[i] + r);
      }
      const inView = (i: number) => sx[i] >= L && sx[i] <= R && sy[i] >= T && sy[i] <= B;
      if (chosen !== null && inView(chosen)) place(chosen, big(chosen) + 3, true, true);
      if (labels === 'highlight' || labels === 'all') {
        for (const i of emphasised) if (i !== chosen && inView(i)) place(i, big(i), true, true);
      }
      if (labels === 'all') {
        ctx.globalAlpha = dimRest ? 0.45 : 1;
        for (const i of seen) if (!emphasis.has(i) && inView(i)) place(i, radius(i), false, false);
        ctx.globalAlpha = 1;
      }
    }

    ctx.restore();
  }

  $effect(draw);

  // ── Hover, selection, gestures ─────────────────────────────────────────
  let hover = $state<number | null>(null);
  let dragging = $state(false);
  let active = $state(false);

  function setHover(index: number | null) {
    if (index === hover) return;
    hover = index;
    onhover?.(index);
  }

  function select(index: number | null) {
    selected = index;
    onselect?.(index);
  }

  const pointers = new Map<number, { x: number; y: number }>();
  let press = { x: 0, y: 0, moved: false };
  let pinch = { dist: 1, x: 0, y: 0 };

  function local(event: { clientX: number; clientY: number }) {
    const rect = canvas!.getBoundingClientRect();
    return { x: event.clientX - rect.left, y: event.clientY - rect.top };
  }

  function pinchState() {
    const [a, b] = [...pointers.values()];
    return {
      dist: Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)),
      x: (a.x + b.x) / 2,
      y: (a.y + b.y) / 2,
    };
  }

  function onpointerdown(event: PointerEvent) {
    if (!canvas || (event.pointerType === 'mouse' && event.button !== 0)) return;
    const pos = local(event);
    pointers.set(event.pointerId, pos);
    canvas.setPointerCapture(event.pointerId);
    if (pointers.size === 1) {
      press = { ...pos, moved: false };
    } else if (pointers.size === 2) {
      press.moved = true;
      pinch = pinchState();
    }
  }

  function onpointermove(event: PointerEvent) {
    if (!canvas) return;
    const pos = local(event);
    const before = pointers.get(event.pointerId);
    if (!before) {
      setHover(nearest(pos.x, pos.y, HIT_RADIUS));
      return;
    }
    pointers.set(event.pointerId, pos);
    if (pointers.size === 1) {
      if (!press.moved && Math.hypot(pos.x - press.x, pos.y - press.y) > 4) press.moved = true;
      if (press.moved && zoomable && zoomed) {
        dragging = true;
        setHover(null);
        panBy(pos.x - before.x, pos.y - before.y);
      }
    } else if (pointers.size === 2 && zoomable) {
      const now = pinchState();
      setHover(null);
      zoomAt(now.x, now.y, now.dist / pinch.dist);
      panBy(now.x - pinch.x, now.y - pinch.y);
      pinch = now;
    }
  }

  function onpointerup(event: PointerEvent) {
    if (!pointers.delete(event.pointerId)) return;
    if (canvas?.hasPointerCapture(event.pointerId)) canvas.releasePointerCapture(event.pointerId);
    if (pointers.size > 0) return;
    dragging = false;
    if (!press.moved) {
      const pos = local(event);
      const touch = event.pointerType !== 'mouse';
      const hit = nearest(pos.x, pos.y, touch ? HIT_RADIUS_TOUCH : HIT_RADIUS);
      if (touch) setHover(hit);
      select(hit);
    }
  }

  function onpointercancel(event: PointerEvent) {
    pointers.delete(event.pointerId);
    if (pointers.size === 0) dragging = false;
  }

  function onpointerleave(event: PointerEvent) {
    if (pointers.size === 0 && event.pointerType === 'mouse') setHover(null);
  }

  function onwheel(event: WheelEvent) {
    if (!zoomable) return;
    const pinching = event.ctrlKey || event.metaKey;
    // The plain wheel belongs to the page until the map has been clicked or focused.
    if (!pinching && !active) return;
    // Zooming out of the whole map does nothing: let the page scroll.
    if (event.deltaY > 0 && !zoomed) return;
    event.preventDefault();
    const pos = local(event);
    const unit = event.deltaMode === 1 ? 16 : 1;
    zoomAt(pos.x, pos.y, Math.exp(-event.deltaY * unit * (pinching ? 0.01 : 0.002)));
    setHover(nearest(pos.x, pos.y, HIT_RADIUS));
  }

  /** Screen position of a point in the current view. */
  const screenOf = (i: number) => ({ x: base.x[i] * view.k + tx, y: base.y[i] * view.k + ty });
  const onScreen = (p: { x: number; y: number }) =>
    p.x >= plotLeft && p.x <= plotRight && p.y >= plotTop && p.y <= plotBottom;

  /** The buttons and keys zoom on the selected point while it is in view, else on the centre. */
  function zoomStep(factor: number) {
    const at = selected !== null && selected < points.length ? screenOf(selected) : null;
    if (at && onScreen(at)) zoomAt(at.x, at.y, factor);
    else zoomAt((plotLeft + plotRight) / 2, (plotTop + plotBottom) / 2, factor);
  }

  /** The nearest point in view in a direction, from the hovered (or selected, or central) one. */
  function walk(dx: number, dy: number) {
    const from = hover ?? selected;
    const origin =
      from !== null && from < points.length && onScreen(screenOf(from))
        ? screenOf(from)
        : { x: (plotLeft + plotRight) / 2, y: (plotTop + plotBottom) / 2 };
    if (from === null || !onScreen(screenOf(from))) {
      setHover(nearest(origin.x, origin.y, Math.max(plotW, plotH)));
      return;
    }
    let best: number | null = null;
    let bestScore = Infinity;
    for (let i = 0; i < points.length; i++) {
      if (i === from || Number.isNaN(base.x[i])) continue;
      const p = screenOf(i);
      if (!onScreen(p)) continue;
      const along = (p.x - origin.x) * dx + (p.y - origin.y) * dy;
      const across = Math.abs((p.x - origin.x) * dy) + Math.abs((p.y - origin.y) * dx);
      if (along <= 0.5 || across > along * 1.5) continue;
      const score = along + across * 2;
      if (score < bestScore) {
        bestScore = score;
        best = i;
      }
    }
    if (best !== null) setHover(best);
  }

  function onkeydown(event: KeyboardEvent) {
    const arrows: Record<string, [number, number]> = {
      ArrowLeft: [-1, 0],
      ArrowRight: [1, 0],
      ArrowUp: [0, -1],
      ArrowDown: [0, 1],
    };
    const arrow = arrows[event.key];
    if (arrow && event.shiftKey) {
      walk(arrow[0], arrow[1]);
    } else if (arrow && zoomable && zoomed) {
      setHover(null);
      panBy(-arrow[0] * 56, -arrow[1] * 56);
    } else if (zoomable && (event.key === '+' || event.key === '=')) {
      zoomStep(1.5);
    } else if (zoomable && (event.key === '-' || event.key === '_') && zoomed) {
      zoomStep(1 / 1.5);
    } else if (zoomable && event.key === '0' && zoomed) {
      resetView();
    } else if ((event.key === 'Enter' || event.key === ' ') && hover !== null) {
      select(hover);
    } else if (event.key === 'Escape' && (hover !== null || selected !== null)) {
      if (hover !== null) setHover(null);
      else select(null);
    } else {
      return;
    }
    // The map used the key: an enclosing Scene must not act on it as well.
    event.preventDefault();
    event.stopPropagation();
  }

  // ── Tooltip ────────────────────────────────────────────────────────────
  const groupOf = $derived(new Map((groups ?? []).map((g) => [g.id, g])));

  const tip = $derived.by(() => {
    if (hover === null || hover >= points.length || dragging) return null;
    const p = points[hover];
    const at = screenOf(hover);
    if (Number.isNaN(at.x) || !onScreen(at)) return null;
    const name = labels !== 'none' ? (p.label ?? '') : '';
    const group = p.group !== undefined ? groupOf.get(p.group) : undefined;
    const coords =
      axes || (!name && !group)
        ? `${axes && xLabel ? xLabel : 'x'} ${fmtAuto(p.x)}  ${axes && yLabel ? yLabel : 'y'} ${fmtAuto(p.y)}`
        : '';
    const r = Math.max(4.5, (p.r ?? 4) + 1);
    // Size from the mono metrics, to keep the box inside the map.
    const w =
      Math.max(monoWidth(name), group ? monoWidth(group.label) + 16 : 0, monoWidth(coords)) + 22;
    const h = [name, group, coords].filter(Boolean).length * 17 + 14;
    const fitsRight = at.x + 12 + w <= width;
    const fitsLeft = at.x - 12 - w >= 0;
    return {
      at,
      r,
      name,
      group,
      coords,
      color: kindVar(KINDS[kindIndex[hover]]),
      flip: !fitsRight && fitsLeft,
      x: fitsRight || fitsLeft ? at.x : Math.max(-12, width - 12 - w),
      // Above the point; below it when there is no room above.
      y: at.y - r - 2 < h + 10 ? at.y + r + h + 22 : at.y - r - 2,
    };
  });

  const legendItems = $derived(
    (groups ?? []).map((g) => ({ kind: g.kind, label: g.label, mark: 'dot' as const })),
  );
</script>

<div class="scatter">
  {#if legendItems.length}
    <div class="legend"><Legend items={legendItems} /></div>
  {/if}

  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div
    class="plot"
    class:is-active={active}
    style:height={`${height}px`}
    use:box.observe
    onfocusin={() => (active = true)}
    onfocusout={(event) => {
      if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
        active = false;
        setHover(null);
      }
    }}
  >
    <svg class="axes" {width} {height} aria-hidden="true">
      <Axes
        x={viewX}
        y={viewY}
        {width}
        {height}
        {margin}
        xTicks={gridTicks?.x}
        yTicks={gridTicks?.y}
        {xLabel}
        {yLabel}
        grid="both"
        baseline={axes ? 'both' : 'none'}
        labels={axes}
      />
    </svg>

    <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_interactive_element_to_noninteractive_role -->
    <canvas
      bind:this={canvas}
      class:is-zoomed={zoomed}
      class:is-dragging={dragging}
      class:is-over={hover !== null}
      style:touch-action={!zoomable ? 'auto' : zoomed ? 'none' : 'pan-x pan-y'}
      role="img"
      aria-label={label}
      tabindex="0"
      {onpointerdown}
      {onpointermove}
      {onpointerup}
      {onpointercancel}
      {onpointerleave}
      {onwheel}
      {onkeydown}
      ondblclick={() => zoomable && resetView()}
    ></canvas>

    {#if tip}
      <span
        class="probe"
        style:left={`${tip.at.x}px`}
        style:top={`${tip.at.y}px`}
        style:--d={`${(tip.r + 3) * 2}px`}
        aria-hidden="true"
      ></span>
    {/if}

    {#if zoomable}
      <div class="tools" style:top={`${plotTop + 8}px`} style:right={`${width - plotRight + 8}px`}>
        {#if zoomed}
          <button type="button" class="tool is-text" onclick={resetView}>Reset view</button>
        {/if}
        <button
          type="button"
          class="tool"
          onclick={() => zoomStep(1 / 1.5)}
          disabled={!zoomed}
          aria-label="Zoom out"
        >
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
            <path
              d="M3.5 8h9"
              fill="none"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
            />
          </svg>
        </button>
        <button
          type="button"
          class="tool"
          onclick={() => zoomStep(1.5)}
          disabled={view.k >= MAX_ZOOM}
          aria-label="Zoom in"
        >
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
            <path
              d="M3.5 8h9M8 3.5v9"
              fill="none"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
            />
          </svg>
        </button>
      </div>
      <span
        class="hint"
        style:left={`${plotLeft + 8}px`}
        style:bottom={`${height - plotBottom + 8}px`}
        aria-hidden="true"
      >
        Click, then scroll to zoom
      </span>
    {/if}

    <Tooltip
      x={tip?.x ?? 0}
      y={tip?.y ?? 0}
      visible={tip !== null}
      bound={tip?.flip ? tip.x : Infinity}
    >
      {#if tip}
        {#if tip.name}<div class="tip-name">{tip.name}</div>{/if}
        {#if tip.group}
          <div class="tip-group">
            <span class="tip-dot" style:--c={tip.color} aria-hidden="true"></span>{tip.group.label}
          </div>
        {/if}
        {#if tip.coords}<div class="tip-coords">{tip.coords}</div>{/if}
      {/if}
    </Tooltip>
  </div>
</div>

<style>
  .scatter {
    min-width: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
  }
  .legend {
    margin-bottom: var(--sp-2);
  }
  .plot {
    position: relative;
    min-width: 0;
  }
  .axes {
    position: absolute;
    inset: 0;
    display: block;
    pointer-events: none;
  }
  canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
    /* The canvas reads these back for its text. */
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    user-select: none;
    -webkit-user-select: none;
    border-radius: var(--r-chip);
  }
  canvas.is-zoomed {
    cursor: grab;
  }
  canvas.is-over {
    cursor: pointer;
  }
  canvas.is-dragging {
    cursor: grabbing;
  }
  canvas:focus {
    outline: none;
  }
  canvas:focus-visible {
    outline: var(--focus);
    outline-offset: 3px;
  }

  /* The hovered point's ring: an element, so hovering never redraws the canvas. */
  .probe {
    position: absolute;
    width: var(--d);
    height: var(--d);
    margin: calc(var(--d) / -2) 0 0 calc(var(--d) / -2);
    border-radius: 50%;
    border: 1.5px solid var(--text);
    pointer-events: none;
  }

  .tools {
    position: absolute;
    display: flex;
    gap: var(--sp-1);
  }
  .tool {
    display: inline-grid;
    place-items: center;
    min-width: 1.75rem;
    height: 1.75rem;
    padding: 0;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font: inherit;
    cursor: pointer;
    transition: background var(--t-fast) var(--ease);
  }
  .tool.is-text {
    padding: 0 var(--sp-2);
  }
  .tool:hover:not(:disabled) {
    background: color-mix(in oklab, var(--text) 16%, var(--surface-raised));
  }
  .tool:disabled {
    color: var(--text-3);
    cursor: default;
  }
  .tool:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }

  .hint {
    position: absolute;
    padding: 0.1rem 0.4rem;
    border-radius: var(--r-chip);
    background: var(--surface);
    color: var(--text-2);
    pointer-events: none;
    opacity: 0;
    transition: opacity var(--t-fast) var(--ease);
  }
  @media (hover: hover) {
    .plot:hover:not(.is-active) .hint {
      opacity: 1;
    }
  }

  .tip-name {
    font-weight: 600;
    color: var(--text);
  }
  .tip-group {
    display: flex;
    align-items: center;
    gap: 0.5em;
    color: var(--text-2);
  }
  .tip-dot {
    flex: none;
    width: 0.5rem;
    height: 0.5rem;
    border-radius: 50%;
    background: var(--c);
  }
  .tip-coords {
    color: var(--text-2);
    white-space: pre;
  }
</style>
