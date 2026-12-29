<!--
  Board: a tic-tac-toe board, optionally with a share per free cell (how much attention the
  search gives it).
    <Board board="X...O...X" size={180} shares={{ 1: 0.2 }} onpick={(cell) => …} />
-->
<script lang="ts">
  import { kindMix } from '@kit';
  import { fmtPct } from '@core/format';
  import { winningLine } from './mcts';

  interface Props {
    board: string;
    size: number;
    /** Share of the simulations per free cell, 0 to 1. */
    shares?: Record<number, number>;
    /** The cell to outline. */
    marked?: number | null;
    /** Cells that lose against perfect play. */
    losing?: readonly number[];
    /** A small board without texts. */
    mini?: boolean;
    /** Makes the cells buttons. A taken cell stays a button, so the keyboard keeps its place. */
    onpick?: (cell: number) => void;
    /** The game has ended: no cell can be picked. */
    over?: boolean;
    label: string;
  }
  let {
    board,
    size,
    shares = {},
    marked = null,
    losing = [],
    mini = false,
    onpick,
    over = false,
    label,
  }: Props = $props();
  const line = $derived(winningLine(board) ?? []);
  const top = $derived(Math.max(0.0001, ...Object.values(shares)));
  const free = (mark: string) => mark === '.' && !over;
  const NAMES = [
    'top left',
    'top',
    'top right',
    'left',
    'center',
    'right',
    'bottom left',
    'bottom',
    'bottom right',
  ];
</script>

{#snippet inside(mark: string, i: number)}
  {#if mark === 'X'}
    <svg viewBox="0 0 40 40" aria-hidden="true"><path d="M10 10 30 30M30 10 10 30" /></svg>
  {:else if mark === 'O'}
    <svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="11" /></svg>
  {:else if !mini && shares[i] !== undefined}
    <span>{fmtPct(shares[i], 0)}</span>
    {#if losing.includes(i)}<em>loses</em>{/if}
  {/if}
{/snippet}

<div
  class="board"
  class:is-mini={mini}
  role="group"
  aria-label={label}
  style:width={`${size}px`}
  style:height={`${size}px`}
>
  {#each board as mark, i (i)}
    {#if onpick}
      <button
        type="button"
        class="cell"
        class:is-line={line.includes(i as never)}
        aria-disabled={!free(mark)}
        aria-label={free(mark)
          ? `Play ${NAMES[i]}`
          : `${NAMES[i]}: ${mark === '.' ? 'empty' : mark}`}
        onclick={() => free(mark) && onpick(i)}
      >
        {@render inside(mark, i)}
      </button>
    {:else}
      <div
        class="cell"
        class:is-losing={losing.includes(i)}
        class:is-line={line.includes(i as never)}
        class:is-marked={marked === i}
        style:background={mark === '.' && shares[i]
          ? kindMix('tool', (shares[i] / top) * 0.4)
          : undefined}
        role="img"
        aria-label={`${NAMES[i]}: ${mark === '.' ? 'empty' : mark}${shares[i] !== undefined ? `, ${fmtPct(shares[i], 0)}` : ''}`}
      >
        {@render inside(mark, i)}
      </div>
    {/if}
  {/each}
</div>

<style>
  .board {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    grid-template-rows: repeat(3, minmax(0, 1fr));
    gap: 3px;
    max-width: 100%;
  }
  .board.is-mini {
    gap: 2px;
  }
  .cell {
    position: relative;
    display: grid;
    place-content: center;
    justify-items: center;
    min-width: 0;
    padding: 0;
    border: 0;
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
  }
  button.cell[aria-disabled='false'] {
    border: 1.5px solid var(--line-strong);
    cursor: pointer;
  }
  button.cell[aria-disabled='false']:hover {
    outline: 1.5px solid var(--line-strong);
  }
  button.cell:focus-visible {
    outline: var(--focus);
  }
  .is-marked {
    box-shadow: inset 0 0 0 2px var(--text);
  }
  .is-line {
    background: color-mix(in oklab, var(--text-3) 50%, var(--surface));
  }
  svg {
    width: 100%;
    max-width: 4.5rem;
    fill: none;
    stroke: var(--text);
    stroke-width: 4;
    stroke-linecap: round;
  }
  .is-losing {
    outline: 1.5px dashed var(--text);
    outline-offset: -5px;
  }
  em {
    font-style: normal;
    font-weight: 700;
    font-size: var(--fs-00);
    color: var(--text);
  }
</style>
