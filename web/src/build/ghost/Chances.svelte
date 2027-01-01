<!--
  Chances: how sure the learner's code is of each key at a moment of step 2, and the button that
  lets it learn from that moment once more.

    <Chances {practice} canLearn onagain={…} />
-->
<script lang="ts">
  import { Button } from '@kit';
  import { fmtPct } from '@core/format';
  import { KEY_NAMES } from './ghost';
  import type { Practice } from './practice.svelte';

  interface Props {
    practice: Practice;
    /** Python holds the learner's functions. */
    canLearn: boolean;
    /** Forget what it learned here. */
    onagain: () => void;
  }
  let { practice, canLearn, onagain }: Props = $props();
  const { sure, lessons } = $derived(practice);
</script>

<div class="chances">
  {#each KEY_NAMES as name, k (k)}
    <div class="row" class:is-key={k === practice.moment.key}>
      <span>{name}{k === practice.moment.key ? ', pressed' : ''}</span>
      <span class="bar"><i style:width="{100 * (sure?.[k] ?? 0)}%"></i></span>
      <span class="value">{sure ? fmtPct(sure[k]) : ''}</span>
    </div>
  {/each}
  <div class="actions">
    <Button onclick={() => practice.learn()} disabled={!sure || !canLearn}>
      Learn it once more
    </Button>
    <Button variant="quiet" onclick={() => onagain()} disabled={!lessons}>Forget it</Button>
    <span class="note">{lessons} {lessons === 1 ? 'time' : 'times'}</span>
  </div>
</div>

<style>
  .chances {
    display: grid;
    gap: var(--sp-2);
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
    font-size: var(--fs-1);
  }
  .row {
    display: grid;
    grid-template-columns: 9.5rem minmax(0, 1fr) 3.6rem;
    align-items: center;
    gap: var(--sp-3);
    color: var(--text-2);
  }
  .is-key {
    color: var(--text);
    font-weight: 600;
  }
  .bar {
    height: 0.75rem;
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    overflow: hidden;
  }
  .bar i {
    display: block;
    height: 100%;
    background: var(--c-prob);
    transition: width var(--t-med) var(--ease);
  }
  .actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-3);
    margin-top: var(--sp-2);
  }
  .note,
  .value {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  .value {
    text-align: right;
  }
</style>
