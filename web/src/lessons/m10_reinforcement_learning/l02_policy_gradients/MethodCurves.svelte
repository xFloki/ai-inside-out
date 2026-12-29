<!-- Twenty agents per method, straight from the Python export (curves.json). -->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Segmented, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';

  const LESSON = 'm10_reinforcement_learning/l02_policy_gradients';
  const NAMES = ['REINFORCE', '+ baseline', 'actor-critic'];
  interface Curve {
    agents: number;
    games: number[];
    moves: number[];
    solved: number;
  }
  let curves = $state.raw<Curve[]>([]);
  let chosen = $state(0);
  onMount(async () => {
    curves = await loadData<Curve[]>(LESSON, 'curves');
  });
  const series = $derived<LineSeries[]>(
    curves
      .map((c, i) => ({
        name: NAMES[i],
        kind: i === chosen ? ('prob' as const) : ('neutral' as const),
        dashed: i !== chosen,
        points: c.games.map((g, k) => [g, c.moves[k]] as [number, number]),
      }))
      .sort((a, b) => Number(a.kind === 'prob') - Number(b.kind === 'prob')),
  );
  const now = $derived(curves[chosen]);
</script>

<Piece
  id="method-curves"
  title="Three ways to give credit"
  data="real"
  prompt="Step through the three methods. Each one removes a source of noise from the one before."
  source="lessons/m10_reinforcement_learning/l02_policy_gradients/export.py"
  grid={false}
  onreset={() => (chosen = 0)}
>
  <LineChart
    label="Average moves survived over 400 games, for three training methods"
    {series}
    xLabel="game"
    yLabel="moves survived"
    yDomain={[0, 500]}
    height={280}
    yFormat={(v) => fmt(v, 0)}
  />
  {#snippet readout()}
    <Readout
      label="last 10 games"
      hint="of 500 moves"
      value={now ? fmt(now.moves.at(-1)!, 0) : '…'}
      kind="prob"
    />
    <Readout label="agents that mastered it" value={now ? `${now.solved} of ${now.agents}` : '…'} />
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="Method"
      options={NAMES.map((label, value) => ({ value, label }))}
      bind:value={chosen}
    />
  {/snippet}
</Piece>
