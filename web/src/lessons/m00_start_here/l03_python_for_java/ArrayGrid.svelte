<!--
  ArrayGrid: one array as a table of cells, with its name and its shape.

    <ArrayGrid label="b" shape={[4]} values={[10, 20, 30, 40]} lit={[1]} stretchTo={[3, 4]} entry={5} />

  `lit` marks the cells a result entry came from. `stretchTo` adds pale copies of a small array up to
  that shape, which is what broadcasting does, and `entry` marks the copy that was used. With `onpick`
  the cells are buttons.
-->
<script lang="ts">
  import { gridOf, indexText, shapeText } from './idioms';

  interface Props {
    label: string;
    shape: number[];
    values: number[];
    /** Positions to highlight. */
    lit?: number[];
    /** Draw copies up to this shape. */
    stretchTo?: number[];
    /** The result entry being explained, used to mark the matching copy. */
    entry?: number;
    onpick?: (position: number) => void;
  }

  let { label, shape, values, lit = [], stretchTo, entry = -1, onpick }: Props = $props();

  const own = $derived(gridOf(shape));
  const drawn = $derived(stretchTo ? gridOf(stretchTo) : own);
  const cells = $derived(
    Array.from({ length: drawn[0] * drawn[1] }, (_, i) => {
      const row = Math.floor(i / drawn[1]);
      const column = i % drawn[1];
      const position = (row % own[0]) * own[1] + (column % own[1]);
      const copy = row >= own[0] || column >= own[1];
      const isLit = copy ? i === entry : lit.includes(position);
      return { position, value: values[position], copy, isLit };
    }),
  );
</script>

<figure class="array">
  <figcaption>{label} <span class="shape">{shapeText(shape)}</span></figcaption>
  <div class="cells" style:--array-columns={drawn[1]}>
    {#each cells as cell, i (i)}
      {#if onpick}
        <button
          type="button"
          class="cell"
          class:is-lit={cell.isLit}
          aria-pressed={cell.isLit}
          aria-label={`${label}${indexText(shape, i)}, value ${cell.value}`}
          onclick={() => onpick(i)}
        >
          {cell.value}
        </button>
      {:else}
        <span class="cell" class:is-lit={cell.isLit} class:is-copy={cell.copy}>{cell.value}</span>
      {/if}
    {/each}
  </div>
</figure>

<style>
  .array {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
  }
  figcaption {
    margin-bottom: var(--sp-2);
    color: var(--text);
    white-space: nowrap;
  }
  .shape {
    color: var(--text-2);
  }
  .cells {
    display: grid;
    grid-template-columns: repeat(var(--array-columns), 2.6rem);
    gap: 3px;
  }
  .cell {
    display: grid;
    place-items: center;
    height: 2rem;
    padding: 0;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    color: var(--text-2);
    font: inherit;
  }
  button.cell {
    cursor: pointer;
  }
  button.cell:hover {
    border-color: var(--text);
  }
  button.cell:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .cell.is-copy {
    border-style: dashed;
    background: transparent;
    color: var(--text-2);
  }
  .cell.is-lit {
    border-color: var(--c-vector);
    background: color-mix(in oklab, var(--c-vector) 30%, var(--surface));
    color: var(--text);
    font-weight: 600;
  }
</style>
