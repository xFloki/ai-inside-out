<!--
  Matrix: a small grid of numbers with a name, optional token labels, and cells that can be
  highlighted, filled in one by one, and hovered.
-->
<script lang="ts">
  import { kindMix, signMix } from '@kit';
  import { short, type MatrixSpec } from './walkthrough';

  interface Props {
    spec: MatrixSpec;
    /** How many cells are computed so far, counted row by row. */
    filled?: number;
    /** The cell being explained. */
    active?: { i: number; j: number } | null;
    /** Rows and columns to light up (operands of the cell being explained). */
    rows?: number[];
    cols?: number[];
    onpick?: (cell: { i: number; j: number } | null) => void;
  }

  let { spec, filled = Infinity, active = null, rows = [], cols = [], onpick }: Props = $props();

  const nCols = $derived(spec.values[0].length);
  // "W_Q" is drawn as W with a subscript Q, as in the formulas of the page.
  const subscript = $derived(/^(\w)_(\w)$/.exec(spec.name));
  const interactive = $derived(Boolean(spec.result && onpick));

  function shown(i: number, j: number): { value: number | null; blank: boolean } {
    if (i * nCols + j < filled) return { value: spec.values[i][j], blank: false };
    if (spec.before) return { value: spec.before[i][j], blank: false };
    return { value: null, blank: true };
  }

  function fill(value: number | null): string {
    if (value === null) return 'transparent';
    if (spec.coloring === 'attention') return kindMix('attention', value * 0.8);
    return signMix(Math.max(-1, Math.min(1, value / 3)) * 0.62);
  }
</script>

<div class="matrix" class:is-result={spec.result}>
  <p class="name">
    {#if subscript}{subscript[1]}<sub>{subscript[2]}</sub>{:else}{spec.name}{/if}
    <span class="shape">{spec.values.length}×{nCols}</span>
  </p>
  <div
    class="grid"
    style:--cols={nCols}
    class:has-rows={spec.rowLabels}
    onpointerleave={() => onpick?.(null)}
    role="presentation"
  >
    {#if spec.colLabels}
      {#if spec.rowLabels}<span class="corner"></span>{/if}
      {#each spec.colLabels as text, j (j)}
        <span class="col-label" class:is-lit={cols.includes(j) || active?.j === j}>{text}</span>
      {/each}
    {/if}
    {#each spec.values as row, i (i)}
      {#if spec.rowLabels}
        <span class="row-label" class:is-lit={rows.includes(i) || active?.i === i}>
          {spec.rowLabels[i]}
        </span>
      {/if}
      {#each row as _, j (j)}
        {@const cell = shown(i, j)}
        {@const lit = rows.includes(i) || cols.includes(j)}
        {@const on = active?.i === i && active?.j === j}
        {#if interactive}
          <button
            type="button"
            class="cell"
            class:is-blank={cell.blank}
            class:is-lit={lit}
            class:is-active={on}
            class:is-masked={!cell.blank && cell.value === null}
            style:background-color={cell.blank ? undefined : fill(cell.value)}
            aria-label={`${spec.name}, row ${spec.rowLabels?.[i] ?? i + 1}, column ${spec.colLabels?.[j] ?? j + 1}: ${cell.blank ? 'not computed yet' : short(cell.value)}`}
            onpointerenter={() => onpick?.({ i, j })}
            onfocus={() => onpick?.({ i, j })}
            onblur={() => onpick?.(null)}
          >
            {cell.blank ? '' : short(cell.value)}
          </button>
        {:else}
          <span
            class="cell"
            class:is-lit={lit}
            class:is-masked={cell.value === null}
            style:background-color={fill(cell.value)}
          >
            {short(cell.value)}
          </span>
        {/if}
      {/each}
    {/each}
  </div>
</div>

<style>
  .matrix {
    --cell-w: 2.9rem;
    --cell-h: 1.75rem;
    min-width: 0;
  }
  .name {
    margin: 0 0 var(--sp-1);
    color: var(--text-2);
    white-space: nowrap;
  }
  .is-result .name {
    color: var(--text);
    font-weight: 600;
  }
  .shape {
    margin-left: 0.4em;
    font-size: var(--fs-00);
    font-weight: 400;
    color: var(--text-3);
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(var(--cols), var(--cell-w));
    gap: 2px;
    align-items: center;
  }
  .grid.has-rows {
    grid-template-columns: max-content repeat(var(--cols), var(--cell-w));
  }
  .row-label,
  .col-label {
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .row-label {
    padding-right: var(--sp-1);
    text-align: right;
  }
  .col-label {
    text-align: center;
  }
  .row-label.is-lit,
  .col-label.is-lit {
    color: var(--c-token);
  }
  .cell {
    box-sizing: border-box;
    width: var(--cell-w);
    height: var(--cell-h);
    display: grid;
    place-items: center;
    padding: 0;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    color: var(--text);
    font: inherit;
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    opacity: 0.78;
  }
  .is-result .cell,
  .cell.is-lit {
    opacity: 1;
  }
  .cell.is-lit {
    border-color: var(--text-2);
  }
  .cell.is-blank {
    border-style: dashed;
    background: transparent;
  }
  .cell.is-masked {
    color: var(--text-2);
    background-image: repeating-linear-gradient(
      135deg,
      transparent 0 4px,
      var(--grid-strong) 4px 5px
    );
  }
  button.cell {
    cursor: pointer;
  }
  .cell.is-active {
    border-color: var(--text);
    box-shadow: 0 0 0 1px var(--text);
  }
  button.cell:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  @media (max-width: 30rem) {
    .matrix {
      --cell-w: 2.7rem;
      --cell-h: 1.7rem;
    }
    /* Side-by-side matrices share the token labels of the first one. */
    .matrix:not(:first-child) :is(.row-label, .corner) {
      display: none;
    }
    .matrix:not(:first-child) .grid.has-rows {
      grid-template-columns: repeat(var(--cols), var(--cell-w));
    }
  }
</style>
