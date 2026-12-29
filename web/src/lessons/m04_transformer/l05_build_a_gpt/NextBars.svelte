<!-- The model's prediction for the next character: one bar per candidate. -->
<script lang="ts">
  import { showChar } from '@lessons/m04_transformer/_shared/gpt';
  import { fmtPct } from '@core/format';
  import type { Candidate } from './lab';

  interface Props {
    items: Candidate[];
    /** The character that actually came next, if any. */
    actual: Candidate | null;
  }

  let { items, actual }: Props = $props();

  const rows = $derived(
    actual && !items.some((item) => item.id === actual.id)
      ? [...items.slice(0, -1), actual]
      : items,
  );
</script>

<ol class="bars" aria-label="Most likely next characters">
  {#each rows as item (item.id)}
    <li class={['row', { 'is-actual': actual?.id === item.id }]}>
      <span class="ch">{showChar(item.ch)}</span>
      <span class="track"><span class="fill" style:width={`${item.p * 100}%`}></span></span>
      <span class="pct">{item.p > 0 && item.p < 0.0005 ? '<0.1%' : fmtPct(item.p, 1)}</span>
    </li>
  {/each}
</ol>

<style>
  .bars {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: 3px;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .row {
    display: grid;
    grid-template-columns: 1.6rem 1fr 3.2rem;
    align-items: center;
    gap: var(--sp-2);
  }
  .ch {
    text-align: center;
    color: var(--text);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    line-height: 1.35;
  }
  .is-actual .ch {
    border-color: var(--c-token);
    color: var(--c-token);
  }
  .track {
    height: 0.75rem;
    background: var(--surface-raised);
    border-radius: 2px;
    overflow: hidden;
  }
  .fill {
    display: block;
    height: 100%;
    background: var(--c-prob);
    border-radius: 2px;
  }
  .pct {
    text-align: right;
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
  }
</style>
