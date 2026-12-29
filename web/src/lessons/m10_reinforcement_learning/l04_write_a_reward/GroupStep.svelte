<!-- One GRPO group, worked by hand: eight replies to one customer (group.json, from export.py). -->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { groupAdvantages } from './blacksmith';

  const LESSON = 'm10_reinforcement_learning/l04_write_a_reward';
  interface Group {
    customer: string;
    replies: string[];
    rewards: number[];
    good: boolean[];
  }
  let group = $state.raw<Group | null>(null);
  let pay = $state<'offer' | 'goal' | 'same'>('offer');
  const PAYS = [
    { value: 'offer', label: 'right offer' },
    { value: 'goal', label: 'only good replies' },
    { value: 'same', label: '2 for everyone' },
  ] as const;
  onMount(async () => {
    group = await loadData<Group>(LESSON, 'group');
  });
  const rewards = $derived(
    !group
      ? []
      : pay === 'offer'
        ? group.rewards
        : pay === 'goal'
          ? group.good.map(Number)
          : group.good.map(() => 2),
  );
  const mean = $derived(rewards.reduce((a, r) => a + r, 0) / (rewards.length || 1));
  const spread = $derived(
    Math.sqrt(rewards.reduce((a, r) => a + (r - mean) ** 2, 0) / (rewards.length || 1)),
  );
  const pushes = $derived(rewards.length ? groupAdvantages(rewards, rewards.length) : []);
  const signed = (v: number) => (v > 0 ? `+${fmt(v, 2)}` : fmt(v, 2));
  const MAX = 1.5;
</script>

<Piece
  id="group-step"
  title="Eight replies, one group"
  data="real"
  prompt="All eight answer a customer who wants a shield. Change the reward and see who gets pushed up and who down."
  source="lessons/m10_reinforcement_learning/l04_write_a_reward/export.py"
  grid={false}
  onreset={() => (pay = 'offer')}
>
  <p class="head" aria-hidden="true">
    <span class="reply">reply</span>
    <span class="points">pay</span>
    <span class="sides"><span>less</span><span>more likely</span></span>
    <b>push</b>
  </p>
  <ol>
    {#each group?.replies ?? [] as reply, i (i)}
      <li>
        <span class="reply">{reply}</span>
        <span class="points">{fmt(rewards[i], 0)} {rewards[i] === 1 ? 'point' : 'points'}</span>
        <span class="track" aria-hidden="true">
          <span
            class:up={pushes[i] > 0}
            style:left={`${50 + Math.min(0, pushes[i] / MAX) * 50}%`}
            style:width={`${(Math.abs(pushes[i]) / MAX) * 50}%`}
          ></span>
        </span>
        <b><span class="visually-hidden">push </span>{signed(pushes[i])}</b>
      </li>
    {/each}
  </ol>
  {#snippet readout()}
    <Readout label="group average" value={fmt(mean, 3)} />
    <Readout label="spread (std)" value={fmt(spread, 3)} />
  {/snippet}
  {#snippet controls()}
    <Segmented label="Reward" options={PAYS} bind:value={pay} />
  {/snippet}
</Piece>

<style>
  ol {
    min-height: 18.5rem;
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .head,
  li {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 5.5rem 14rem 3.5rem;
    align-items: center;
    gap: var(--sp-3);
    padding: var(--sp-2) 0;
    border-bottom: 1px solid var(--line);
  }
  .head {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .sides {
    display: flex;
    justify-content: space-between;
  }
  .points,
  b {
    text-align: right;
    font-weight: 400;
    font-variant-numeric: tabular-nums;
  }
  b {
    font-weight: 600;
  }
  .points {
    color: var(--text-2);
  }
  .track {
    position: relative;
    height: 1.15rem;
    background: linear-gradient(var(--line-strong) 0 0) center / 1px 100% no-repeat;
  }
  .track span {
    position: absolute;
    inset-block: 0.2rem;
    border-radius: 3px 0 0 3px;
    background: var(--c-neg);
  }
  .track .up {
    border-radius: 0 3px 3px 0;
    background: var(--c-pos);
  }
  @media (max-width: 45rem) {
    .head,
    li {
      grid-template-columns: 5rem minmax(0, 1fr) 3.5rem;
      row-gap: var(--sp-1);
    }
    .reply {
      grid-column: 1 / -1;
    }
    .points {
      text-align: left;
    }
  }
</style>
