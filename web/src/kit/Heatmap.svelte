<!--
  Heatmap: a matrix of cells. Attention maps, weight matrices, similarity
  matrices, Q-values.

    <Heatmap label="Attention between tokens" values={attn} kind="attention"
             rowLabels={tokens} colLabels={tokens}
             rowTitle="query token" colTitle="key token"
             bind:selected onhover={(cell) => (hover = cell)} />

    <Heatmap label="Weights of layer 1" values={w} diverging />

  Sequential by default: one hue, more ink for more value. `diverging` is for
  signed values and is symmetric around zero. Hover a cell for its value;
  with focus on the grid the arrow keys move a cursor and Enter selects.
  Above 2,500 cells the cells are painted on a canvas.
-->
<script module lang="ts">
  /** A cell of the matrix, as passed to `onhover` and `onselect`. */
  export interface HeatmapCell {
    row: number;
    col: number;
    value: number;
  }

  type Triple = [number, number, number];

  /** Advance of the mono face at --fs-00 (12px): 0.6em. */
  const CH = 7.2;
  /** Cell counts above this are painted on a canvas. */
  const CANVAS_FROM = 2500;
  /** Strength of the lowest value, so that an empty cell still reads as a cell. */
  const FLOOR = 0.08;
  /** Opacity of cells outside the highlighted row or column. */
  const DIM = 0.4;

  const toLinear = (c: number) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  const toGamma = (c: number) =>
    c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055;

  /** Reads a computed colour ("rgb(1, 2, 3)" or "color(srgb 0.1 0.2 0.3)") as OKLab. */
  function parseOklab(css: string): Triple | null {
    const parts = css.match(/-?\d*\.?\d+(?:e-?\d+)?/g);
    if (!parts || parts.length < 3) return null;
    const unit = css.startsWith('rgb') ? 255 : 1;
    const [r, g, b] = parts.slice(0, 3).map((p) => toLinear(Number(p) / unit));
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    return [
      0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
      1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
      0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
    ];
  }

  /** OKLab to sRGB bytes. */
  function oklabToBytes([L, a, b]: Triple): Triple {
    const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
    const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
    const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
    const byte = (c: number) => Math.round(Math.min(1, Math.max(0, toGamma(c))) * 255);
    return [
      byte(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
      byte(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
      byte(-0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s),
    ];
  }

  /**
   * The same ramp as `kindMix`, as bytes for the canvas: 101 steps from the
   * surface to the colour, mixed in OKLab like the CSS.
   */
  function ramp(surface: Triple, colour: Triple): Uint8ClampedArray {
    const out = new Uint8ClampedArray(101 * 3);
    for (let i = 0; i <= 100; i++) {
      const t = i / 100;
      const mixed = surface.map((s, k) => s + (colour[k] - s) * t) as Triple;
      out.set(oklabToBytes(mixed), i * 3);
    }
    return out;
  }

  /**
   * Strength above which a cell is closer in lightness to the text than to the
   * surface, so its number must be printed in the surface colour instead.
   */
  function flipPoint(surface: Triple, text: Triple, colour: Triple): number {
    const reach = Math.abs(colour[0] - surface[0]);
    return reach < 1e-6 ? Infinity : Math.abs(text[0] - surface[0]) / (2 * reach);
  }

  const truncate = (text: string, chars: number) =>
    text.length <= chars ? text : `${text.slice(0, Math.max(1, chars - 1))}…`;

  const longest = (labels: readonly string[] | undefined) =>
    labels?.reduce((n, l) => Math.max(n, l.length), 0) ?? 0;
</script>

<script lang="ts">
  import { onMount } from 'svelte';
  import { clamp, linspace } from '@core/math';
  import { fmt } from '@core/format';
  import { ElementSize } from './chart/size.svelte';
  import Tooltip from './chart/Tooltip.svelte';
  import { kindMix, signMix, type ColorKind } from './kinds';

  interface Props {
    /** The matrix, rows × cols. Non-finite values are drawn as empty cells. */
    values: readonly (readonly number[])[];
    /** One label per row, printed on the left. */
    rowLabels?: readonly string[];
    /** One label per column, printed on top. They turn upright when the cells are narrow. */
    colLabels?: readonly string[];
    /** What the numbers are. Sets the hue of the sequential ramp. */
    kind?: ColorKind;
    /** Signed values: cool below zero, warm above, symmetric around zero. */
    diverging?: boolean;
    /** Values mapped to the ends of the ramp. Default: the data's extent (±max|v| when diverging). */
    domain?: [number, number];
    /** Print the number in each cell. "auto" prints when the cells are large enough. */
    showValues?: boolean | 'auto';
    /** How a value is printed in cells, tooltip and scale. */
    format?: (value: number) => string;
    /** Largest cell width in px. Cells shrink to fit the container. */
    cellSize?: number;
    /** Smallest cell width in px; below it the grid scrolls sideways. Default 10 (2 on canvas). */
    minCellSize?: number;
    /** Cell width divided by cell height. 1 is square. */
    aspect?: number;
    /** Keep this row at full strength and dim the others. */
    highlightRow?: number | null;
    /** Keep this column at full strength and dim the others. */
    highlightCol?: number | null;
    /** The selected cell (bindable). Clicking it again clears the selection. */
    selected?: { row: number; col: number } | null;
    /** Called when the pointer or the keyboard cursor enters a cell, and with null when it leaves. */
    onhover?: (cell: HeatmapCell | null) => void;
    /** Called when a cell is selected, and with null when the selection is cleared. */
    onselect?: (cell: HeatmapCell | null) => void;
    /** Names the rows, e.g. "query token". */
    rowTitle?: string;
    /** Names the columns, e.g. "key token". */
    colTitle?: string;
    /** Show the colour scale under the grid. */
    legend?: boolean;
    /** Where the grid sits when it is narrower than its container. */
    align?: 'start' | 'center';
    /** What the heatmap shows, for screen readers. */
    label: string;
  }

  let {
    values,
    rowLabels,
    colLabels,
    kind = 'vector',
    diverging = false,
    domain,
    showValues = 'auto',
    format,
    cellSize = 40,
    minCellSize,
    aspect = 1,
    highlightRow = null,
    highlightCol = null,
    selected = $bindable(null),
    onhover,
    onselect,
    rowTitle,
    colTitle,
    legend = true,
    align = 'center',
    label,
  }: Props = $props();

  const box = new ElementSize(640, 360);

  const rows = $derived(values.length);
  const cols = $derived(values.reduce((n, row) => Math.max(n, row.length), 0));
  const useCanvas = $derived(rows * cols > CANVAS_FROM);

  /** The two values at the ends of the ramp. */
  const scale = $derived.by(() => {
    let lo = Infinity;
    let hi = -Infinity;
    for (const row of values) {
      for (const v of row) {
        if (!Number.isFinite(v)) continue;
        if (v < lo) lo = v;
        if (v > hi) hi = v;
      }
    }
    if (lo > hi) [lo, hi] = [0, 1];
    if (diverging) {
      const reach = domain
        ? Math.max(Math.abs(domain[0]), Math.abs(domain[1]))
        : Math.max(Math.abs(lo), Math.abs(hi));
      const max = reach > 0 ? reach : 1;
      return { lo: -max, hi: max };
    }
    const [a, b] = domain ?? [lo, hi];
    return { lo: a, hi: b > a ? b : a + 1 };
  });

  const print = $derived.by(() => {
    if (format) return format;
    const reach = Math.max(Math.abs(scale.lo), Math.abs(scale.hi));
    const digits = reach >= 100 ? 0 : reach >= 10 ? 1 : 2;
    return (v: number) => fmt(v, digits);
  });

  /** Ink strength of a value: 0..1, negative for values below zero on a diverging scale. */
  function strength(v: number): number {
    if (!Number.isFinite(v)) return NaN;
    if (diverging) {
      const t = clamp(v / scale.hi, -1, 1);
      return (t < 0 ? -1 : 1) * (FLOOR + (1 - FLOOR) * Math.abs(t));
    }
    return FLOOR + (1 - FLOOR) * clamp((v - scale.lo) / (scale.hi - scale.lo), 0, 1);
  }

  function fill(s: number): string {
    if (Number.isNaN(s)) return 'transparent';
    return diverging ? signMix(s) : kindMix(kind, s);
  }

  // ── Layout, in real pixels ────────────────────────────────
  const g = $derived.by(() => {
    const width = box.width;
    const titleW = rowTitle ? 18 : 0;
    // Labels are measured in characters of the mono face, and cut to what the width allows.
    const rowChars = Math.min(longest(rowLabels), Math.floor(clamp(width * 0.3, 36, 148) / CH));
    const rowLabelW = rowChars ? rowChars * CH + 8 : 0;
    const left = Math.max(2, titleW + rowLabelW);
    const avail = Math.max(24, width - left - 2);

    // Cell size: as large as allowed, as small as needed, never below the minimum.
    // The gap follows the cell: 2px, 1px under 14px cells, none when cells are specks.
    const n = Math.max(1, cols);
    const raw = avail / n;
    const fit = (space: number) =>
      clamp(raw - space, minCellSize ?? (useCanvas ? 2 : 10), Math.max(1, cellSize));
    let gap = 2;
    let cellW = fit(gap);
    if (cellW < 14) cellW = fit((gap = 1));
    if (cellW < 4) cellW = fit((gap = 0));
    if (cellW >= 6) cellW = Math.floor(cellW);
    const cellH = cellW >= 6 ? Math.max(1, Math.round(cellW / aspect)) : cellW / aspect;
    const pitchX = cellW + gap;
    const pitchY = cellH + gap;
    const gridW = n * pitchX - gap;
    const gridH = Math.max(1, rows) * pitchY - gap;

    // Column labels lie flat when they fit their column, otherwise they stand upright.
    const colLongest = longest(colLabels);
    const flat = colLongest * CH + 6 <= pitchX;
    const colChars = flat ? colLongest : Math.min(colLongest, 13);
    const colLabelH = colLongest ? (flat ? 20 : colChars * CH + 8) : 0;
    const titleH = colTitle ? 20 : 0;
    const top = Math.max(2, titleH + colLabelH);

    const contentW = left + gridW + 2;
    const x0 = align === 'center' ? Math.max(0, Math.floor((width - contentW) / 2)) : 0;

    return {
      left,
      top,
      titleW,
      titleH,
      gap,
      cellW,
      cellH,
      pitchX,
      pitchY,
      gridW,
      gridH,
      flat,
      rowChars,
      colChars,
      rowEvery: Math.max(1, Math.ceil(13 / pitchY)),
      colEvery: flat ? 1 : Math.max(1, Math.ceil(13 / pitchX)),
      contentW,
      height: top + gridH + 2,
      x0,
      scrolls: contentW > width + 0.5,
      radius: gap === 2 && cellH >= 14 ? 'var(--r-chip)' : '0',
    };
  });

  const numbers = $derived.by(() => {
    if (useCanvas || showValues === false) return false;
    if (showValues === true) return true;
    const chars = Math.max(print(scale.lo).length, print(scale.hi).length);
    return g.cellW >= chars * CH + 6 && g.cellH >= 18;
  });

  const dimming = $derived(highlightRow !== null || highlightCol !== null);
  const lit = (r: number, c: number) => !dimming || r === highlightRow || c === highlightCol;

  /** With thinned labels, the active one is always shown and pushes its neighbours out. */
  const shows = (i: number, every: number, active: number | undefined) =>
    every <= 1 ||
    (active === undefined
      ? i % every === 0
      : i === active || (i % every === 0 && Math.abs(i - active) >= every));

  // ── Resolved colours: for the canvas, and to keep numbers readable ──
  let probe = $state<HTMLElement | null>(null);
  let theme = $state(0);
  let palette = $state<{
    surface: Triple;
    text: Triple;
    main: Triple;
    neg: Triple;
    pos: Triple;
  } | null>(null);

  onMount(() => {
    // Tokens change with the page theme; read them again when it flips.
    const observer = new MutationObserver(() => theme++);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['data-theme', 'class'],
    });
    return () => observer.disconnect();
  });

  $effect(() => {
    void theme;
    const node = probe;
    if (!node) return;
    const read = (token: string) => {
      node.style.color = `var(${token})`;
      return parseOklab(getComputedStyle(node).color);
    };
    const [surface, text, main, neg, pos] = [
      '--surface',
      '--text',
      `--c-${kind}`,
      '--c-neg',
      '--c-pos',
    ].map(read);
    palette = surface && text && main && neg && pos ? { surface, text, main, neg, pos } : null;
  });

  const flips = $derived(
    palette
      ? {
          main: flipPoint(palette.surface, palette.text, palette.main),
          neg: flipPoint(palette.surface, palette.text, palette.neg),
          pos: flipPoint(palette.surface, palette.text, palette.pos),
        }
      : { main: 0.7, neg: 0.8, pos: 0.8 },
  );

  /** Text colour for a number printed on a cell of this strength. */
  function ink(s: number): string {
    const at = diverging ? (s < 0 ? flips.neg : flips.pos) : flips.main;
    return Math.abs(s) > at ? 'var(--surface)' : 'var(--text)';
  }

  // ── Canvas painting (large matrices) ──────────────────────
  let canvas = $state<HTMLCanvasElement | null>(null);

  $effect(() => {
    const node = canvas;
    const colours = palette;
    if (!useCanvas || !node || !colours) return;
    const dpr = window.devicePixelRatio || 1;
    const w = Math.max(1, Math.round(g.gridW * dpr));
    const h = Math.max(1, Math.round(g.gridH * dpr));
    node.width = w;
    node.height = h;
    const ctx = node.getContext('2d');
    if (!ctx) return;

    const up = ramp(colours.surface, diverging ? colours.pos : colours.main);
    const down = diverging ? ramp(colours.surface, colours.neg) : up;
    const image = ctx.createImageData(w, h);
    const px = image.data;
    for (let r = 0; r < rows; r++) {
      const y0 = Math.round(r * g.pitchY * dpr);
      const y1 = Math.min(h, Math.max(y0 + 1, Math.round((r * g.pitchY + g.cellH) * dpr)));
      const row = values[r];
      for (let c = 0; c < row.length; c++) {
        const s = strength(row[c]);
        if (Number.isNaN(s)) continue;
        const lut = s < 0 ? down : up;
        const k = Math.round(Math.abs(s) * 100) * 3;
        const alpha = lit(r, c) ? 255 : Math.round(DIM * 255);
        const x0 = Math.round(c * g.pitchX * dpr);
        const x1 = Math.min(w, Math.max(x0 + 1, Math.round((c * g.pitchX + g.cellW) * dpr)));
        for (let y = y0; y < y1; y++) {
          let i = (y * w + x0) * 4;
          for (let x = x0; x < x1; x++) {
            px[i++] = lut[k];
            px[i++] = lut[k + 1];
            px[i++] = lut[k + 2];
            px[i++] = alpha;
          }
        }
      }
    }
    ctx.putImageData(image, 0, 0);
  });

  // ── Hover, keyboard cursor and selection ──────────────────
  let root = $state<HTMLElement | null>(null);
  let scroller = $state<HTMLElement | null>(null);
  let hit = $state<HTMLElement | null>(null);
  let active = $state<{ row: number; col: number } | null>(null);
  let tip = $state({ x: 0, y: 0 });

  const valueAt = (cell: { row: number; col: number }) => values[cell.row]?.[cell.col] ?? NaN;
  const rowName = (r: number) => rowLabels?.[r] ?? `row ${r}`;
  const colName = (c: number) => colLabels?.[c] ?? `col ${c}`;

  function setActive(cell: { row: number; col: number } | null) {
    if (cell?.row === active?.row && cell?.col === active?.col) return;
    active = cell;
    onhover?.(cell ? { ...cell, value: valueAt(cell) } : null);
  }

  function cellAt(event: MouseEvent): { row: number; col: number } | null {
    if (!hit || rows === 0 || cols === 0) return null;
    const rect = hit.getBoundingClientRect();
    return {
      row: clamp(Math.floor((event.clientY - rect.top) / g.pitchY), 0, rows - 1),
      col: clamp(Math.floor((event.clientX - rect.left) / g.pitchX), 0, cols - 1),
    };
  }

  function point(event: MouseEvent) {
    const cell = cellAt(event);
    if (!cell || !root) return;
    const rect = root.getBoundingClientRect();
    tip = { x: event.clientX - rect.left, y: event.clientY - rect.top };
    setActive(cell);
  }

  /** Moves the keyboard cursor, keeping it in view when the grid scrolls. */
  function moveTo(cell: { row: number; col: number }) {
    const x = g.left + cell.col * g.pitchX;
    if (scroller && g.scrolls) {
      if (x < scroller.scrollLeft + g.left) scroller.scrollLeft = x - g.left;
      const right = x + g.pitchX - scroller.clientWidth;
      if (right > scroller.scrollLeft) scroller.scrollLeft = right;
    }
    tip = {
      x: g.x0 + x + g.cellW / 2 - (scroller?.scrollLeft ?? 0),
      y: g.top + cell.row * g.pitchY + 4,
    };
    setActive(cell);
  }

  function select(cell: { row: number; col: number }) {
    const same = selected?.row === cell.row && selected?.col === cell.col;
    selected = same ? null : { row: cell.row, col: cell.col };
    onselect?.(same ? null : { ...cell, value: valueAt(cell) });
  }

  function onkeydown(event: KeyboardEvent) {
    if (rows === 0 || cols === 0) return;
    const from = active ?? selected ?? { row: 0, col: 0 };
    const steps: Record<string, [number, number]> = {
      ArrowUp: [-1, 0],
      ArrowDown: [1, 0],
      ArrowLeft: [0, -1],
      ArrowRight: [0, 1],
    };
    if (event.key in steps) {
      const [dr, dc] = steps[event.key];
      moveTo({ row: clamp(from.row + dr, 0, rows - 1), col: clamp(from.col + dc, 0, cols - 1) });
    } else if (event.key === 'Home') {
      moveTo({ row: from.row, col: 0 });
    } else if (event.key === 'End') {
      moveTo({ row: from.row, col: cols - 1 });
    } else if (event.key === 'Enter' || event.key === ' ') {
      moveTo(from);
      select(from);
    } else if (event.key === 'Escape' && selected) {
      selected = null;
      onselect?.(null);
    } else {
      return;
    }
    event.preventDefault();
  }

  function onfocus(event: FocusEvent) {
    // Only a keyboard focus places the cursor; a click already has the pointer's cell.
    if (!active && (event.currentTarget as HTMLElement).matches(':focus-visible')) {
      moveTo(selected ?? { row: 0, col: 0 });
    }
  }

  /** The outline drawn around a cell, grown a little so that it also shows on tiny cells. */
  function ring(cell: { row: number; col: number }, weight: number) {
    const grow = Math.max(weight / 2, (7 - g.cellW) / 2);
    return {
      x: g.left + cell.col * g.pitchX - grow,
      y: g.top + cell.row * g.pitchY - grow,
      width: g.cellW + 2 * grow,
      height: g.cellH + 2 * grow,
    };
  }

  const steps = $derived(linspace(scale.lo, scale.hi, diverging ? 9 : 7).map(strength));
</script>

<div class="heatmap" bind:this={root} use:box.observe>
  <span class="probe" bind:this={probe} aria-hidden="true"></span>
  <div class="scroll" class:is-scrolling={g.scrolls} bind:this={scroller}>
    <div class="plot" style:width={`${g.contentW}px`} style:margin-left={`${g.x0}px`}>
      {#if useCanvas}
        <canvas
          bind:this={canvas}
          style:left={`${g.left}px`}
          style:top={`${g.top}px`}
          style:width={`${g.gridW}px`}
          style:height={`${g.gridH}px`}
        ></canvas>
      {/if}

      <svg width={g.contentW} height={g.height} role="img" aria-label={label}>
        {#if colTitle}
          <text class="title" x={g.left} y="12">{colTitle}</text>
        {/if}
        {#if rowTitle}
          <text
            class="title"
            text-anchor="middle"
            transform={`translate(10 ${g.top + g.gridH / 2}) rotate(-90)`}
          >
            {rowTitle}
          </text>
        {/if}

        {#if rowLabels}
          {#each rowLabels.slice(0, rows) as text, r (r)}
            {#if shows(r, g.rowEvery, active?.row)}
              <text
                class="tick"
                class:is-on={r === active?.row || r === highlightRow || r === selected?.row}
                x={g.left - 8}
                y={g.top + r * g.pitchY + g.cellH / 2}
                text-anchor="end"
                dominant-baseline="central"
              >
                {truncate(text, g.rowChars)}
              </text>
            {/if}
          {/each}
        {/if}

        {#if colLabels}
          {#each colLabels.slice(0, cols) as text, c (c)}
            {#if shows(c, g.colEvery, active?.col)}
              {@const cx = g.left + c * g.pitchX + g.cellW / 2}
              {@const on = c === active?.col || c === highlightCol || c === selected?.col}
              {#if g.flat}
                <text class="tick" class:is-on={on} x={cx} y={g.top - 8} text-anchor="middle">
                  {text}
                </text>
              {:else}
                <text
                  class="tick"
                  class:is-on={on}
                  dominant-baseline="central"
                  transform={`translate(${cx} ${g.top - 8}) rotate(-90)`}
                >
                  {truncate(text, g.colChars)}
                </text>
              {/if}
            {/if}
          {/each}
        {/if}

        {#if !useCanvas}
          {#each values as row, r (r)}
            {#each row as v, c (c)}
              {@const s = strength(v)}
              {@const x = g.left + c * g.pitchX}
              {@const y = g.top + r * g.pitchY}
              <rect
                class="cell"
                class:is-empty={Number.isNaN(s)}
                {x}
                {y}
                width={g.cellW}
                height={g.cellH}
                style:rx={g.radius}
                style:fill={fill(s)}
                opacity={lit(r, c) ? undefined : DIM}
              />
              {#if numbers && !Number.isNaN(s)}
                <text
                  class="value"
                  x={x + g.cellW / 2}
                  y={y + g.cellH / 2}
                  text-anchor="middle"
                  dominant-baseline="central"
                  style:fill={ink(lit(r, c) ? s : s * DIM)}
                  opacity={lit(r, c) ? undefined : 0.6}
                >
                  {print(v)}
                </text>
              {/if}
            {/each}
          {/each}
        {/if}

        {#if selected && selected.row < rows && selected.col < cols}
          <rect class="ring is-selected" {...ring(selected, 2)} style:rx={g.radius} />
        {/if}
        {#if active}
          <rect class="ring" {...ring(active, 1.5)} style:rx={g.radius} />
        {/if}
      </svg>

      <!-- An application region, not an image: it takes focus so the arrow keys can walk the cells. -->
      <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
      <div
        class="hit"
        bind:this={hit}
        role="application"
        tabindex="0"
        aria-label={`${label}. ${rows} rows, ${cols} columns. Arrow keys move between cells, Enter selects.`}
        style:left={`${g.left}px`}
        style:top={`${g.top}px`}
        style:width={`${g.gridW}px`}
        style:height={`${g.gridH}px`}
        onpointermove={point}
        onpointerdown={point}
        onpointerleave={(event) => event.pointerType !== 'touch' && setActive(null)}
        onclick={(event) => {
          const cell = cellAt(event);
          if (cell) select(cell);
        }}
        {onkeydown}
        {onfocus}
        onblur={() => setActive(null)}
      ></div>
    </div>
  </div>

  {#if legend && rows > 0 && cols > 0}
    <div class="scale" style:margin-left={`${g.scrolls ? 0 : g.x0 + g.left}px`}>
      <span>{print(scale.lo)}</span>
      <span class="steps" aria-hidden="true">
        {#each steps as s, i (i)}<i style:background={fill(s)}></i>{/each}
      </span>
      <span>{print(scale.hi)}</span>
    </div>
  {/if}

  <Tooltip x={tip.x} y={tip.y} visible={active !== null} bound={box.width}>
    {#if active}
      <span class="tip-where">{rowName(active.row)} → {colName(active.col)}</span>
      <strong>{Number.isFinite(valueAt(active)) ? print(valueAt(active)) : '–'}</strong>
    {/if}
  </Tooltip>
</div>

<style>
  .heatmap {
    position: relative;
    min-width: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  .probe {
    display: none;
  }
  .scroll.is-scrolling {
    overflow-x: auto;
    overscroll-behavior-x: contain;
    /* Room for the focus ring, which would otherwise be cut by the scroll box. */
    padding-bottom: var(--sp-2);
  }
  .plot {
    position: relative;
  }
  svg {
    display: block;
    max-width: none;
    overflow: visible;
  }
  canvas {
    position: absolute;
    max-width: none;
    image-rendering: pixelated;
  }

  text {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
  }
  .title {
    fill: var(--text-3);
  }
  .tick {
    fill: var(--text-2);
  }
  .tick.is-on {
    fill: var(--text);
    font-weight: 700;
  }
  .value {
    pointer-events: none;
  }
  .cell.is-empty {
    stroke: var(--grid-strong);
    stroke-width: 1;
  }
  .ring {
    fill: none;
    stroke: var(--text);
    stroke-width: 1.5;
    opacity: 0.8;
    pointer-events: none;
  }
  .ring.is-selected {
    stroke-width: 2;
    opacity: 1;
  }

  .hit {
    position: absolute;
    cursor: crosshair;
    border-radius: var(--r-chip);
    touch-action: pan-x pan-y;
  }
  .hit:focus-visible {
    outline: var(--focus);
    outline-offset: 3px;
  }

  .scale {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    margin-top: var(--sp-3);
    color: var(--text-3);
    white-space: nowrap;
  }
  .steps {
    display: inline-flex;
    gap: 1px;
  }
  .steps i {
    width: 14px;
    height: 8px;
    border-radius: 2px;
  }

  .tip-where {
    color: var(--text-2);
    margin-right: 0.6em;
  }
</style>
