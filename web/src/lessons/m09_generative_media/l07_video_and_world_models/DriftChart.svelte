<!-- How long a dream stays right: the share of 1,000 unseen games whose dreamed frame still
     matches the real one in every pixel. From drift.json, written by the export. -->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, type ModelName } from './world';

  type Line = ModelName | 'long_rounded';
  interface Drift {
    one_step: Record<ModelName, number>;
    still_correct: Record<Line, number[]>;
  }
  const NAMES: Record<Line, string> = {
    one_frame: '1 frame, 4,000 steps',
    short: '2 frames, 2,000 steps',
    long: '2 frames, 8,000 steps',
    long_rounded: '8,000 steps, rounded',
  };
  let drift = $state.raw<Drift | null>(null);
  let chosen = $state<Line>('long');
  onMount(async () => {
    drift = await loadData(LESSON, 'drift');
  });
  const right = $derived(drift?.still_correct[chosen]);
  // The chosen network comes last, so that its line lies on top.
  const series = $derived(
    (Object.keys(NAMES) as Line[])
      .filter((name) =>
        chosen === 'long_rounded' ? name.startsWith('long') : name !== 'long_rounded',
      )
      .sort((a, b) => Number(a === chosen) - Number(b === chosen))
      .map((name) => ({
        name: NAMES[name],
        kind: name === chosen ? ('prob' as const) : ('neutral' as const),
        dashed:
          name !== chosen && (name === 'one_frame' || (chosen === 'one_frame' && name === 'long')),
        points: drift?.still_correct[name].map((y, i) => ({ x: i + 1, y })) ?? [],
      })),
  );
</script>

<Piece
  id="drift-chart"
  title="How long a dream stays right"
  data="real"
  prompt="Choose each network and compare its single steps with its dreams. Then round every dreamed pixel to on or off."
  source="lessons/m09_generative_media/l07_video_and_world_models/export.py"
  width="text"
  grid={false}
  onreset={() => (chosen = 'long')}
>
  <LineChart
    label="Share of 1,000 games whose dreamed frame is still exactly right, by steps dreamed"
    {series}
    xLabel="steps into the dream"
    yLabel="games still exactly right"
    yDomain={[0, 1]}
    yFormat={(v) => fmtPct(v, 0)}
    height={260}
    legend="legend"
  />

  {#snippet readout()}
    <Readout
      label="single steps right"
      value={fmtPct(drift?.one_step[chosen === 'long_rounded' ? 'long' : chosen] ?? 0, 1)}
    />
    <Readout label="dreams right after 10 steps" value={fmtPct(right?.[9] ?? 0, 0)} kind="prob" />
    <Readout label="after 150" value={fmtPct(right?.[149] ?? 0, 0)} kind="prob" />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="The network: memory and training"
      bind:value={chosen}
      options={(Object.keys(NAMES) as Line[]).map((value) => ({ value, label: NAMES[value] }))}
    />
  {/snippet}
</Piece>
