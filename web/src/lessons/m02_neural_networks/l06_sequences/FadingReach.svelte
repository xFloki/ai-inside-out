<!--
  FadingReach: how much a character that lies d steps back still influences a
  prediction, the geometric mean over 200 windows of text the models never trained on.
  One curve per model, from fading.json.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Readout, LineChart } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON, type Fading } from './sequences';

  let fading = $state.raw<Fading | null>(null);
  let failed = $state('');
  let back = $state(20);

  onMount(() => {
    loadData<Fading>(LESSON, 'fading')
      .then((d) => (fading = d))
      .catch((error: Error) => (failed = error.message));
  });

  /** The chart stops here: further back the RNN's gradient is down to rounding noise. */
  const MAX_BACK = 50;
  const curve = (values: number[]) =>
    values.slice(0, MAX_BACK + 1).map((value, d): [number, number] => [d, value]);

  // Three lines of one kind (a gradient): the plain RNN is the gray baseline,
  // the two gated cells share the gradient color, dashed and solid.
  const series = $derived(
    fading
      ? [
          { name: 'RNN', kind: 'neutral' as const, points: curve(fading.rnn) },
          { name: 'GRU', kind: 'grad' as const, dashed: true, points: curve(fading.gru) },
          { name: 'LSTM', kind: 'grad' as const, points: curve(fading.lstm) },
        ]
      : [],
  );

  /** 0.0021 → "1 in 472": easier to weigh than a row of zeros. */
  function oneIn(value: number): string {
    if (value >= 0.995) return 'all of it';
    const n = 1 / value;
    if (n < 1000) return `1 in ${fmt(n, n < 10 ? 1 : 0)}`;
    if (n < 1e6) return `1 in ${Math.round(n).toLocaleString('en-US')}`;
    if (n < 1e9) return `1 in ${fmt(n / 1e6, n < 1e7 ? 1 : 0)} million`;
    return `1 in ${fmt(n / 1e9, n < 1e10 ? 1 : 0)} billion`;
  }
  const ratio = $derived(fading ? fading.lstm[back] / fading.rnn[back] : NaN);
</script>

<Piece
  id="fading-reach"
  title="How far back does a prediction reach?"
  data="real"
  prompt="Drag the slider from 5 characters back to 40 and watch the three numbers move apart."
  source="lessons/m02_neural_networks/l06_sequences/export.py"
  onreset={() => (back = 20)}
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !fading}
    <p class="status">Loading…</p>
  {:else}
    <LineChart
      label="Influence of a character on a prediction, by how many characters back it lies, for three recurrent models"
      {series}
      xLabel="characters back"
      yLabel="influence left (log scale)"
      logY
      xDomain={[0, MAX_BACK]}
      yDomain={[1e-11, 1]}
      height={300}
      cursor={back}
      oncursor={(x, dragging) =>
        dragging && x !== null && (back = Math.max(1, Math.min(MAX_BACK, Math.round(x))))}
      xFormat={(v) => fmt(v, 0)}
      yFormat={(v) => (v >= 0.01 ? fmt(v, 2) : v.toExponential(0))}
      legend="legend"
    />
  {/if}

  {#snippet readout()}
    {#if fading}
      <Readout label="characters back" value={`${back}`} />
      <Readout label="RNN" value={oneIn(fading.rnn[back])} kind="neutral" />
      <Readout label="GRU" value={oneIn(fading.gru[back])} kind="grad" />
      <Readout label="LSTM" value={oneIn(fading.lstm[back])} kind="grad" />
      <Readout
        label="LSTM against RNN"
        value={`${ratio >= 100 ? Math.round(ratio).toLocaleString('en-US') : fmt(ratio, 1)}×`}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Characters back"
      bind:value={back}
      min={1}
      max={MAX_BACK}
      step={1}
      format={(v) => fmt(v, 0)}
      kind="token"
      width="18rem"
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6);
    color: var(--text-2);
  }
</style>
