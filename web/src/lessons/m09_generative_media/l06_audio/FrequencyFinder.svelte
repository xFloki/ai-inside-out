<!--
  How a spectrum is computed, by hand: multiply the sound by a probe wave and add up. The learner
  tunes the probe; only a pitch that is in the sound adds up to something.

  The sound is made here from two sine waves. `match` is the function of the same name in
  spectrogram.py.
-->
<script lang="ts">
  import { Goal, LineChart, Piece, Readout, Slider } from '@kit';
  import { fmt } from '@core/format';
  import { match } from './spectral';

  const RATE = 16_000;
  const COUNT = 320;
  const HIDDEN = [
    { frequency: 300, amplitude: 0.6 },
    { frequency: 650, amplitude: 0.35 },
  ];
  const START = 180;
  const sound = Array.from({ length: COUNT }, (_, i) =>
    HIDDEN.reduce(
      (sum, h) => sum + h.amplitude * Math.sin((2 * Math.PI * h.frequency * i) / RATE),
      0,
    ),
  );

  let frequency = $state(START);
  let tried = $state<number[]>([START]);

  const now = $derived(match(sound, frequency, RATE));
  const probe = $derived(
    sound.map((_, i) => Math.cos((2 * Math.PI * frequency * i) / RATE - now.shift)),
  );
  const product = $derived(sound.map((s, i) => s * probe[i]!));
  const spectrum = $derived(
    [...tried].sort((a, b) => a - b).map((f) => ({ x: f, y: match(sound, f, RATE).strength })),
  );

  /** Sliding past a pitch counts as trying it, so the curve has no holes. */
  function tune(value: number) {
    const last = tried[tried.length - 1]!;
    const step = value > last ? 10 : -10;
    const passed: number[] = [];
    for (let f = last; f !== value; f += step) passed.push(f + step);
    tried = [...tried.filter((f) => !passed.includes(f)), ...passed];
  }

  const line = (values: readonly number[]) =>
    values.map((v, i) => `${i ? 'L' : 'M'}${i} ${(26 - 24 * v).toFixed(2)}`).join('');
  const area = (values: readonly number[], keep: (v: number) => boolean) =>
    `M0 26${values.map((v, i) => `L${i} ${(26 - 24 * (keep(v) ? v : 0)).toFixed(2)}`).join('')}L${COUNT - 1} 26Z`;
</script>

<Piece
  id="frequency-finder"
  title="Tune in to a hidden pitch"
  data="illustrative"
  prompt="Drag the probe slowly. Two pitches are hidden in this sound."
  source="lessons/m09_generative_media/l06_audio/spectrogram.py"
  grid={false}
  onreset={() => {
    frequency = START;
    tried = [START];
  }}
>
  <div class="rows">
    <p>The sound, 20 ms of it</p>
    <svg viewBox="0 0 {COUNT - 1} 52" preserveAspectRatio="none" aria-hidden="true">
      <path class="axis" d="M0 26H{COUNT}" />
      <path class="sound" d={line(sound)} />
    </svg>
    <p>× the probe wave, {frequency} Hz</p>
    <svg viewBox="0 0 {COUNT - 1} 52" preserveAspectRatio="none" aria-hidden="true">
      <path class="axis" d="M0 26H{COUNT}" />
      <path class="probe" d={line(probe)} />
    </svg>
    <p>= the product. What is above the line counts for, what is below counts against</p>
    <svg viewBox="0 0 {COUNT - 1} 52" preserveAspectRatio="none" aria-hidden="true">
      <path class="above" d={area(product, (v) => v > 0)} />
      <path class="below" d={area(product, (v) => v < 0)} />
      <path class="axis" d="M0 26H{COUNT}" />
    </svg>
    <p>The match for every pitch you have tried</p>
    <LineChart
      label="Match strength for each probe frequency tried so far"
      series={[{ name: 'match', kind: 'vector', points: spectrum }]}
      xLabel="probe pitch (Hz)"
      yLabel="match"
      xDomain={[100, 1000]}
      yDomain={[0, 0.7]}
      cursor={frequency}
      height={170}
      legend="none"
    />
  </div>

  {#snippet readout()}
    <Readout label="match" value={fmt(now.strength)} kind="vector" large />
    <Goal
      id="m09-l06-two-pitches"
      label="Find both hidden pitches: two tall peaks in the bottom curve."
      met={HIDDEN.every((h) => tried.includes(h.frequency))}
      progress={HIDDEN.filter((h) => tried.includes(h.frequency)).length / 2}
      success="300 Hz and 650 Hz. The height of each peak is how loud that pitch is in the mix. The small bumps are there because 20 ms is a very short sound."
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Probe pitch"
      bind:value={frequency}
      min={100}
      max={1000}
      step={10}
      format={(v) => `${v} Hz`}
      kind="param"
      oninput={tune}
      width="min(100%, 24rem)"
    />
  {/snippet}
</Piece>

<style>
  .rows {
    display: grid;
    gap: var(--sp-1);
    min-width: 0;
  }
  p {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-0);
    color: var(--inst-ink-2);
  }
  svg {
    display: block;
    width: 100%;
    height: 72px;
  }
  path {
    fill: none;
    vector-effect: non-scaling-stroke;
    stroke-width: 1.75;
  }
  .axis {
    stroke: var(--grid);
    stroke-width: 1;
  }
  .sound {
    stroke: var(--c-token);
  }
  .probe {
    stroke: var(--c-param);
  }
  .above {
    fill: color-mix(in oklab, var(--c-pos) 55%, var(--surface));
  }
  .below {
    fill: color-mix(in oklab, var(--c-neg) 55%, var(--surface));
  }
</style>
