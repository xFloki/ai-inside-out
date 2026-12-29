<!--
  Two results from the Python export (self_play.json): a player that only met itself, and the same
  search with random games or with that player's judgment.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Segmented, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmtCount, fmtPct } from '@core/format';

  const LESSON = 'm10_reinforcement_learning/l03_search_and_self_play';
  interface SelfPlay {
    runs: number;
    test_games: number;
    games: number[];
    lost_to_perfect: number[];
    lost_to_random: number[];
    budgets: number[];
    search_with_rollouts: number[];
    search_with_table: number[];
  }
  let data = $state.raw<SelfPlay | null>(null);
  let view = $state<'alone' | 'search'>('alone');
  onMount(async () => {
    data = await loadData<SelfPlay>(LESSON, 'self_play');
  });
  const zip = (xs: number[], ys: number[]) => xs.map((x, i) => [x, ys[i]] as [number, number]);
  const series = $derived.by((): LineSeries[] => {
    if (!data) return [];
    // A logarithmic axis has no zero: the untrained player is drawn at 10 games.
    const games = data.games.map((g) => Math.max(10, g));
    return view === 'alone'
      ? [
          {
            name: 'against a random player',
            kind: 'neutral',
            dashed: true,
            points: zip(games, data.lost_to_random),
          },
          {
            name: 'against a perfect player',
            kind: 'grad',
            points: zip(games, data.lost_to_perfect),
          },
        ]
      : [
          {
            name: 'random games',
            kind: 'neutral',
            dashed: true,
            points: zip(data.budgets, data.search_with_rollouts),
          },
          {
            name: 'learned values',
            kind: 'grad',
            points: zip(data.budgets, data.search_with_table),
          },
        ];
  });
</script>

<Piece
  id="self-play"
  title={view === 'alone'
    ? 'A player that only ever met itself'
    : 'Lending its judgment to the search'}
  data="real"
  prompt="Look at the first view, then switch to the second: what happens to a search that thinks 30 times per move?"
  source="lessons/m10_reinforcement_learning/l03_search_and_self_play/export.py"
  grid={false}
  onreset={() => (view = 'alone')}
>
  <LineChart
    label={view === 'alone'
      ? 'Share of games lost, by games of self-play'
      : 'Share of games lost to a perfect player, by simulations per move'}
    {series}
    logX
    yDomain={[0, 1]}
    xLabel={view === 'alone' ? 'games of self-play' : 'simulations per move'}
    yLabel="games lost"
    xFormat={(v) => (view === 'alone' && v === 10 ? 'none' : fmtCount(v))}
    yFormat={(v) => fmtPct(v, 0)}
    height={270}
    showPoints
    legend="legend"
  />
  {#snippet readout()}
    {#if data}
      {#if view === 'alone'}
        <Readout
          label="lost to a perfect player"
          value={`${fmtPct(data.lost_to_perfect[0], 0)} → ${fmtPct(data.lost_to_perfect.at(-1)!, 0)}`}
          kind="grad"
        />
      {:else}
        <Readout
          label="30 simulations, random games"
          value={fmtPct(data.search_with_rollouts[1], 0)}
        />
        <Readout
          label="30 simulations, learned values"
          value={fmtPct(data.search_with_table[1], 0)}
          kind="grad"
        />
      {/if}
    {/if}
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="View"
      options={[
        { value: 'alone', label: 'self-play alone' },
        { value: 'search', label: 'inside the search' },
      ]}
      bind:value={view}
    />
  {/snippet}
</Piece>
