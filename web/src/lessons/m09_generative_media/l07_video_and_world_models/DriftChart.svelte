<!-- How long a dream stays right: the share of 1,000 unseen games whose dreamed frame still
     matches the real one in every pixel. From drift.json, written by the export. -->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, type ModelName } from './world';

  let drift = $state.raw<{ still_correct: Record<ModelName, number[]> } | null>(null);
  onMount(async () => {
    drift = await loadData(LESSON, 'drift');
  });
  const line = (name: ModelName) =>
    drift?.still_correct[name].map((y, i) => ({ x: i + 1, y })) ?? [];
</script>

<Piece
  id="drift-chart"
  title="How long a dream stays right"
  data="real"
  prompt="Compare the first step with the hundredth."
  source="lessons/m09_generative_media/l07_video_and_world_models/export.py"
  width="text"
  grid={false}
>
  <LineChart
    label="Share of 1,000 games whose dreamed frame is still exactly right, by steps dreamed"
    series={[
      { name: '2 frames, 8,000 training steps', kind: 'prob', points: line('long') },
      { name: '2 frames, 2,000 training steps', kind: 'param', points: line('short') },
      { name: '1 frame, 4,000 training steps', kind: 'grad', points: line('one_frame') },
    ]}
    xLabel="steps into the dream"
    yLabel="games still exactly right"
    yDomain={[0, 1]}
    yFormat={(v) => fmtPct(v, 0)}
    height={260}
    legend="legend"
  />
</Piece>
