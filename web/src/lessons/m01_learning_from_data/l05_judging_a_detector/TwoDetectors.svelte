<!--
  Two detectors at every threshold at once. The same two curves, drawn against two different
  questions, while spam gets rarer.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, sweep, type ScoreData } from './judge';

  const SHARES = { common: 0.12, rare: 0.01, rarer: 0.001 };
  let data = $state.raw<ScoreData | null>(null);
  let rarity = $state<keyof typeof SHARES>('common');
  let view = $state<'alarms' | 'real'>('real');
  onMount(async () => {
    data = await loadData<ScoreData>(LESSON, 'scores');
  });

  const curves = $derived(
    data
      ? [
          { name: 'reads words', dashed: false, points: sweep(data.words.test, SHARES[rarity]) },
          { name: 'counts digits', dashed: true, points: sweep(data.digits.test, SHARES[rarity]) },
        ]
      : [],
  );
  /** Few real messages are ever lost, so that view looks at the first 10% only. */
  const top = $derived(view === 'real' ? 0.1 : 1);
  const series = $derived(
    curves.map((c) => ({
      name: c.name,
      kind: c.dashed ? ('neutral' as const) : ('prob' as const),
      dashed: c.dashed,
      points: cut(
        c.points.map((p) => [p.recall, view === 'real' ? p.disturbed : p.precision]),
        top,
      ),
    })),
  );
  /** The curve up to where it leaves the chart, so that it ends at the top edge. */
  function cut(points: [number, number][], limit: number): [number, number][] {
    const out = points.findIndex(([, y]) => y > limit);
    if (out < 1) return points;
    const [[x0, y0], [x1, y1]] = [points[out - 1], points[out]];
    return [...points.slice(0, out), [x0 + ((limit - y0) / (y1 - y0)) * (x1 - x0), limit]];
  }
  /** Value on the curve at the first threshold that catches 80% of the spam. */
  const at80 = $derived(
    curves.map((c) => {
      const p = c.points.find((point) => point.recall >= 0.8);
      return p ? (view === 'real' ? p.disturbed : p.precision) : NaN;
    }),
  );
  const what = $derived(view === 'real' ? 'real messages lost' : 'alarms that are right');
</script>

<Piece
  id="two-detectors"
  title="Two detectors, every threshold"
  data="real"
  prompt="Make spam rarer and watch: nothing moves. Now show the alarms that are right, and do it again."
  source="lessons/m01_learning_from_data/l05_judging_a_detector/judge.py"
  width="text"
  grid={false}
  onreset={() => {
    rarity = 'common';
    view = 'real';
  }}
>
  <LineChart
    label={`Share of ${what} against the share of spam caught, for two detectors`}
    {series}
    xLabel="spam caught (recall)"
    yLabel={view === 'real' ? `${what}, the first 10%` : what}
    xDomain={[0, 1]}
    yDomain={[0, top]}
    height={280}
    xFormat={(v) => fmtPct(v, 0)}
    yFormat={(v) => fmtPct(v, 0)}
    legend="legend"
  />

  {#snippet readout()}
    <Readout
      label="reads words"
      value={data ? fmtPct(at80[0]) : '–'}
      hint="at 80% of the spam caught"
      kind="prob"
    />
    <Readout label="counts digits" value={data ? fmtPct(at80[1]) : '–'} hint="at 80%" />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Show"
      bind:value={view}
      options={[
        { value: 'real', label: 'Real messages lost' },
        { value: 'alarms', label: 'Alarms that are right' },
      ]}
    />
    <Segmented
      label="Spam is"
      bind:value={rarity}
      options={[
        { value: 'common', label: '12 in 100' },
        { value: 'rare', label: '1 in 100' },
        { value: 'rarer', label: '1 in 1,000' },
      ]}
    />
  {/snippet}
</Piece>
