<!--
  What the network sees and says: one noisy point at one noise level.

  Drag the point or change the step. The arrow is the noise the network predicts;
  following it backwards gives its guess of the clean point. The field of small
  strokes shows the guess's direction all over the plane. At high noise every guess
  is near the middle of the data, at low noise it is the closest part of the shape.

  Data: denoisers.bin (letters, linear schedule), shapes.json, schedules.json.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Readout, Legend, ElementSize } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmtSigned, fmt } from '@core/format';
  import Plot, { type Painter } from '@lessons/m09_generative_media/_shared/Plot.svelte';
  import type { Dense } from '@lessons/m09_generative_media/_shared/mlp';
  import {
    DOMAIN,
    LESSON,
    denoiserFrom,
    guessClean,
    predictNoise,
    type Schedules,
  } from './diffusion';

  const FIELD = 15; // strokes per side
  const START_T = 50;

  let net = $state.raw<Dense[] | null>(null);
  let schedules = $state.raw<Schedules | null>(null);
  let shape = $state.raw<number[] | null>(null);
  let t = $state(START_T);
  let x = $state<[number, number]>([0.29, 0.163]);
  const stage = new ElementSize(900, 480);

  onMount(async () => {
    const [tensors, shapes, loaded] = await Promise.all([
      loadTensors(LESSON, 'denoisers'),
      loadData<Record<string, number[][]>>(LESSON, 'shapes'),
      loadData<Schedules>(LESSON, 'schedules'),
    ]);
    net = denoiserFrom(tensors, 'letters', 'linear');
    shape = shapes.letters.slice(0, 700).flat();
    schedules = loaded;
    reset();
  });

  function reset() {
    t = START_T;
    if (schedules) x = [schedules.worked.x_t[0], schedules.worked.x_t[1]];
  }

  const alphaBar = $derived(schedules ? schedules.schedules.linear.alpha_bar[t] : 1);
  const eps = $derived(net && schedules ? predictNoise(net, x, 1, t / schedules.T) : null);
  const guess = $derived(eps ? guessClean(x, eps, alphaBar) : null);

  const centers = Array.from({ length: FIELD * FIELD }, (_, i) => [
    DOMAIN[0] + ((i % FIELD) + 0.5) * ((DOMAIN[1] - DOMAIN[0]) / FIELD),
    DOMAIN[2] + (Math.floor(i / FIELD) + 0.5) * ((DOMAIN[3] - DOMAIN[2]) / FIELD),
  ]).flat();
  const field = $derived(
    net && schedules ? predictNoise(net, centers, FIELD * FIELD, t / schedules.T) : null,
  );

  function arrow(p: Painter, x0: number, y0: number, x1: number, y1: number, color: string) {
    const { ctx } = p;
    const angle = Math.atan2(y1 - y0, x1 - x0);
    const length = Math.hypot(x1 - x0, y1 - y0);
    if (length < 2) return;
    const head = Math.min(9, length * 0.6);
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    ctx.lineTo(x1 - Math.cos(angle) * head * 0.8, y1 - Math.sin(angle) * head * 0.8);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x1 - head * Math.cos(angle - 0.45), y1 - head * Math.sin(angle - 0.45));
    ctx.lineTo(x1 - head * Math.cos(angle + 0.45), y1 - head * Math.sin(angle + 0.45));
    ctx.fill();
  }

  function draw(p: Painter) {
    p.grid([-2, -1, 0, 1, 2]);
    const { ctx } = p;
    if (shape) p.dots(shape, shape.length / 2, p.color('token'), 1.8, 0.45);
    if (field) {
      // Which way the guess lies from each place, as strokes of one length.
      ctx.strokeStyle = p.token('--text-3');
      ctx.fillStyle = p.token('--text-3');
      ctx.lineWidth = 1;
      for (let i = 0; i < FIELD * FIELD; i++) {
        const cx = p.x(centers[i * 2]);
        const cy = p.y(centers[i * 2 + 1]);
        if (cx < 26 || cy > p.size - 22) continue; // keep the axis labels readable
        const ex = field[i * 2];
        const ey = field[i * 2 + 1];
        const reach = (Math.min(1, Math.hypot(ex, ey)) * p.size) / FIELD / 2.4;
        const norm = Math.hypot(ex, ey) || 1;
        const dx = (-ex / norm) * reach;
        const dy = (ey / norm) * reach;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.lineTo(cx + dx, cy + dy);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(cx, cy, 1.4, 0, 2 * Math.PI);
        ctx.fill();
      }
    }
    if (!eps || !guess) return;
    const px = p.x(x[0]);
    const py = p.y(x[1]);
    const gx = p.x(guess[0]);
    const gy = p.y(guess[1]);
    // From the edge of one dot to the edge of the other; a head only when there is room.
    const length = Math.hypot(gx - px, gy - py);
    if (length > 20) {
      const ux = (gx - px) / length;
      const uy = (gy - py) / length;
      const [ax, ay] = [px + 9 * ux, py + 9 * uy];
      const [bx, by] = [gx - 9 * ux, gy - 9 * uy];
      ctx.lineCap = 'butt';
      ctx.strokeStyle = p.token('--surface');
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(bx, by);
      ctx.stroke();
      ctx.lineWidth = 2.5;
      if (length > 36) arrow(p, ax, ay, bx, by, p.color('prob'));
      else {
        ctx.strokeStyle = p.color('prob');
        ctx.beginPath();
        ctx.moveTo(ax, ay);
        ctx.lineTo(bx, by);
        ctx.stroke();
      }
    }
    ctx.lineWidth = 3;
    for (const [cx, cy, color, r] of [
      [px, py, p.token('--text'), 7],
      [gx, gy, p.color('prob'), 6],
    ] as const) {
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, 2 * Math.PI);
      ctx.fillStyle = color;
      ctx.strokeStyle = p.token('--surface');
      ctx.fill();
      ctx.stroke();
    }
  }

  const pair = (v: ArrayLike<number>) => `(${fmtSigned(v[0])}, ${fmtSigned(v[1])})`;
  const wide = $derived(stage.width >= 700);
</script>

<Piece
  id="noise-guess"
  title="One noisy point, one guess"
  data="real"
  prompt="Drag the white point near a letter and set the step to 10. Then move it to 120 and watch where the guess goes."
  source="lessons/m09_generative_media/l03_diffusion/diffusion.py"
  grid={false}
  onreset={reset}
>
  <div class="panels" class:is-wide={wide} use:stage.observe>
    <Plot
      domain={DOMAIN}
      {draw}
      point={x}
      onpoint={(a, b) => (x = [a, b])}
      maxSize={460}
      label={`A noisy point at ${pair(x)}. The network's guess of the clean point is ${guess ? pair(guess) : 'loading'}. Drag or use the arrow keys to move the point.`}
    />
    <dl>
      <dt>1. The noisy point</dt>
      <dd><b>x</b><sub>t</sub> = {pair(x)}</dd>
      <dt>2. The noise the network sees in it</dt>
      <dd>noise = {eps ? pair(eps) : '…'}</dd>
      <dt>3. Take that noise out</dt>
      <dd>
        (<b>x</b><sub>t</sub> − {fmt(Math.sqrt(1 - alphaBar), 3)} · noise) / {fmt(
          Math.sqrt(alphaBar),
          3,
        )}
      </dd>
      <dd class="result">
        <span class="dot" aria-hidden="true"></span>= {guess ? pair(guess) : '…'}
      </dd>
    </dl>
  </div>

  {#snippet readout()}
    <Readout label="signal left" value={fmt(Math.sqrt(alphaBar))} kind="token" />
    <Readout label="noise" value={fmt(Math.sqrt(1 - alphaBar))} kind="neutral" />
    <Legend
      items={[
        { kind: 'token', label: 'the shape', mark: 'dot' },
        { kind: 'prob', label: 'guess of the clean point', mark: 'dot' },
        { kind: 'neutral', label: 'direction of the guess from each place', mark: 'line' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Noise step t"
      bind:value={t}
      min={5}
      max={130}
      step={5}
      width="20rem"
      format={(v) => String(v)}
    />
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    gap: var(--sp-4) var(--sp-6);
    align-items: center;
  }
  .panels.is-wide {
    grid-template-columns: minmax(0, 460px) auto;
    justify-content: center;
    column-gap: var(--sp-7);
  }
  dl {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-1);
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  dt {
    margin-top: var(--sp-4);
    font-size: var(--fs-0);
    color: var(--text-3);
  }
  dt:first-child {
    margin-top: 0;
  }
  dd {
    margin: var(--sp-1) 0 0;
  }
  .result {
    font-weight: 600;
  }
  .dot {
    display: inline-block;
    width: 0.7em;
    height: 0.7em;
    margin-right: 0.5em;
    border-radius: 50%;
    background: var(--c-prob);
  }
</style>
