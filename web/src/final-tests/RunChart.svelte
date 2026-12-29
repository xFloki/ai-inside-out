<!--
  RunChart: the loss curves of one recorded training run (runs.json), on paper.
  The label says what is drawn and never what is wrong with the run: that is the question.
-->
<script lang="ts">
  import LineChart from '@kit/LineChart.svelte';
  import type { RunLog } from './types';

  interface Props {
    log: RunLog;
    /** What the run is called for a screen reader, e.g. "the run of question 2". */
    name: string;
    height?: number;
  }
  let { log, name, height = 220 }: Props = $props();

  const points = (values: number[]) =>
    values.map((value, i): [number, number] => [log.step[i], value]);
  const top = $derived(Math.max(2.6, ...log.train, ...log.val));
  const last = $derived(log.step.length - 1);
</script>

<div class="run">
  <LineChart
    label="Training and validation loss of {name}, over {log.step[last]} steps"
    series={[
      { name: 'validation', kind: 'neutral', points: points(log.val), dashed: true },
      { name: 'training', kind: 'grad', points: points(log.train) },
    ]}
    xLabel="step"
    yLabel="loss"
    yDomain={[0, top]}
    legend="legend"
    {height}
  />
  <p>
    Correct at the end: {Math.round(log.train_accuracy[last] * 100)}% of the training pictures,
    {Math.round(log.val_accuracy[last] * 100)}% of new ones.
  </p>
</div>

<style>
  .run {
    margin-block: var(--sp-4);
  }
  p {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
</style>
