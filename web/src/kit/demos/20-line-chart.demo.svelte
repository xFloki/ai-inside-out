<script module lang="ts">
  export const meta = {
    name: 'LineChart',
    group: 'Data views',
    summary:
      'One or a few series over a continuous x: loss curves, schedules, accuracy against budget. A cursor marks "now" for a Scene; hover or arrow keys read every series at the nearest x.',
    usage: `<Scene timeline={tl}>
  {#snippet children()}
    <LineChart
      label="Training and validation loss over 60 epochs"
      series={[
        { name: 'training', kind: 'grad', points: train },              // [x, y][] or {x, y}[]
        { name: 'validation', kind: 'neutral', points: val, dashed: true },
      ]}
      xLabel="epoch" yLabel="loss" {logY}
      cursor={tl.progress * 60} dimAfterCursor
      markers={[{ x: best, y: val[best][1], label: 'lowest validation loss' }]}
      oncursor={(x, dragging) => dragging && x !== null && tl.seek((x / 60) * tl.duration)}
    />
  {/snippet}
</Scene>

Other props: xDomain, yDomain, logX, height (260), xFormat, yFormat, showPoints, smooth,
legend ('auto' | 'direct' | 'legend' | 'none'), series[].area.
Shared axes for your own SVG views: import { Axes, axisMargin, pickTicks } from '@kit'.`,
  };
</script>

<script lang="ts">
  import { Piece, Scene, Toggle, Readout, Timeline } from '@kit';
  import { createRng, randn } from '@core/rng';
  import { fmt } from '@core/format';
  import { lerp } from '@core/math';
  import LineChart from '../LineChart.svelte';

  const EPOCHS = 60;
  const START = 0.62;

  // A made-up training run: both losses fall, then the model starts to memorise.
  const rng = createRng(11);
  const train: [number, number][] = [];
  const val: [number, number][] = [];
  for (let e = 0; e <= EPOCHS; e++) {
    const fast = 1.5 * Math.exp(-e / 6);
    const fit = fast + 0.7 * Math.exp(-e / 25) + 0.05;
    const held =
      fast + 0.45 * Math.exp(-e / 14) + 0.45 + 0.012 * Math.pow(Math.max(0, e - 18), 1.15);
    train.push([e, fit * (1 + 0.03 * randn(rng))]);
    val.push([e, held * (1 + 0.025 * randn(rng))]);
  }
  const best = val.reduce((b, p, i) => (p[1] < val[b][1] ? i : b), 0);

  const tl = new Timeline({ duration: 12 });
  tl.seek(START * tl.duration);
  let logY = $state(false);

  const epoch = $derived(tl.progress * EPOCHS);
  const at = (points: [number, number][], x: number) => {
    const i = Math.min(EPOCHS - 1, Math.floor(x));
    return lerp(points[i][1], points[i + 1][1], x - i);
  };

  function scrub(x: number | null, dragging: boolean) {
    if (!dragging || x === null) return;
    tl.pause();
    tl.seek((x / EPOCHS) * tl.duration);
  }

  function reset() {
    logY = false;
    tl.pause();
    tl.seek(START * tl.duration);
  }
</script>

<Piece
  id="kit-line-chart"
  title="Training and validation loss"
  data="illustrative"
  prompt="Press play to train. Drag across the chart to scrub, hover to read both losses at an epoch."
  source="web/src/kit/demos/20-line-chart.demo.svelte"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} speeds>
    {#snippet children()}
      <LineChart
        label="Training and validation loss over 60 epochs. Training loss keeps falling; validation loss turns upward after epoch {best}."
        series={[
          { name: 'training', kind: 'grad', points: train },
          { name: 'validation', kind: 'neutral', points: val, dashed: true },
        ]}
        xLabel="epoch"
        yLabel="loss"
        {logY}
        cursor={epoch}
        dimAfterCursor
        markers={[{ x: best, y: val[best][1], label: 'lowest validation loss' }]}
        oncursor={scrub}
      />
    {/snippet}
    {#snippet caption()}
      {#if epoch <= best}
        Both losses fall together: what the model learns on the training set also holds on data it
        has not seen.
      {:else}
        Past epoch {best} the training loss keeps falling but the validation loss turns upward. The model
        has started to memorise.
      {/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="epoch" value={fmt(epoch, 0)} />
    <Readout label="training loss" value={fmt(at(train, epoch), 3)} kind="grad" />
    <Readout label="validation loss" value={fmt(at(val, epoch), 3)} kind="neutral" />
  {/snippet}

  {#snippet controls()}
    <Toggle label="Log scale" bind:checked={logY} />
  {/snippet}
</Piece>
