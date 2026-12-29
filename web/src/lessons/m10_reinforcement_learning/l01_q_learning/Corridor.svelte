<!--
  Three cells and a chest. A slider plays more games, and the learner sees the value move back
  from the chest one cell per game. The numbers are computed by the same update as the lesson's.
-->
<script lang="ts">
  import { Button, Piece, Slider, kindMix } from '@kit';
  import { fmt } from '@core/format';
  import { corridor } from './qlearning';

  let games = $state(1);
  const values = $derived(corridor(games));
  const limits = corridor(200); // where the values end up
</script>

<Piece
  id="corridor"
  title="Three cells and a chest"
  data="real"
  prompt="Play one more game at a time. Which cell learns next?"
  source="lessons/m10_reinforcement_learning/l01_q_learning/q_learning.py"
  width="text"
  onreset={() => (games = 1)}
>
  <ol class="cells">
    {#each values as value, i (i)}
      <li style:background={kindMix('prob', Math.sqrt(value / 10) * 0.45)}>
        <span class="name">{'ABC'[i]}</span>
        <span class="value">{fmt(value)}</span>
        <span class="limit">heading for {fmt(limits[i], 1)}</span>
      </li>
    {/each}
    <li class="chest">
      <svg viewBox="-18 -16 36 32" width="40" aria-hidden="true">
        <path d="M-16,-2V-6a8 8 0 0 1 8-8H8a8 8 0 0 1 8 8V-2Z" />
        <rect x="-16" y="0" width="32" height="14" rx="2" />
      </svg>
      <span class="value">+10</span>
    </li>
  </ol>
  {#snippet controls()}
    <Slider label="Games played" bind:value={games} min={0} max={20} step={1} format={String} />
    <Button variant="quiet" disabled={games >= 20} onclick={() => (games += 1)}>
      One more game
    </Button>
  {/snippet}
</Piece>

<style>
  .cells {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 2px;
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
  }
  li {
    display: grid;
    align-content: space-between;
    justify-items: center;
    min-height: 7rem;
    padding: var(--sp-2) var(--sp-1);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    text-align: center;
  }
  .name,
  .limit {
    font-size: var(--fs-00);
    color: var(--text);
  }
  .value {
    font-size: var(--fs-1);
    color: var(--text);
  }
  .chest {
    align-content: center;
    gap: var(--sp-2);
  }
  svg {
    fill: var(--c-token);
  }
</style>
