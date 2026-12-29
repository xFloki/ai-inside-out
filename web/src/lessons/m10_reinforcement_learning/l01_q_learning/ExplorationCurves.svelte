<!--
  60 agents per setting, straight from the Python export: what they earn while they learn, and how
  many of them end up knowing the way to the big chest.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Segmented, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';

  const LESSON = 'm10_reinforcement_learning/l01_q_learning';
  const SHORT = ['0%', '10%', '40%', '100%', '100% → 0%'];

  interface Setting {
    name: string;
    agents: number;
    games: number[];
    curve: number[];
    found_big_chest: number;
  }

  let settings = $state.raw<Setting[]>([]);
  let chosen = $state(4);
  onMount(async () => {
    settings = await loadData<Setting[]>(LESSON, 'exploration');
  });

  const series = $derived<LineSeries[]>(
    settings
      .map((s, i) => ({
        name: SHORT[i],
        kind: i === chosen ? ('prob' as const) : ('neutral' as const),
        dashed: i !== chosen,
        points: s.games.map((g, k) => [g, s.curve[k]] as [number, number]),
      }))
      .sort((a, b) => Number(a.kind === 'prob') - Number(b.kind === 'prob')),
  );
  const now = $derived(settings[chosen]);
</script>

<Piece
  id="exploration"
  title="How much should it explore?"
  data="real"
  prompt="Compare 100% with 100% → 0%. Both find the big chest every time. Which one gets paid for it?"
  source="lessons/m10_reinforcement_learning/l01_q_learning/export.py"
  grid={false}
  onreset={() => (chosen = 4)}
>
  <LineChart
    label="Average reward per game over 400 games, for five amounts of random moves"
    {series}
    xLabel="game"
    yLabel="average reward per game"
    yDomain={[-1, 10]}
    height={280}
    legend="direct"
  />
  {#snippet readout()}
    <Readout
      label="ends up knowing the way to the big chest"
      value={now ? `${now.found_big_chest} of ${now.agents} agents` : '…'}
      kind="prob"
    />
    <Readout label="reward in the last 10 games" value={now ? fmt(now.curve.at(-1)!) : '…'} />
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="Random moves"
      options={SHORT.map((label, value) => ({ value, label }))}
      bind:value={chosen}
    />
  {/snippet}
</Piece>
