<!--
  BarList: horizontal labelled bars. Next-token probabilities, similarity
  scores, feature importances.

    <BarList label="Next-token probabilities" max={1} sorted limit={8}
             items={vocab.map((token, i) => ({ label: token, value: probs[i] }))}
             compare={probsBefore} bind:selected />

  Each row is a label, a bar anchored at the baseline, and the value in a
  tabular column. `compare` draws a ghost outline per row (before / after).
  Negative values grow to the left of a centred baseline.
-->
<script module lang="ts">
  import type { ColorKind } from './kinds';

  /** One bar. `kind` overrides the list's colour; `note` is shown in the tooltip. */
  export interface BarItem {
    label: string;
    value: number;
    kind?: ColorKind;
    note?: string;
  }

  interface Row {
    key: string;
    /** Index in `items`, or -1 for the folded "other" row. */
    index: number;
    label: string;
    value: number;
    kind: ColorKind;
    note?: string;
    ghost?: number;
  }
</script>

<script lang="ts">
  import { onMount } from 'svelte';
  import { flip } from 'svelte/animate';
  import { cubicOut } from 'svelte/easing';
  import { clamp, topK } from '@core/math';
  import { fmtAuto, fmtPct, showWhitespace as markWhitespace } from '@core/format';
  import { isCapturing } from './capture';
  import { ElementSize } from './chart/size.svelte';
  import Tooltip from './chart/Tooltip.svelte';
  import { kindVar } from './kinds';
  import { prefersReducedMotion } from './timeline.svelte';

  interface Props {
    /** The bars, in the order they are drawn unless `sorted`. */
    items: readonly BarItem[];
    /** What the values are: the colour of the bars. */
    kind?: ColorKind;
    /** Value at the full length of the track. Default: the largest value. Pass 1 for probabilities. */
    max?: number;
    /** How a value is printed. Default: percentages when max ≤ 1, otherwise `fmtAuto`. */
    format?: (value: number) => string;
    /** Index in `items` of the selected bar (bindable). Passing it (or `onselect`) makes rows selectable. */
    selected?: number | null;
    /** Called with the index in `items` of the newly selected bar, or null when cleared. */
    onselect?: (index: number | null) => void;
    /** Sort by value, largest first. Rows are keyed by label, so bars move instead of relabelling. */
    sorted?: boolean;
    /** Show only the N largest and fold the rest into one "other (n)" row. */
    limit?: number;
    /** Width of the label column, e.g. "6rem". Default: as wide as the longest label, up to 42%. */
    labelWidth?: string;
    /** Draw spaces and newlines in labels as visible marks, for token labels. */
    showWhitespace?: boolean;
    /** One ghost value per item, drawn as an outline behind the bar (before / after). */
    compare?: readonly number[];
    /** Names the ghost values in the tooltip. */
    compareLabel?: string;
    /** What the bars show, for screen readers. */
    label: string;
  }

  let {
    items,
    kind = 'prob',
    max,
    format,
    selected = $bindable(),
    onselect,
    sorted = false,
    limit,
    labelWidth,
    showWhitespace = false,
    compare,
    compareLabel = 'before',
    label,
  }: Props = $props();

  const box = new ElementSize(640, 200);
  const selectable = $derived(onselect !== undefined || selected !== undefined);

  const rows = $derived.by(() => {
    const seen = new Map<string, number>();
    const all = items.map((item, index): Row => {
      const n = seen.get(item.label) ?? 0;
      seen.set(item.label, n + 1);
      return {
        key: n === 0 ? `=${item.label}` : `=${item.label}#${n}`,
        index,
        label: showWhitespace ? markWhitespace(item.label) : item.label,
        value: item.value,
        kind: item.kind ?? kind,
        note: item.note,
        ghost: compare?.[index],
      };
    });

    let shown = all;
    let other: Row | null = null;
    if (limit !== undefined && all.length > limit) {
      const keep = new Set(
        topK(
          all.map((row) => row.value),
          Math.max(0, limit),
        ),
      );
      const rest = all.filter((row) => !keep.has(row.index));
      shown = all.filter((row) => keep.has(row.index));
      other = {
        key: 'other',
        index: -1,
        label: `other (${rest.length})`,
        value: rest.reduce((total, row) => total + row.value, 0),
        kind: 'neutral',
        ghost: compare ? rest.reduce((total, row) => total + (row.ghost ?? 0), 0) : undefined,
      };
    }
    if (sorted) shown = [...shown].sort((a, b) => b.value - a.value);
    return other ? [...shown, other] : shown;
  });

  /** Values below zero put the baseline in the middle of the track. */
  const signed = $derived(rows.some((row) => row.value < 0 || (row.ghost ?? 0) < 0));
  const reach = $derived.by(() => {
    if (max !== undefined && max > 0) return max;
    const top = rows.reduce(
      (m, row) => Math.max(m, Math.abs(row.value), Math.abs(row.ghost ?? 0)),
      0,
    );
    return top > 0 ? top : 1;
  });
  const print = $derived(format ?? (reach <= 1 ? fmtPct : fmtAuto));
  const valueChars = $derived(rows.reduce((n, row) => Math.max(n, print(row.value).length), 1));

  /** Position of a bar from the baseline to `value`, as CSS lengths on the track. */
  function span(value: number): string {
    const share = clamp(Math.abs(value) / reach, 0, 1) * (signed ? 50 : 100);
    const from = !signed ? 'left: 0' : value < 0 ? 'right: 50%' : 'left: 50%';
    return `${from}; width: ${share.toFixed(3)}%`;
  }

  // Bars slide to their new rank when the order changes: only live, never in a capture.
  let moving = $state(false);
  onMount(() => {
    moving = !isCapturing() && !prefersReducedMotion();
  });

  // ── Hover, focus and selection ────────────────────────────
  let root = $state<HTMLElement | null>(null);
  let buttons = $state<Record<string, HTMLButtonElement | null>>({});
  let hovered = $state<string | null>(null);
  let cursor = $state<string | null>(null);
  let tip = $state({ x: 0, y: 0 });

  const hoveredRow = $derived(rows.find((row) => row.key === hovered) ?? null);
  const hasTip = (row: Row) => row.note !== undefined || row.ghost !== undefined;
  const stop = $derived(
    rows.find((row) => row.key === cursor && row.index >= 0)?.key ??
      rows.find((row) => row.index === selected)?.key ??
      rows.find((row) => row.index >= 0)?.key,
  );

  function point(event: PointerEvent, row: Row) {
    if (!root) return;
    const rect = root.getBoundingClientRect();
    tip = { x: event.clientX - rect.left, y: event.clientY - rect.top };
    hovered = row.key;
  }

  function focus(event: FocusEvent, row: Row) {
    cursor = row.key;
    const node = (event.currentTarget as HTMLElement).parentElement;
    if (!root || !node) return;
    const rect = root.getBoundingClientRect();
    const at = node.getBoundingClientRect();
    tip = { x: at.left - rect.left + Math.min(at.width / 3, 120), y: at.top - rect.top + 4 };
    hovered = row.key;
  }

  function select(row: Row) {
    const next = selected === row.index ? null : row.index;
    selected = next;
    onselect?.(next);
  }

  function onkeydown(event: KeyboardEvent, row: Row) {
    const order = rows.filter((r) => r.index >= 0);
    const at = order.findIndex((r) => r.key === row.key);
    let to: number;
    if (event.key === 'ArrowDown') to = Math.min(order.length - 1, at + 1);
    else if (event.key === 'ArrowUp') to = Math.max(0, at - 1);
    else if (event.key === 'Home') to = 0;
    else if (event.key === 'End') to = order.length - 1;
    else return;
    event.preventDefault();
    buttons[order[to].key]?.focus();
  }
</script>

<div class="barlist" bind:this={root} use:box.observe>
  <ul
    class="rows"
    class:is-signed={signed}
    aria-label={label}
    style:--label-col={labelWidth ? `minmax(0, min(${labelWidth}, 45%))` : 'fit-content(42%)'}
    style:--value-col={`calc(${valueChars}ch + var(--sp-2))`}
  >
    {#each rows as row (row.key)}
      <li
        class="row"
        class:is-selected={row.index >= 0 && row.index === selected}
        class:is-hovered={row.key === hovered}
        class:is-other={row.index < 0}
        title={hasTip(row) ? undefined : row.label}
        animate:flip={{ duration: moving ? 240 : 0, easing: cubicOut }}
        onpointermove={(event) => point(event, row)}
        onpointerleave={() => (hovered = null)}
      >
        <span class="label">{row.label}</span>
        <span class="track">
          {#if row.ghost !== undefined}
            <span
              class="ghost"
              class:is-negative={row.ghost < 0}
              class:is-zero={row.ghost === 0}
              style={span(row.ghost)}
            ></span>
          {/if}
          <span
            class="bar"
            class:is-negative={row.value < 0}
            class:is-zero={row.value === 0}
            style={`${span(row.value)}; background: ${kindVar(row.kind)}`}
          ></span>
        </span>
        <span class="value">{print(row.value)}</span>
        {#if selectable && row.index >= 0}
          <button
            type="button"
            class="hit"
            bind:this={buttons[row.key]}
            tabindex={row.key === stop ? 0 : -1}
            aria-pressed={row.index === selected}
            aria-label={`${row.label}: ${print(row.value)}`}
            onclick={() => select(row)}
            onkeydown={(event) => onkeydown(event, row)}
            onfocus={(event) => focus(event, row)}
            onblur={() => (hovered = null)}
          ></button>
        {/if}
      </li>
    {/each}
  </ul>

  <Tooltip
    x={tip.x}
    y={tip.y}
    visible={hoveredRow !== null && hasTip(hoveredRow)}
    bound={box.width}
  >
    {#if hoveredRow}
      <strong>{hoveredRow.label}</strong>
      <span class="tip-value">
        {#if hoveredRow.ghost !== undefined}{compareLabel} {print(hoveredRow.ghost)} →{/if}
        {print(hoveredRow.value)}
      </span>
      {#if hoveredRow.note}<span class="tip-note">{hoveredRow.note}</span>{/if}
    {/if}
  </Tooltip>
</div>

<style>
  .barlist {
    position: relative;
    min-width: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  .rows {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    grid-template-columns: var(--label-col) minmax(2.5rem, 1fr) var(--value-col);
    column-gap: var(--sp-3);
  }
  .row {
    position: relative;
    grid-column: 1 / -1;
    display: grid;
    grid-template-columns: subgrid;
    align-items: center;
    min-height: 1.75rem;
    border-radius: var(--r-chip);
  }
  .row.is-hovered {
    background: color-mix(in oklab, var(--text) 7%, transparent);
  }
  .row.is-selected {
    background: color-mix(in oklab, var(--text) 13%, transparent);
  }

  .label {
    min-width: 0;
    padding-left: var(--sp-2);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: pre;
    color: var(--text);
  }
  .is-other .label,
  .is-other .value {
    color: var(--text-2);
  }
  .is-selected .label,
  .is-selected .value {
    font-weight: 700;
  }

  /* The track is as tall as the row, so its left edge reads as one continuous baseline. */
  .track {
    position: relative;
    align-self: stretch;
    border-left: 1px solid var(--text-3);
  }
  .is-signed .track {
    border-left: 0;
  }
  .is-signed .track::before {
    content: '';
    position: absolute;
    inset: 0 auto 0 50%;
    border-left: 1px solid var(--text-3);
  }
  .bar,
  .ghost {
    position: absolute;
    top: 50%;
    translate: 0 -50%;
    box-sizing: border-box;
    transition: width var(--t-med) var(--ease);
  }
  .bar {
    height: 0.75rem;
    min-width: 2px;
    border-radius: 0 4px 4px 0;
  }
  .ghost {
    height: 1.25rem;
    min-width: 3px;
    border: 1px solid var(--text-2);
    border-left: 0;
    border-radius: 0 5px 5px 0;
  }
  .bar.is-negative {
    border-radius: 4px 0 0 4px;
  }
  .ghost.is-negative {
    border: 1px solid var(--text-2);
    border-right: 0;
    border-radius: 5px 0 0 5px;
  }
  .is-zero {
    display: none;
  }

  .value {
    padding-right: var(--sp-2);
    text-align: right;
    white-space: nowrap;
    color: var(--text);
  }

  .hit {
    position: absolute;
    inset: 0;
    padding: 0;
    border: 0;
    border-radius: var(--r-chip);
    background: none;
    cursor: pointer;
  }
  .hit:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }

  .tip-value {
    margin-left: 0.6em;
  }
  .tip-note {
    display: block;
    max-width: 16rem;
    white-space: normal;
    color: var(--text-2);
  }

  :global(html.is-capture) .bar,
  :global(html.is-capture) .ghost {
    transition: none;
  }
  @media (prefers-reduced-motion: reduce) {
    .bar,
    .ghost {
      transition: none;
    }
  }
</style>
