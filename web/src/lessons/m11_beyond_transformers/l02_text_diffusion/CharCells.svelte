<!--
  CharCells: one line of text as a row of character cells that wraps between cells. Hidden
  characters ('#') are hatched, and the ones written in the latest round are ringed.
-->
<script lang="ts">
  interface Props {
    /** The line. '#' is a hidden character. */
    text: string;
    /** The line one round earlier: what differs was written just now. */
    before?: string;
    /** What the row shows, for screen readers. */
    label: string;
    /** Cells the learner fixed: drawn plain, as given text. */
    given?: readonly boolean[];
  }
  let { text, before, label, given }: Props = $props();
  const spoken = $derived(text.replaceAll('#', '_').trimEnd());
</script>

<div class="box">
  <div class="cells" role="img" aria-label={`${label}: ${spoken || 'empty'}`}>
    {#each text as ch, i (i)}
      <span
        class="cell"
        class:is-hidden={ch === '#'}
        class:is-new={before !== undefined && before[i] !== ch}
        class:is-given={given?.[i]}
        aria-hidden="true"
      >
        {ch === '#' ? '' : ch}
      </span>
    {/each}
  </div>
</div>

<style>
  .box {
    container-type: inline-size;
  }
  .cells {
    display: grid;
    grid-template-columns: repeat(22, minmax(0, 1fr));
    gap: 3px 2px;
    max-width: 46rem;
  }
  /* With room for it, the whole line fits in one row. */
  @container (min-width: 56rem) {
    .cells {
      grid-template-columns: repeat(44, minmax(0, 1fr));
      max-width: none;
    }
  }
  .cell {
    display: grid;
    place-items: center;
    aspect-ratio: 3 / 4;
    max-height: 2.6rem;
    width: 100%;
    border-radius: 3px;
    background: color-mix(in oklab, var(--c-token) 36%, var(--surface));
    color: var(--text);
    font-family: var(--font-mono);
    font-size: clamp(0.8125rem, 3.4vw, 1.25rem);
    line-height: 1;
  }
  .cell.is-hidden {
    background: repeating-linear-gradient(
      135deg,
      var(--surface-raised) 0 3px,
      color-mix(in oklab, var(--text) 24%, var(--surface-raised)) 3px 5px
    );
  }
  .cell.is-given {
    background: transparent;
    box-shadow: inset 0 0 0 1px var(--line-strong);
  }
  .cell.is-new {
    background: color-mix(in oklab, var(--c-prob) 30%, var(--surface));
    box-shadow: inset 0 0 0 2px var(--c-prob);
  }
</style>
