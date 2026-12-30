<!--
  The main piece of the lesson: watch the two networks of a GAN play against each other.

  Left: the plane with the real points, the generated points, and behind them the
  discriminator's opinion of every place. A ring marks each cloud the generator covers.
  Right: the two losses. The learner changes how fast the discriminator learns and sees the
  generator cover all eight clouds, or run from one to the next.

  Data: runs.json, points.bin and heat.bin from the lesson's export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    Readout,
    Legend,
    LineChart,
    Timeline,
    ElementSize,
    isCapturing,
    phase,
  } from '@kit';
  import { loadData, loadTensors, type Tensor } from '@core/data';
  import { fmt, fmtCount } from '@core/format';
  import Plot, { type Painter } from '@lessons/m09_generative_media/_shared/Plot.svelte';
  import { LESSON, pointsAt, type RunId, type Runs } from './gans';

  const OPTIONS = [
    { value: 'slow_d', label: '5× slower' },
    { value: 'equal', label: 'same speed' },
    { value: 'fast_d', label: '3× faster' },
    { value: 'penalty', label: 'same + penalty' },
  ] as const;

  let data = $state.raw<Runs | null>(null);
  let points = $state.raw<Record<string, Tensor> | null>(null);
  let heat = $state.raw<Record<string, Tensor> | null>(null);
  let id = $state<RunId>('slow_d');
  let capturing = $state(false);

  const tl = new Timeline({ duration: 14 });
  const stage = new ElementSize(900, 480);

  onMount(async () => {
    capturing = isCapturing();
    const [d, p, h] = await Promise.all([
      loadData<Runs>(LESSON, 'runs'),
      loadTensors(LESSON, 'points'),
      loadTensors(LESSON, 'heat'),
    ]);
    data = d;
    points = p;
    heat = h;
  });

  const ready = $derived(data !== null && points !== null && heat !== null);
  const run = $derived(data?.runs.find((r) => r.id === id) ?? null);
  const last = $derived((data?.n_frames ?? 2) - 1);
  const position = $derived(phase(tl.t / tl.duration, 0.03, 0.95) * last);
  const frame = $derived(Math.min(last, Math.floor(position + 1e-6)));
  const step = $derived(Math.round(position * (data?.frame_every ?? 30)));
  const covered = $derived(run?.covered[frame] ?? 0);
  const onTarget = $derived(run?.on_target[frame] ?? 0);
  const dLoss = $derived(run?.d_loss[Math.max(0, frame - 1)] ?? 0);
  const gLoss = $derived(run?.g_loss[Math.max(0, frame - 1)] ?? 0);
  const real = $derived(data ? data.real.flat() : []);
  const fake = $derived(
    data && points
      ? pointsAt(points[id].data, position, data.n_points, data.n_frames, data.point_scale)
      : null,
  );
  // One clump or spread out? Total spread of the generated points; the ring of clouds has 0.8.
  const clumped = $derived.by(() => {
    if (!fake) return false;
    const n = fake.length / 2;
    let variance = 0;
    for (const axis of [0, 1]) {
      let mean = 0;
      for (let i = 0; i < n; i++) mean += fake[i * 2 + axis] / n;
      for (let i = 0; i < n; i++) variance += (fake[i * 2 + axis] - mean) ** 2 / n;
    }
    return Math.sqrt(variance) < 0.4;
  });
  const best = $derived(run ? Math.max(...run.covered) : 0);

  const wide = $derived(stage.width >= 760);
  const domain = $derived.by(() => {
    const e = data?.extent ?? 1.4;
    return [-e, e, -e, e] as const;
  });

  function draw(p: Painter) {
    if (!data || !heat || !run) return;
    const { ctx } = p;
    const n = data.grid;
    const cell = p.size / n;
    const values = heat[id].data;
    ctx.fillStyle = p.token('--text-2');
    for (let row = 0; row < n; row++) {
      for (let col = 0; col < n; col++) {
        ctx.globalAlpha = (values[(frame * n + row) * n + col] / 255) * 0.42;
        const x = Math.floor(col * cell);
        const y = Math.floor(row * cell);
        ctx.fillRect(x, y, Math.floor((col + 1) * cell) - x, Math.floor((row + 1) * cell) - y);
      }
    }
    ctx.globalAlpha = 1;
    p.dots(real, real.length / 2, p.color('token'), 2, 0.9);
    ctx.lineWidth = 2;
    ctx.strokeStyle = p.color('prob');
    data.mode_centers.forEach(([x, y], i) => {
      if (run.share[frame][i] < 0.02) return;
      ctx.beginPath();
      ctx.arc(p.x(x), p.y(y), p.size * 0.075, 0, 2 * Math.PI);
      ctx.stroke();
    });
    if (fake) {
      ctx.fillStyle = p.color('prob');
      ctx.strokeStyle = p.token('--surface');
      ctx.lineWidth = 1;
      for (let i = 0; i < data.n_points; i++) {
        ctx.beginPath();
        ctx.arc(p.x(fake[i * 2]), p.y(fake[i * 2 + 1]), 3.2, 0, 2 * Math.PI);
        ctx.fill();
        ctx.stroke();
      }
    }
  }

  const line = (values: number[], every: number) =>
    values.map((v, i) => [(i + 1) * every, v] as [number, number]);
  const series = $derived(
    data && run
      ? [
          // Balance first, so that the losses and their dots are drawn on top.
          ...[data.balance.d_loss, data.balance.g_loss].map((y) => ({
            name: '',
            kind: 'neutral' as const,
            dashed: true,
            points: [
              [0, y],
              [data!.steps, y],
            ] as [number, number][],
          })),
          { name: 'D loss', kind: 'grad' as const, points: line(run.d_loss, data.frame_every) },
          { name: 'G loss', kind: 'grad' as const, points: line(run.g_loss, data.frame_every) },
        ]
      : [],
  );

  function replay() {
    tl.reset();
    tl.play();
  }
  function reset() {
    id = 'slow_d';
    tl.reset();
  }
</script>

<Piece
  id="two-players"
  title="A forger and a detective, learning from each other"
  data="real"
  prompt="Watch one run to the end. Then let `D` learn 3× faster and compare the losses."
  source="lessons/m09_generative_media/l02_gans/gans.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready} autoplay>
    {#snippet children()}
      <div class="panels" class:is-wide={wide} use:stage.observe>
        <Plot
          {domain}
          {draw}
          maxSize={capturing ? 440 : 470}
          label={`Training step ${step}. The generated points cover ${covered} of the 8 clouds of real points.`}
        />
        <div class="side">
          <LineChart
            label="The losses of the two networks during training"
            {series}
            xLabel="training step"
            yLabel="loss"
            xDomain={[0, data?.steps ?? 6000]}
            yDomain={[0.4, 1.6]}
            height={wide ? 300 : 210}
            cursor={step}
            dimAfterCursor
            legend="direct"
          />
          <Legend
            items={[
              {
                kind: 'neutral',
                label: 'where the two losses sit at perfect balance',
                mark: 'dash',
              },
            ]}
          />
        </div>
      </div>
    {/snippet}

    {#snippet caption()}
      {#if !ready}
        Loading the training runs…
      {:else if frame === 0}
        The generator G starts with a small clump in the middle. The discriminator D has learned
        nothing yet.
      {:else if frame === last}
        The run ends with {covered} of 8 clouds covered (ringed).
        {#if best > covered}Its best moment was {best} of 8.{/if}
        {#if covered <= 2 && clumped}All of G's points sit in one clump: mode collapse.{/if}
        {#if id === 'slow_d'}The nearly even gray means that D can hardly tell real from fake
          anywhere.{/if}
      {:else if covered <= 2 && !clumped}
        G's points are spread out, and cover {covered} of 8 clouds so far.
      {:else if covered === 0}
        G's points form one clump between the clouds, where D learns to spot them.
      {:else if covered <= 2}
        Many different inputs, almost the same output: G's points form a clump that moves from cloud
        to cloud. This is mode collapse. A ring marks a cloud that G covers.
      {:else}
        G covers {covered} of 8 clouds (ringed). The lighter a place, the surer D is that points there
        are real.
      {/if}
    {/snippet}

    {#snippet position()}
      step {fmtCount(step)}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="clouds covered" value={`${covered} of 8`} kind="prob" />
    <Readout label="points on a cloud" value={`${Math.round(onTarget * 100)}%`} kind="prob" />
    <Readout label="D loss" value={frame === 0 ? '…' : fmt(dLoss)} kind="grad" />
    <Readout label="G loss" value={frame === 0 ? '…' : fmt(gLoss)} kind="grad" />
    <Legend
      items={[
        { kind: 'token', label: 'real points', mark: 'dot' },
        { kind: 'prob', label: 'generated points', mark: 'dot' },
        { kind: 'neutral', label: 'lighter area: D says “real”', mark: 'box' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented label="D learns" bind:value={id} options={OPTIONS} onchange={replay} />
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-4) var(--sp-6);
    align-items: center;
  }
  .panels.is-wide {
    grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
  }
  .side {
    min-width: 0;
    display: grid;
    gap: var(--sp-2);
  }
</style>
