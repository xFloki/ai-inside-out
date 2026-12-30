<!--
  The star piece of the lesson: a shape dissolves into noise, then new points are
  made from fresh noise by the trained network, in the browser.

  Step 1 of the scene, "Add noise": every data point follows q_sample from t = 0 to
  t = T with one fixed noise vector. Step 2, "Remove noise": a sampling run that
  starts from other random points and never sees the data. The run is computed in
  the background when a control changes and kept, so the scene can be scrubbed.

  Data: denoisers.bin, shapes.json and schedules.json from the lesson's export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    Button,
    Readout,
    Legend,
    LineChart,
    Timeline,
    ElementSize,
    isCapturing,
    phase,
  } from '@kit';
  import { loadData, loadTensors, type Tensor } from '@core/data';
  import { fmt } from '@core/format';
  import { lerp } from '@core/math';
  import Plot, { type Painter } from '@lessons/m09_generative_media/_shared/Plot.svelte';
  import {
    DOMAIN,
    LESSON,
    SamplingRun,
    cloudDistance,
    denoiserFrom,
    gaussianPoints,
    qSample,
    type ScheduleName,
    type Schedules,
    type ShapeName,
  } from './diffusion';

  const N = 700; // points drawn, for the data and for the samples
  const SLICE = 3; // sampling updates per background slice, about 10 ms
  const SHAPES = [
    { value: 'letters', label: 'Letters' },
    { value: 'spiral', label: 'Spiral' },
    { value: 'moons', label: 'Moons' },
  ] as const;
  const SCHEDULES = [
    { value: 'linear', label: 'Linear' },
    { value: 'cosine', label: 'Cosine' },
  ] as const;
  const STEP_OPTIONS = [5, 10, 25, 50, 200] as const;

  let tensors = $state.raw<Record<string, Tensor> | null>(null);
  let shapes = $state.raw<Record<ShapeName, number[][]> | null>(null);
  let schedules = $state.raw<Schedules | null>(null);
  let shape = $state<ShapeName>('letters');
  let schedule = $state<ScheduleName>('linear');
  let nSteps = $state<number>(200);
  let seed = $state(1);
  let run = $state.raw<SamplingRun | null>(null);
  let computed = $state(0); // finished updates of the run
  let capturing = $state(false);

  const tl = new Timeline({ duration: 14, steps: ['Add noise', 'Remove noise'] });
  const stage = new ElementSize(900, 480);

  onMount(async () => {
    capturing = isCapturing();
    [tensors, shapes, schedules] = await Promise.all([
      loadTensors(LESSON, 'denoisers'),
      loadData<Record<ShapeName, number[][]>>(LESSON, 'shapes'),
      loadData<Schedules>(LESSON, 'schedules'),
    ]);
  });

  // A control changed: start a new run and fill it in slices, so the page stays responsive.
  $effect(() => {
    if (!tensors || !schedules) return;
    const next = new SamplingRun(
      denoiserFrom(tensors, shape, schedule),
      schedules.schedules[schedule].alpha_bar,
      nSteps,
      N,
      seed * 100,
    );
    run = next;
    computed = 0;
    // Computes the run in slices so the page stays responsive; no frame depends on it.
    let timer = 0;
    const fill = () => {
      for (let i = 0; i < SLICE; i++) next.advance();
      computed = next.frames.length - 1;
      if (!next.done) timer = window.setTimeout(fill, 0); // doctor-allow wall-clock: background computing, not animation
    };
    timer = window.setTimeout(fill, 0); // doctor-allow wall-clock: background computing, not animation
    return () => window.clearTimeout(timer);
  });

  const data = $derived(shapes ? shapes[shape].slice(0, N).flat() : null);
  const reference = $derived(shapes ? shapes[shape].flat() : null);
  const alphaBar = $derived(schedules?.schedules[schedule].alpha_bar ?? null);
  const forwardNoise = gaussianPoints(11, N);
  const ready = $derived(run !== null && data !== null && (!capturing || computed >= nSteps));

  const removing = $derived(tl.step === 1);
  const progress = $derived(phase(tl.stepT, 0.06, 0.86));
  // The shape appears in the last steps of a run, so the scene slows down towards them.
  const share = $derived(1 - (1 - progress) ** 2);
  // Position inside the run, in updates; it cannot pass what has been computed.
  const position = $derived(Math.min(share * nSteps, computed));
  const waiting = $derived(removing && share * nSteps > computed + 1);
  const T = $derived(schedules?.T ?? 200);
  const t = $derived.by(() => {
    if (!removing || !run) return Math.round(progress * T);
    const i = Math.floor(position);
    return Math.round(lerp(run.level(i), run.level(i + 1), position - i));
  });

  const cloud = $derived.by(() => {
    if (!data || !alphaBar || !run) return null;
    if (!removing) return qSample(data, forwardNoise, alphaBar[t]);
    const i = Math.min(Math.floor(position), run.frames.length - 1);
    const from = run.frames[i];
    const to = run.frames[i + 1] ?? from;
    const u = position - i;
    return u === 0 ? from : from.map((v, k) => lerp(v, to[k], u));
  });
  const distance = $derived(cloud && reference ? cloudDistance(cloud, reference) : null);
  const signal = $derived(alphaBar ? Math.sqrt(alphaBar[t]) : 1);
  const finished = $derived(removing && position >= nSteps);

  const wide = $derived(stage.width >= 700);
  const mapSize = $derived(capturing ? 400 : 480);
  const curves = $derived(
    alphaBar
      ? [
          {
            name: 'signal',
            kind: 'token' as const,
            points: alphaBar.map((a, i) => [i, Math.sqrt(a)] as const),
          },
          {
            name: 'noise',
            kind: 'neutral' as const,
            points: alphaBar.map((a, i) => [i, Math.sqrt(1 - a)] as const),
          },
        ]
      : [],
  );

  // Measured in Python with 1,000 samples per setting, for the chosen shape.
  const quality = $derived(
    schedules
      ? SCHEDULES.map(({ value, label }) => {
          const q = schedules!.quality[`${shape}_${value}`];
          return {
            name: label.toLowerCase(),
            kind: 'grad' as const,
            dashed: value === 'cosine',
            points: q.steps.map((n, i) => [n, q.distance[i]] as const),
          };
        })
      : [],
  );
  const qualityText = $derived(
    quality.map((q) => `${q.name}: ${q.points.map(([, d]) => fmt(d, 3)).join(', ')}`).join('. '),
  );

  function draw(p: Painter) {
    p.grid([-2, -1, 0, 1, 2]);
    if (!cloud) return;
    p.dots(cloud, N, p.color(removing ? 'prob' : 'token'), 2.1, 0.75);
  }

  function reset() {
    shape = 'letters';
    schedule = 'linear';
    nSteps = 200;
    seed = 1;
    tl.reset();
  }

  /** Show the effect of a sampling control: jump to where the noise starts to go. */
  function replay() {
    tl.goToStep(1);
    tl.play();
  }
</script>

<Piece
  id="denoising-lab"
  title="From a shape to noise, and from noise to a shape"
  data="real"
  prompt="Press play and watch both halves. Then set `Sampling steps` to 5, and compare with 25."
  source="lessons/m09_generative_media/l03_diffusion/diffusion.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready} autoplay>
    {#snippet children()}
      <div class="panels" class:is-wide={wide} style:--map={`${mapSize}px`} use:stage.observe>
        <section aria-label="The points">
          <h4>{removing ? 'New points, made from noise' : 'Data points, losing their shape'}</h4>
          <Plot
            domain={DOMAIN}
            {draw}
            maxSize={mapSize}
            label={removing
              ? `${N} generated points at noise step ${t} of ${T}.`
              : `${N} data points with the noise of step ${t} of ${T}.`}
          />
        </section>
        <section class="chart" aria-label="The noise schedule">
          <h4>How much signal and noise a point holds</h4>
          <LineChart
            series={curves}
            label={`Signal and noise at every step of the ${schedule} schedule. At step ${t} the signal is ${fmt(signal)}.`}
            xLabel="noise step t"
            xDomain={[0, T]}
            yDomain={[0, 1]}
            height={capturing ? 165 : wide ? 205 : 130}
            cursor={t}
          />
          {#if wide}
            <h4 class="second">Quality of the finished points, by sampling steps</h4>
            <LineChart
              series={quality}
              label={`Distance to the data after sampling the ${shape} with 5 to 200 steps. ${qualityText}`}
              xLabel="sampling steps"
              yLabel="distance"
              logX
              xDomain={[4.6, 215]}
              logY
              showPoints
              height={capturing ? 160 : 215}
              cursor={nSteps}
            />
          {/if}
        </section>
      </div>
    {/snippet}

    {#snippet caption()}
      {#if !ready}
        Loading the networks…
      {:else if waiting}
        Computing the samples…
      {:else if !removing && t === 0}
        The training data: {N} points of the shape.
      {:else if !removing && t < T}
        Each point keeps a shrinking share of where it was and gets more noise. The training data
        for the network is made this way.
      {:else if !removing}
        Nothing of the shape is left. This is indistinguishable from plain random points.
      {:else if position === 0}
        A new start: fresh random points. They were never part of the shape.
      {:else if !finished}
        The network looks at each point, predicts the noise in it, and removes a part of it. It
        moves every point on its own.
      {:else}
        {N} new points, made in {nSteps} steps by a network with 9,154 parameters, in your browser.
      {/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="noise step t" value={`${t}`} hint={`of ${T}`} />
    <Readout label="signal left" value={fmt(signal)} kind="token" />
    <Readout
      label="distance to the data"
      value={distance === null ? '…' : fmt(distance, 3)}
      kind="grad"
    />
    <Legend
      items={[
        { kind: 'token', label: 'data points', mark: 'dot' },
        { kind: 'prob', label: 'generated points', mark: 'dot' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Sampling steps"
      bind:value={nSteps}
      options={STEP_OPTIONS}
      onchange={replay}
    />
    <Segmented label="Shape" bind:value={shape} options={SHAPES} />
    <Segmented label="Noise schedule" bind:value={schedule} options={SCHEDULES} />
    <Button
      variant="quiet"
      onclick={() => {
        seed += 1;
        replay();
      }}
    >
      New noise
    </Button>
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-4) var(--sp-6);
    align-items: start;
  }
  .panels.is-wide {
    grid-template-columns: minmax(0, var(--map)) minmax(0, 1fr);
  }
  section {
    min-width: 0;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 400;
    letter-spacing: 0;
    color: var(--text-2);
    font-variation-settings: normal;
  }
  h4.second {
    margin-top: var(--sp-4);
  }
</style>
