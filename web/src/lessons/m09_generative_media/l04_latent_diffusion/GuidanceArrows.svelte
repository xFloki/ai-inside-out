<!--
  Classifier-free guidance on one code: two predictions and the line through them.

  The network predicts the noise twice, without and with the label. Each arrow points
  the opposite way, towards where that prediction would move the code. Guidance walks
  along the line through both arrow tips: 0 is "without", 1 is "with", more goes beyond.

  Data: nets.bin (diffusion network) and guidance.json from the lesson's export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Slider, Legend, ElementSize } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmt, fmtSigned } from '@core/format';
  import Plot, { type Painter } from '@lessons/m09_generative_media/_shared/Plot.svelte';
  import {
    LESSON,
    NO_LABEL,
    netFrom,
    predict,
    type Guidance,
    type Latents,
    type Net,
  } from './latent';

  const DOMAIN = [-3.2, 3.2, -3.2, 3.2] as const;
  const DIGITS = Array.from({ length: 10 }, (_, i) => ({ value: i, label: String(i) }));

  let net = $state.raw<Net | null>(null);
  let latents = $state.raw<Latents | null>(null);
  let x = $state<[number, number]>([0.5, 0.5]);
  let digit = $state<number>(3);
  let scale = $state(3);
  const T01 = 0.5;
  const stage = new ElementSize(900, 460);

  onMount(async () => {
    const [nets, l] = await Promise.all([
      loadTensors(LESSON, 'nets'),
      loadData<Latents>(LESSON, 'latents'),
      loadData<Guidance>(LESSON, 'guidance'),
    ]);
    net = netFrom(nets, 'diffusion');
    latents = l;
  });

  const without = $derived(net ? predict(net, x, 1, T01, NO_LABEL) : null);
  const withLabel = $derived(net ? predict(net, x, 1, T01, digit) : null);
  const result = $derived(
    without && withLabel ? without.map((u, i) => u + scale * (withLabel[i] - u)) : null,
  );
  const target = $derived.by(() => {
    const out: number[] = [];
    if (!latents) return out;
    for (let i = 0; i < latents.n; i++) {
      if (latents.labels[i] === digit) out.push(latents.z1[i], latents.z2[i]);
    }
    return out;
  });

  function draw(p: Painter) {
    p.grid([-3, -2, -1, 0, 1, 2, 3]);
    p.dots(target, target.length / 2, p.color('vector'), 2, 0.55);
    if (!without || !withLabel || !result) return;
    const { ctx } = p;
    const [sx, sy] = [p.x(x[0]), p.y(x[1])];
    const tip = (v: Float32Array) => [p.x(x[0] - v[0]), p.y(x[1] - v[1])] as const;
    const a = tip(without);
    const b = tip(withLabel);
    const c = tip(result);
    // The line through the two tips, which guidance walks along.
    ctx.strokeStyle = p.token('--text-3');
    ctx.setLineDash([4, 4]);
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    ctx.moveTo(a[0], a[1]);
    ctx.lineTo(c[0], c[1]);
    ctx.stroke();
    ctx.setLineDash([]);
    const arrow = (to: readonly [number, number], color: string, width: number) => {
      const angle = Math.atan2(to[1] - sy, to[0] - sx);
      const length = Math.hypot(to[0] - sx, to[1] - sy);
      if (length < 12) return;
      const head = 10;
      const base = [to[0] - head * Math.cos(angle), to[1] - head * Math.sin(angle)];
      for (const [stroke, w] of [
        [p.token('--surface'), width + 4],
        [color, width],
      ] as const) {
        ctx.strokeStyle = stroke;
        ctx.lineWidth = w;
        ctx.beginPath();
        ctx.moveTo(sx, sy);
        ctx.lineTo(base[0], base[1]);
        ctx.stroke();
      }
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.moveTo(to[0], to[1]);
      ctx.lineTo(to[0] - 13 * Math.cos(angle - 0.42), to[1] - 13 * Math.sin(angle - 0.42));
      ctx.lineTo(to[0] - 13 * Math.cos(angle + 0.42), to[1] - 13 * Math.sin(angle + 0.42));
      ctx.fill();
    };
    arrow(a, p.token('--text-3'), 2.5);
    arrow(b, p.token('--text'), 2.5);
    arrow(c, p.color('prob'), 3);
    ctx.fillStyle = p.token('--text');
    ctx.strokeStyle = p.token('--surface');
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(sx, sy, 7, 0, 2 * Math.PI);
    ctx.fill();
    ctx.stroke();
  }

  const pair = (v: ArrayLike<number> | null) =>
    v ? `(${fmtSigned(v[0])}, ${fmtSigned(v[1])})` : '…';
  const wide = $derived(stage.width >= 700);

  function reset() {
    x = [0.5, 0.5];
    digit = 3;
    scale = 3;
  }
</script>

<Piece
  id="guidance-arrows"
  title="Two predictions, and the line through them"
  data="real"
  prompt="Move `Guidance` slowly from 0 to 6. At 0 and at 1 the green arrow lies on one of the other two."
  source="lessons/m09_generative_media/l04_latent_diffusion/latent_diffusion.py"
  grid={false}
  onreset={reset}
>
  <div class="panels" class:is-wide={wide} use:stage.observe>
    <Plot
      domain={DOMAIN}
      {draw}
      point={x}
      onpoint={(a, b) => (x = [a, b])}
      maxSize={440}
      label={`A noisy code at ${pair(x)} and three arrows: the move without the label, with the label ${digit}, and guided. Drag or use the arrow keys to move the code.`}
    />
    <dl>
      <dt><i class="gray"></i>Noise, without a label</dt>
      <dd>{pair(without)}</dd>
      <dt><i class="ink"></i>Noise, with the label {digit}</dt>
      <dd>{pair(withLabel)}</dd>
      <dt><i class="green"></i>Guided: without + {fmt(scale, 1)} · (with − without)</dt>
      <dd>{pair(result)}</dd>
      <dt class="note">The arrows point against the noise, the way the code will move.</dt>
    </dl>
  </div>

  {#snippet readout()}
    <Legend items={[{ kind: 'vector', label: `real codes of the ${digit}s`, mark: 'dot' }]} />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Guidance"
      bind:value={scale}
      min={0}
      max={6}
      step={0.5}
      kind="prob"
      width="16rem"
      format={(v) => fmt(v, 1)}
    />
    <Segmented label="Digit" bind:value={digit} options={DIGITS} />
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    gap: var(--sp-4) var(--sp-7);
    align-items: center;
  }
  .panels.is-wide {
    grid-template-columns: minmax(0, 440px) auto;
    justify-content: center;
  }
  dl {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-1);
    font-variant-numeric: tabular-nums;
  }
  dt {
    margin-top: var(--sp-4);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  dt:first-child {
    margin-top: 0;
  }
  dd {
    margin: var(--sp-1) 0 0;
  }
  .note {
    max-width: 22rem;
    color: var(--text-3);
  }
  i {
    display: inline-block;
    width: 1.2em;
    height: 0.2em;
    margin-right: 0.6em;
    vertical-align: middle;
  }
  .gray {
    background: var(--text-3);
  }
  .ink {
    background: var(--text);
  }
  .green {
    background: var(--c-prob);
  }
</style>
