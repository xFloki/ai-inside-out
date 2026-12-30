<!--
  LineChart: one or a few series over a continuous x. Loss curves, learning-rate
  schedules, accuracy against budget.

    <LineChart
      label="Training and validation loss over 60 epochs"
      series={[
        { name: 'training', kind: 'grad', points: train },
        { name: 'validation', kind: 'neutral', points: val, dashed: true },
      ]}
      xLabel="epoch" yLabel="loss" logY
      cursor={epoch} dimAfterCursor
      oncursor={(x, dragging) => dragging && x !== null && tl.seek(x / 60 * tl.duration)}
    />

  `cursor` is how a Scene shows "now": a playhead with a dot on every series.
  Hover (or focus the chart and press ←/→) for a crosshair that snaps to the
  nearest x and lists every series there. Lines are named at their ends when
  there is room, otherwise in a Legend above. One y axis, always.

  Each series' points must be sorted by x. Non-finite values (and values ≤ 0 on
  a log axis) are skipped and break the line.
-->
<script module lang="ts">
  import type { ColorKind } from './kinds';

  /** One line of a LineChart. */
  export interface LineSeries {
    /** Shown at the line's end, in the legend and in the tooltip. */
    name: string;
    /** What the line is: picks its color. */
    kind: ColorKind;
    /** Sorted by x. `[x, y]` pairs or `{ x, y }` objects. */
    points: readonly (readonly [number, number])[] | readonly { x: number; y: number }[];
    /** Dashed stroke: a second way to tell lines apart (e.g. validation against training). */
    dashed?: boolean | 'dotted';
    /** Fill a light wash under the line. */
    area?: boolean;
  }

  /** An annotation: a labeled point (with `y`) or a labeled vertical line (without). */
  export interface LineMarker {
    x: number;
    y?: number;
    label: string;
    kind?: ColorKind;
  }
</script>

<script lang="ts">
  import { scaleLinear, scaleLog } from 'd3-scale';
  import { area as d3area, curveLinear, curveMonotoneX, line as d3line } from 'd3-shape';
  import { bisectCenter } from 'd3-array';
  import { fmtAuto } from '@core/format';
  import { clamp, lerp } from '@core/math';
  import { kindVar } from './kinds';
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
    /** The lines. A color means the series' kind, so two series rarely share one. */
    series: readonly LineSeries[];
    /** What the chart shows, for screen readers. */
    label: string;
    /** Title of the x axis; also heads the tooltip. */
    xLabel?: string;
    /** Title of the y axis. */
    yLabel?: string;
    /** Fixed x range. Default: the extent of the data. */
    xDomain?: readonly [number, number];
    /** Fixed y range. Default: the extent of the data, rounded outwards. */
    yDomain?: readonly [number, number];
    /** Fixed x ticks, for an x that is a list of settings. Default: chosen from the range. */
    xTicks?: readonly number[];
    /** Logarithmic y axis. */
    logY?: boolean;
    /** Logarithmic x axis. */
    logX?: boolean;
    /** Height of the chart in pixels. The width follows the container. */
    height?: number;
    /** How x values are printed (ticks and tooltip). */
    xFormat?: (value: number) => string;
    /** How y values are printed (ticks and tooltip). */
    yFormat?: (value: number) => string;
    /** An x value marked as "now": a playhead line and a dot on each series. */
    cursor?: number | null;
    /** Draw the part of every line after the cursor dimmed. */
    dimAfterCursor?: boolean;
    /** Pointer position in x units while hovering or dragging (null on leave), for scrubbing. */
    oncursor?: (x: number | null, dragging: boolean) => void;
    /** Annotations: labeled points, or labeled vertical lines when `y` is left out. */
    markers?: readonly LineMarker[];
    /** Draw a dot on every data point (for short series). */
    showPoints?: boolean;
    /** Round the line through the points (monotone, never overshoots). */
    smooth?: boolean;
    /** Where series names go. "auto": at the line ends if they fit, else a legend above. */
    legend?: 'auto' | 'direct' | 'legend' | 'none';
  }

  let {
    series,
    label,
    xLabel,
    yLabel,
    xDomain,
    yDomain,
    xTicks,
    logY = false,
    logX = false,
    height = 260,
    xFormat,
    yFormat,
    cursor = null,
    dimAfterCursor = false,
    oncursor,
    markers = [],
    showPoints = false,
    smooth = false,
    legend = 'auto',
  }: Props = $props();

  interface Pt {
    x: number;
    y: number;
  }

  const uid = $props.id();
  // svelte-ignore state_referenced_locally
  const box = new ElementSize(640, height);
  const width = $derived(box.width);

  const okX = (v: number) => Number.isFinite(v) && (!logX || v > 0);
  const okY = (v: number) => Number.isFinite(v) && (!logY || v > 0);
  const ok = (p: Pt) => okX(p.x) && okY(p.y);

  /** Every series with its points as objects; points without a usable x are dropped. */
  const data = $derived(
    series.map((s) => {
      const pts: Pt[] = [];
      for (const p of s.points) {
        const pt = Array.isArray(p) ? { x: p[0] as number, y: p[1] as number } : (p as Pt);
        if (okX(pt.x)) pts.push(pt);
      }
      return { name: s.name, kind: s.kind, dashed: s.dashed ?? false, area: s.area ?? false, pts };
    }),
  );

  /** Rounds a positive range outwards to 1-2-5 steps (or to decades when it spans two or more). */
  function niceLog(lo: number, hi: number): [number, number] {
    if (hi / lo >= 100) {
      return [
        Math.pow(10, Math.floor(Math.log10(lo) + 1e-9)),
        Math.pow(10, Math.ceil(Math.log10(hi) - 1e-9)),
      ];
    }
    const down = (v: number) => {
      const mag = Math.pow(10, Math.floor(Math.log10(v) + 1e-9));
      const m = v / mag;
      return (m >= 5 - 1e-9 ? 5 : m >= 2 - 1e-9 ? 2 : 1) * mag;
    };
    const up = (v: number) => {
      const mag = Math.pow(10, Math.floor(Math.log10(v) + 1e-9));
      const m = v / mag;
      return (m <= 1 + 1e-9 ? 1 : m <= 2 + 1e-9 ? 2 : m <= 5 + 1e-9 ? 5 : 10) * mag;
    };
    return [down(lo), up(hi)];
  }

  function extentOf(pick: (p: Pt) => number): [number, number] | null {
    let lo = Infinity;
    let hi = -Infinity;
    for (const s of data) {
      for (const p of s.pts) {
        if (!ok(p)) continue;
        const v = pick(p);
        if (v < lo) lo = v;
        if (v > hi) hi = v;
      }
    }
    return lo <= hi ? [lo, hi] : null;
  }

  const xDom = $derived.by((): [number, number] => {
    if (xDomain) return [xDomain[0], xDomain[1]];
    const e = extentOf((p) => p.x);
    if (!e) return logX ? [1, 10] : [0, 1];
    if (e[0] === e[1]) return logX ? [e[0] / 2, e[1] * 2] : [e[0] - 0.5, e[1] + 0.5];
    return e;
  });

  // Margins above and below the plot do not depend on the data, so the y axis can be laid out first.
  const frame = $derived(axisMargin({ xLabel, yLabel }));
  const plotTop = $derived(frame.top);
  const plotBottom = $derived(Math.max(frame.top + 20, height - frame.bottom));
  const yCount = $derived(tickCount(plotBottom - plotTop, 'y'));

  const yDom = $derived.by((): [number, number] => {
    if (yDomain) return [yDomain[0], yDomain[1]];
    const e = extentOf((p) => p.y);
    if (!e) return logY ? [0.1, 1] : [0, 1];
    if (logY) return e[0] === e[1] ? [e[0] / 2, e[1] * 2] : niceLog(e[0], e[1]);
    const [lo, hi] =
      e[0] === e[1] ? [e[0] - (Math.abs(e[0]) || 1) * 0.5, e[1] + (Math.abs(e[1]) || 1) * 0.5] : e;
    const nice = scaleLinear().domain([lo, hi]).nice(yCount).domain();
    return [nice[0], nice[1]];
  });

  const yScale = $derived(
    (logY ? scaleLog() : scaleLinear()).domain(yDom).range([plotBottom, plotTop]),
  );
  const yTicks = $derived(pickTicks(yScale, yCount));
  const yTickFormat = $derived(yFormat ?? tickFormatter(yTicks, !logY));

  /** The last drawable point of each series: where its end dot and its name go. */
  const ends = $derived(
    data.map((s) => {
      for (let i = s.pts.length - 1; i >= 0; i--) {
        const p = s.pts[i];
        if (ok(p) && p.x >= xDom[0] && p.x <= xDom[1]) return p;
      }
      return null;
    }),
  );

  const widestName = $derived(Math.max(0, ...data.map((s) => monoWidth(s.name))));

  /** "direct": names at the line ends. "legend": a legend above. */
  const naming = $derived.by((): 'direct' | 'legend' | 'none' => {
    if (legend !== 'auto') return legend;
    if (data.length < 2) return 'none';
    if (data.length > 4 || widestName + 14 > width * 0.2) return 'legend';
    const ys = ends.map((p) => (p ? yScale(p.y) : NaN));
    if (ys.some((v) => !Number.isFinite(v))) return 'legend';
    ys.sort((a, b) => a - b);
    for (let i = 1; i < ys.length; i++) if (ys[i] - ys[i - 1] < 15) return 'legend';
    return 'direct';
  });

  const margin = $derived(
    axisMargin({
      yTickLabels: yTicks.map(yTickFormat),
      xLabel,
      yLabel,
      right: naming === 'direct' ? Math.ceil(widestName) + 6 : 0,
    }),
  );
  const plotLeft = $derived(margin.left);
  const plotRight = $derived(Math.max(margin.left + 20, width - margin.right));

  const xScale = $derived(
    (logX ? scaleLog() : scaleLinear()).domain(xDom).range([plotLeft, plotRight]),
  );

  const curve = $derived(smooth ? curveMonotoneX : curveLinear);
  const lineGen = $derived(
    d3line<Pt>()
      .defined(ok)
      .x((p) => xScale(p.x))
      .y((p) => yScale(p.y))
      .curve(curve),
  );
  /** Areas hang from zero when it is in view, otherwise from the bottom of the plot. */
  const areaBase = $derived(!logY && yDom[0] < 0 && yDom[1] > 0 ? yScale(0) : plotBottom);
  const areaGen = $derived(
    d3area<Pt>()
      .defined(ok)
      .x((p) => xScale(p.x))
      .y1((p) => yScale(p.y))
      .y0(areaBase)
      .curve(curve),
  );

  const paths = $derived(
    data.map((s) => ({
      ...s,
      color: kindVar(s.kind),
      line: lineGen(s.pts) ?? '',
      fill: s.area ? (areaGen(s.pts) ?? '') : '',
    })),
  );

  const inPlot = (px: number, py: number) =>
    px >= plotLeft - 1 && px <= plotRight + 1 && py >= plotTop - 1 && py <= plotBottom + 1;

  /** Pixel position of a series at x: the point itself, or a point on the segment around x. */
  function at(pts: readonly Pt[], x: number): { px: number; py: number; y: number } | null {
    let lo = 0;
    let hi = pts.length - 1;
    if (hi < 0 || !Number.isFinite(x) || x < pts[0].x || x > pts[hi].x) return null;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (pts[mid].x <= x) lo = mid;
      else hi = mid;
    }
    const a = pts[lo];
    const b = pts[hi];
    const px = xScale(x);
    if (b.x === x) return ok(b) ? { px, py: yScale(b.y), y: b.y } : null;
    if (a.x === x) return ok(a) ? { px, py: yScale(a.y), y: a.y } : null;
    if (!ok(a) || !ok(b)) return null;
    const ax = xScale(a.x);
    const bx = xScale(b.x);
    const py = lerp(yScale(a.y), yScale(b.y), bx === ax ? 0 : (px - ax) / (bx - ax));
    return { px, py, y: yScale.invert(py) };
  }

  // ── Cursor: the caller's "now" ─────────────────────────────────────────
  const cursorX = $derived(
    cursor !== null && okX(cursor) && cursor >= xDom[0] && cursor <= xDom[1]
      ? xScale(cursor)
      : null,
  );
  const cursorDots = $derived(
    cursor === null || cursorX === null
      ? []
      : data.flatMap((s, i) => {
          const hit = at(s.pts, cursor);
          return hit && inPlot(hit.px, hit.py) ? [{ i, ...hit, color: kindVar(s.kind) }] : [];
        }),
  );
  const dim = $derived(dimAfterCursor && cursor !== null);
  /** Right edge of the part drawn at full strength. */
  const pastEdge = $derived(
    cursor === null ? plotRight : cursor <= xDom[0] ? plotLeft - 4 : (cursorX ?? plotRight + 4),
  );

  // ── Hover crosshair ────────────────────────────────────────────────────
  /** Every x that carries a point of some series, in order: the crosshair's stops. */
  const stops = $derived.by(() => {
    const set = new Set<number>();
    for (const s of data) {
      for (const p of s.pts) if (ok(p) && p.x >= xDom[0] && p.x <= xDom[1]) set.add(p.x);
    }
    const xs = [...set].sort((a, b) => a - b);
    return { xs, px: xs.map((x) => xScale(x)) };
  });

  let svg: SVGSVGElement | undefined = $state();
  let hover = $state<{ i: number; y: number; keyboard: boolean } | null>(null);
  let dragging = false;
  let reported: number | null = null;

  function report(x: number | null, drag: boolean) {
    if (x === null && reported === null) return;
    reported = x;
    oncursor?.(x, drag);
  }

  function clear() {
    hover = null;
    report(null, false);
  }

  function track(event: PointerEvent) {
    if (!svg) return;
    const rect = svg.getBoundingClientRect();
    const px = event.clientX - rect.left;
    const py = event.clientY - rect.top;
    if (!dragging && (px < plotLeft - 16 || px > plotRight + 16)) {
      if (event.pointerType !== 'touch') clear();
      return;
    }
    const cx = clamp(px, plotLeft, plotRight);
    if (stops.px.length) hover = { i: bisectCenter(stops.px, cx), y: py, keyboard: false };
    report(xScale.invert(cx), dragging);
  }

  function onpointerdown(event: PointerEvent) {
    if (event.button !== 0) return;
    dragging = true;
    svg?.setPointerCapture(event.pointerId);
    track(event);
  }

  function onpointerup(event: PointerEvent) {
    if (!dragging) return;
    dragging = false;
    if (svg?.hasPointerCapture(event.pointerId)) svg.releasePointerCapture(event.pointerId);
  }

  function onpointerleave(event: PointerEvent) {
    // A tap leaves its crosshair on screen; it goes when the chart loses focus.
    if (!dragging && event.pointerType !== 'touch') clear();
  }

  /** Where the keyboard crosshair starts: at the cursor if there is one, else at the last point. */
  function home(): number {
    const n = stops.xs.length;
    return cursor !== null && cursorX !== null ? bisectCenter(stops.px, cursorX) : n - 1;
  }

  function onfocus() {
    if (hover === null && stops.xs.length && svg?.matches(':focus-visible')) {
      hover = { i: home(), y: 0, keyboard: true };
    }
  }

  function onkeydown(event: KeyboardEvent) {
    const n = stops.xs.length;
    if (!n) return;
    const jump = event.shiftKey ? Math.max(1, Math.round(n / 10)) : 1;
    let i = hover?.i ?? null;
    switch (event.key) {
      case 'ArrowLeft':
        i = i === null ? home() : i - jump;
        break;
      case 'ArrowRight':
        i = i === null ? home() : i + jump;
        break;
      case 'Home':
        i = 0;
        break;
      case 'End':
        i = n - 1;
        break;
      case 'Escape':
        if (hover === null) return;
        clear();
        event.stopPropagation();
        return;
      default:
        return;
    }
    i = clamp(i, 0, n - 1);
    hover = { i, y: 0, keyboard: true };
    report(stops.xs[i], false);
    // The chart used the key: an enclosing Scene must not step as well.
    event.preventDefault();
    event.stopPropagation();
  }

  const plain = (v: number) =>
    Number.isInteger(v)
      ? Math.abs(v) >= 1000
        ? v.toLocaleString('en-US').replace('-', '−')
        : String(v).replace('-', '−')
      : fmtAuto(v);
  const xText = $derived(xFormat ?? plain);
  const yText = $derived(yFormat ?? plain);

  /** What the crosshair reads: its x, each series' value there, and where the tooltip sits. */
  const probe = $derived.by(() => {
    if (hover === null || hover.i >= stops.xs.length) return null;
    const x = stops.xs[hover.i];
    const px = stops.px[hover.i];
    const rows = data.map((s) => {
      const hit = at(s.pts, x);
      return {
        name: s.name,
        color: kindVar(s.kind),
        dashed: s.dashed,
        value: hit ? yText(hit.y) : '–',
        dot: hit && inPlot(hit.px, hit.py) ? hit : null,
      };
    });
    const head = `${xLabel ? `${xLabel} ` : ''}${xText(x)}`;

    // The tooltip's height, so it can be kept inside the chart. It minds its width itself.
    const h = (rows.length + 1) * 17 + 14;
    const dotsY = rows.flatMap((r) => (r.dot ? [r.dot.py] : []));
    const anchorY = hover.keyboard ? Math.min(plotBottom, ...dotsY) : hover.y;
    return {
      x,
      px,
      rows,
      head,
      tipY: clamp(anchorY, Math.min(h + 10, height), height),
    };
  });

  function markOf(dashed: boolean | 'dotted') {
    if (dashed === 'dotted') return 'dots' as const;
    return dashed ? ('dash' as const) : ('line' as const);
  }

  const legendItems = $derived(
    data.map((s) => ({
      kind: s.kind,
      label: s.name,
      mark: markOf(s.dashed),
    })),
  );

  /** How many series run through a label-sized box: used to keep marker labels off the lines. */
  function crossings(x0: number, x1: number, yc: number): number {
    let hits = 0;
    for (const s of data) {
      for (let sx = x0; sx <= x1 + 0.01; sx += Math.max(4, (x1 - x0) / 12)) {
        const hit = at(s.pts, xScale.invert(sx));
        if (hit && Math.abs(hit.py - yc) < 11) hits++;
      }
    }
    return hits;
  }

  interface Mark {
    i: number;
    px: number;
    py: number;
    point: boolean;
    label: string;
    color: string;
    tx: number;
    ty: number;
    leader: { x: number; y1: number; y2: number } | null;
  }

  const marks = $derived(
    markers.flatMap((m, i): Mark[] => {
      if (!okX(m.x) || m.x < xDom[0] || m.x > xDom[1]) return [];
      const px = xScale(m.x);
      const point = m.y !== undefined && okY(m.y);
      const py = point ? yScale(m.y as number) : plotTop;
      if (point && !inPlot(px, py)) return [];
      const w = monoWidth(m.label);
      const color = m.kind ? kindVar(m.kind) : 'var(--text-2)';
      if (!point) {
        // A vertical line: its label goes beside it, at the height where it crosses the fewest lines.
        let tx = px + 8;
        let yc = plotTop + 8;
        let fewest = Infinity;
        for (const y of [plotTop + 8, plotBottom - 10, (plotTop + plotBottom) / 2]) {
          for (const x0 of [px + 8, px - 8 - w]) {
            if (x0 < plotLeft + 2 || x0 + w > width - 2) continue;
            const hits = crossings(x0, x0 + w, y);
            if (hits < fewest) [fewest, tx, yc] = [hits, x0, y];
          }
        }
        if (fewest === Infinity)
          tx = clamp(px + 8, plotLeft + 2, Math.max(plotLeft + 2, width - 2 - w));
        return [{ i, px, py, point, label: m.label, color, tx, ty: yc + 4, leader: null }];
      }
      // A point: try the spots around it, then further out on a leader, and keep the
      // first one that crosses the fewest lines.
      const spots: [number, number, boolean][] = [
        [px + 9, py - 15, false],
        [px - 9 - w, py - 15, false],
        [px - w / 2, py - 19, false],
        [px + 9, py + 15, false],
        [px - 9 - w, py + 15, false],
        [px - w / 2, py + 19, false],
        [px - w / 2, py - 40, true],
        [px + 14, py - 40, true],
        [px - 14 - w, py - 40, true],
        [px - w / 2, py - 62, true],
        [px - w / 2, py + 40, true],
      ];
      let best: [number, number, boolean] | null = null;
      let bestHits = Infinity;
      for (const spot of spots) {
        const [x0, yc] = spot;
        if (x0 < plotLeft + 2 || x0 + w > width - 2 || yc - 8 < 0 || yc + 8 > plotBottom - 1)
          continue;
        const hits = crossings(x0, x0 + w, yc);
        if (hits < bestHits) {
          bestHits = hits;
          best = spot;
        }
      }
      best ??= [clamp(px + 9, plotLeft + 2, Math.max(plotLeft + 2, width - 2 - w)), py - 15, false];
      const [tx, yc, far] = best;
      const leader = far
        ? {
            x: clamp(px, tx + 6, tx + w - 6),
            y1: yc < py ? py - 7 : py + 7,
            y2: yc < py ? yc + 9 : yc - 9,
          }
        : null;
      return [{ i, px, py, point, label: m.label, color, tx, ty: yc + 4, leader }];
    }),
  );

  /** The dot that closes each line, where its name is written. */
  const endMarks = $derived.by(() => {
    // Without names, a dot at the end would read as a second cursor.
    if (naming === 'none' && cursor !== null) return [];
    const all = paths.flatMap((s, i) => {
      const end = ends[i];
      if (!end) return [];
      const px = xScale(end.x);
      const py = yScale(end.y);
      return inPlot(px, py) ? [{ i, px, py, x: end.x, name: s.name, color: s.color }] : [];
    });
    // Lines that end in a bunch get no dots: a stack of them would only hide the lines.
    const bunched = all.some((a) =>
      all.some((b) => a.i < b.i && Math.abs(a.px - b.px) < 10 && Math.abs(a.py - b.py) < 10),
    );
    return bunched && naming !== 'direct' ? [] : all;
  });

  const dots = $derived(
    showPoints
      ? paths.flatMap((s, i) =>
          s.pts.flatMap((p, j) => {
            if (!ok(p)) return [];
            const px = xScale(p.x);
            const py = yScale(p.y);
            return inPlot(px, py) ? [{ key: `${i}-${j}`, px, py, x: p.x, color: s.color }] : [];
          }),
        )
      : [],
  );
</script>

<div class="line-chart">
  {#if naming === 'legend'}
    <div class="legend"><Legend items={legendItems} /></div>
  {/if}

  <div class="plot" use:box.observe>
    <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
    <svg
      bind:this={svg}
      {width}
      {height}
      role="img"
      aria-label={label}
      tabindex="0"
      {onkeydown}
      {onfocus}
      onblur={clear}
      {onpointerdown}
      onpointermove={track}
      {onpointerup}
      onpointercancel={onpointerup}
      {onpointerleave}
    >
      <defs>
        <clipPath id={`${uid}-plot`}>
          <rect
            x={plotLeft - 2}
            y={plotTop - 3}
            width={plotRight - plotLeft + 4}
            height={plotBottom - plotTop + 6}
          />
        </clipPath>
        {#if dim}
          <clipPath id={`${uid}-past`}>
            <rect
              x={plotLeft - 2}
              y={plotTop - 3}
              width={Math.max(0, pastEdge - plotLeft + 2)}
              height={plotBottom - plotTop + 6}
            />
          </clipPath>
        {/if}
      </defs>

      <Axes
        x={xScale}
        y={yScale}
        {width}
        {height}
        {margin}
        {xTicks}
        {yTicks}
        {xFormat}
        yFormat={yTickFormat}
        {xLabel}
        {yLabel}
      />

      <g clip-path={`url(#${uid}-plot)`}>
        {#each paths as s, i (i)}
          {#if s.fill}
            <path
              class="area"
              d={s.fill}
              fill={s.color}
              clip-path={dim ? `url(#${uid}-past)` : undefined}
            />
          {/if}
          {#if dim}
            <path
              class="line is-ahead"
              class:is-dashed={s.dashed === true}
              class:is-dotted={s.dashed === 'dotted'}
              d={s.line}
              stroke={s.color}
            />
          {/if}
          <path
            class="line"
            class:is-dashed={s.dashed === true}
            class:is-dotted={s.dashed === 'dotted'}
            d={s.line}
            stroke={s.color}
            clip-path={dim ? `url(#${uid}-past)` : undefined}
          />
        {/each}
      </g>
      <!-- Outside the clip: a point on the edge of the plot is drawn whole. `dots` holds only visible ones. -->
      {#each dots as d (d.key)}
        <circle
          class="dot is-small"
          class:is-ahead={dim && cursor !== null && d.x > cursor}
          cx={d.px}
          cy={d.py}
          r="3.5"
          fill={d.color}
        />
      {/each}

      {#each marks as m (m.i)}
        {#if m.point}
          {#if m.leader}
            <line class="leader" x1={m.px} x2={m.leader.x} y1={m.leader.y1} y2={m.leader.y2} />
          {/if}
          <circle class="dot" cx={m.px} cy={m.py} r="4" fill={m.color} />
        {:else}
          <line
            class="mark-line"
            x1={m.px}
            x2={m.px}
            y1={plotTop}
            y2={plotBottom}
            stroke={m.color}
          />
        {/if}
        <text class="mark-label" x={m.tx} y={m.ty}>{m.label}</text>
      {/each}

      {#each endMarks as e (e.i)}
        <!-- With a cursor, only the dot at the cursor is drawn: it marks "now". -->
        {#if cursor === null}
          <circle
            class="dot"
            class:is-ahead={dim && cursor !== null && e.x > cursor}
            cx={e.px}
            cy={e.py}
            r="4"
            fill={e.color}
          />
        {/if}
        {#if naming === 'direct'}
          <text class="name" x={e.px + 10} y={e.py} dy="0.34em">{e.name}</text>
        {/if}
      {/each}

      {#if cursorX !== null}
        <g class="cursor">
          <line x1={cursorX} x2={cursorX} y1={plotTop - 2} y2={plotBottom} />
          <path d={`M${cursorX - 4.5},${plotTop - 8}h9v4l-4.5,4.5l-4.5,-4.5z`} />
        </g>
        {#each cursorDots as d (d.i)}
          <circle class="dot is-now" cx={d.px} cy={d.py} r="4.5" fill={d.color} />
        {/each}
      {/if}

      {#if probe}
        <line class="crosshair" x1={probe.px} x2={probe.px} y1={plotTop} y2={plotBottom} />
        {#each probe.rows as r, i (i)}
          {#if r.dot}
            <circle class="dot" cx={r.dot.px} cy={r.dot.py} r="4" fill={r.color} />
          {/if}
        {/each}
      {/if}
    </svg>

    <Tooltip x={probe?.px ?? 0} y={probe?.tipY ?? 0} visible={probe !== null} bound={width}>
      {#if probe}
        <div class="tip-head">{probe.head}</div>
        {#each probe.rows as r, i (i)}
          <div class="tip-row">
            <span
              class="tip-key"
              class:is-dashed={r.dashed === true}
              class:is-dotted={r.dashed === 'dotted'}
              style:--c={r.color}
              aria-hidden="true"
            ></span>
            <span class="tip-name">{r.name}</span>
            <strong>{r.value}</strong>
          </div>
        {/each}
      {/if}
    </Tooltip>
  </div>
</div>

<style>
  .line-chart {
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
  svg {
    display: block;
    overflow: visible;
    cursor: crosshair;
    touch-action: pan-y;
    user-select: none;
    -webkit-user-select: none;
    border-radius: var(--r-chip);
  }
  svg:focus {
    outline: none;
  }
  svg:focus-visible {
    outline: var(--focus);
    outline-offset: 4px;
  }

  .line {
    fill: none;
    stroke-width: 2;
    stroke-linejoin: round;
    stroke-linecap: round;
  }
  .line.is-dashed {
    stroke-dasharray: 6 5;
    stroke-linecap: butt;
  }
  .line.is-dotted {
    stroke-dasharray: 0 5;
  }
  .is-ahead {
    opacity: 0.4;
  }
  .area {
    opacity: 0.12;
  }

  /* A 2px ring in the surface color keeps a dot readable where it sits on a line. */
  .dot {
    stroke: var(--surface);
    stroke-width: 4;
    paint-order: stroke;
  }
  .dot.is-small {
    stroke-width: 3;
  }

  text {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .name {
    fill: var(--text);
  }
  .mark-line {
    stroke-width: 1.5;
    stroke-dasharray: 6 4;
  }
  .leader {
    stroke: var(--text-3);
    stroke-width: 1;
  }
  .mark-label {
    fill: var(--text-2);
    stroke: var(--surface);
    stroke-width: 4;
    stroke-linejoin: round;
    paint-order: stroke;
  }

  .cursor line {
    stroke: var(--text-2);
    stroke-width: 1;
    shape-rendering: crispEdges;
  }
  .cursor path {
    fill: var(--text);
  }
  .crosshair {
    stroke: var(--text-3);
    stroke-width: 1;
    shape-rendering: crispEdges;
  }

  .tip-head {
    color: var(--text-2);
    margin-bottom: 0.15rem;
  }
  .tip-row {
    display: flex;
    align-items: center;
    gap: 0.5em;
    color: var(--text);
  }
  .tip-key {
    flex: none;
    width: 0.875rem;
    height: 2px;
    border-radius: 1px;
    background: var(--c);
  }
  .tip-key.is-dashed {
    background: repeating-linear-gradient(90deg, var(--c) 0 4px, transparent 4px 7px);
  }
  .tip-key.is-dotted {
    background: repeating-linear-gradient(90deg, var(--c) 0 2px, transparent 2px 5px);
  }
  .tip-name {
    flex: 1 1 auto;
    margin-right: 0.6em;
  }
  .tip-row strong {
    font-weight: 600;
  }
</style>
