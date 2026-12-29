<!--
  The star piece of the lesson: walk through a latent space and watch the decoder work.

  Left: where 2,000 test digits land in the two-number latent space (each drawn as a
  dot, some with their label). Right: the image the decoder produces for the probe's two numbers,
  computed in the browser on every move. The scene's timeline is a tour from the
  typical code of one digit to the next; dragging the probe leaves the tour.
  Switching to the plain autoencoder shows the same picture without the KL term.

  Data: latents.json and decoder_<model>.bin from the lesson's export.py.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    Toggle,
    Button,
    Readout,
    Legend,
    Timeline,
    ElementSize,
    isCapturing,
  } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmt, fmtSigned } from '@core/format';
  import { createRng, randn } from '@core/rng';
  import Plot, { type Painter } from '@lessons/m09_generative_media/_shared/Plot.svelte';
  import DigitImage from '@lessons/m09_generative_media/_shared/DigitImage.svelte';
  import type { Dense } from '@lessons/m09_generative_media/_shared/mlp';
  import {
    LESSON,
    decode,
    decoderFrom,
    neighbors,
    spreadOut,
    tourPoint,
    viewDomain,
    type Latents,
    type ModelName,
    type Point,
  } from './vae';

  const STOPS = 10; // one per digit
  const MODEL_OPTIONS = [
    { value: 'vae', label: 'VAE' },
    { value: 'ae', label: 'Plain autoencoder' },
  ] as const;

  let latents = $state<Latents | null>(null);
  let decoders = $state<Partial<Record<ModelName, Dense[]>>>({});
  let model = $state<ModelName>('vae');
  let showPrior = $state(true);
  let manual = $state<Point | null>(null);
  let sampleCount = 0;

  const tl = new Timeline({ duration: STOPS * 1.2, steps: STOPS });
  const stage = new ElementSize(900, 480);
  let capturing = $state(false);

  async function loadDecoder(name: ModelName) {
    if (decoders[name]) return;
    const layers = decoderFrom(await loadTensors(LESSON, `decoder_${name}`));
    decoders = { ...decoders, [name]: layers };
  }

  onMount(async () => {
    capturing = isCapturing();
    const [loaded] = await Promise.all([loadData<Latents>(LESSON, 'latents'), loadDecoder('vae')]);
    latents = loaded;
  });

  // Moving the timeline (play, step, scrub, capture) always returns to the tour.
  $effect(() => {
    void tl.t;
    untrack(() => (manual = null));
  });

  const space = $derived(latents?.[model] ?? null);
  const decoder = $derived(decoders[model] ?? null);
  const ready = $derived(space !== null && decoder !== null);
  const domain = $derived(space ? viewDomain(space) : ([-3.5, 3.5, -3.5, 3.5] as const));
  const ticks = $derived(domain[1] > 5 ? [-20, -10, 0, 10, 20] : [-2, 0, 2]);

  // Side by side when there is room: the map, and the decoded image as large as fits.
  const wide = $derived(stage.width >= 620);
  const mapSize = $derived(capturing ? 440 : 480);
  const imageSize = $derived(wide ? Math.min(280, Math.round(stage.width - mapSize - 40)) : 168);

  const fromDigit = $derived(tl.step);
  const toDigit = $derived((tl.step + 1) % STOPS);
  const probe = $derived<Point>(
    manual ?? (space ? tourPoint(space.typical, tl.step, tl.atEnd ? 1 : tl.stepT) : [0, 0]),
  );
  const pixels = $derived(decoder ? decode(decoder, probe[0], probe[1]) : null);
  const around = $derived(space && latents ? neighbors(space, latents.labels, probe) : null);
  // A visible gap: none of the drawn codes is within 2% of the view's width.
  const inGap = $derived(around !== null && around.nearest > 0.02 * (domain[1] - domain[0]));
  const resting = $derived(!manual && !tl.atEnd && tl.stepT <= 0.2);

  function draw(p: Painter) {
    p.grid(ticks);
    const { ctx } = p;
    if (space && latents) {
      // Every code as a dot, then a few of them as their digit, spread out so they stay readable.
      const flat = new Float32Array(latents.n * 2);
      for (let i = 0; i < latents.n; i++) {
        flat[i * 2] = space.z1[i];
        flat[i * 2 + 1] = space.z2[i];
      }
      p.dots(flat, latents.n, p.color('vector'), 1.6, 0.4);
    }
    const drawLabels = () => {
      if (!space || !latents) return;
      ctx.font = `600 13px ${p.token('--font-mono')}`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.lineJoin = 'round';
      ctx.lineWidth = 4;
      ctx.strokeStyle = p.token('--surface');
      ctx.fillStyle = p.color('vector');
      for (const i of spreadOut(space, (20 * (domain[1] - domain[0])) / p.size)) {
        const x = p.x(space.z1[i]);
        const y = p.y(space.z2[i]);
        // No label cut by the frame or hidden under the probe; its dot is still there.
        if (Math.min(x, y, p.size - x, p.size - y) < 9) continue;
        if (Math.hypot(x - p.x(probe[0]), y - p.y(probe[1])) < 16) continue;
        ctx.strokeText(String(latents.labels[i]), x, y);
        ctx.fillText(String(latents.labels[i]), x, y);
      }
    };
    const drawRings = () => {
      if (!showPrior) return;
      // Where z ~ N(0, I) falls: 1, 2 and 3 standard deviations around the origin.
      // On the autoencoder's huge map only the outer ring is large enough to draw.
      const unit = p.x(1) - p.x(0);
      const radii = unit > 20 ? [1, 2, 3] : [3];
      ctx.lineJoin = 'round';
      for (const radius of radii) {
        ctx.beginPath();
        ctx.arc(p.x(0), p.y(0), radius * unit, 0, 2 * Math.PI);
        ctx.setLineDash([]);
        ctx.strokeStyle = p.token('--surface');
        ctx.lineWidth = 5;
        ctx.stroke();
        ctx.setLineDash([5, 4]);
        ctx.strokeStyle = p.token(radii.length === 1 ? '--text' : '--text-3');
        ctx.lineWidth = radii.length === 1 ? 2 : 1.25;
        ctx.stroke();
      }
      ctx.setLineDash([]);
      if (radii.length === 1) {
        // Name the small ring, with a leader line into the empty corner of the map.
        const angle = Math.PI / 4;
        const edge = 3 * unit;
        const x0 = p.x(0) + Math.cos(angle) * edge;
        const y0 = p.y(0) + Math.sin(angle) * edge;
        const x1 = p.size * 0.74;
        const y1 = p.size * 0.74;
        for (const [style, width] of [
          ['--surface', 5],
          ['--text', 1.25],
        ] as const) {
          ctx.strokeStyle = p.token(style);
          ctx.lineWidth = width;
          ctx.beginPath();
          ctx.moveTo(x0, y0);
          ctx.lineTo(x1, y1);
          ctx.stroke();
        }
        ctx.font = `12px ${p.token('--font-mono')}`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'top';
        ctx.lineWidth = 5;
        ctx.strokeStyle = p.token('--surface');
        ctx.fillStyle = p.token('--text');
        ctx.strokeText('N(0, I), 3 std', x1, y1 + 5);
        ctx.fillText('N(0, I), 3 std', x1, y1 + 5);
      }
    };
    // Large rings go under the labels; the autoencoder's single small one goes on top.
    const big = p.x(1) - p.x(0) > 20;
    if (big) drawRings();
    drawLabels();
    if (!big) drawRings();
    p.axes('z₁', 'z₂');
    // The probe: a ring with a center dot, in ink so it reads on any background.
    const px = p.x(probe[0]);
    const py = p.y(probe[1]);
    ctx.lineWidth = 4;
    ctx.strokeStyle = p.token('--surface');
    ctx.beginPath();
    ctx.arc(px, py, 9, 0, 2 * Math.PI);
    ctx.stroke();
    ctx.lineWidth = 2;
    ctx.strokeStyle = p.color('prob');
    ctx.beginPath();
    ctx.arc(px, py, 9, 0, 2 * Math.PI);
    ctx.stroke();
    ctx.fillStyle = p.color('prob');
    ctx.beginPath();
    ctx.arc(px, py, 2.5, 0, 2 * Math.PI);
    ctx.fill();
  }

  function moveProbe(x: number, y: number) {
    tl.pause();
    manual = [x, y];
  }

  function samplePrior() {
    sampleCount += 1;
    const rng = createRng(100 + sampleCount);
    moveProbe(randn(rng), randn(rng));
  }

  async function chooseModel(next: ModelName) {
    await loadDecoder(next);
    manual = null;
  }

  function reset() {
    model = 'vae';
    showPrior = true;
    manual = null;
    sampleCount = 0;
    tl.reset();
  }
</script>

<Piece
  id="latent-explorer"
  title="Two numbers in, one image out"
  data="real"
  prompt="Drag the green ring across the map and watch the image change. Then switch to the plain autoencoder and press Sample a few times."
  source="lessons/m09_generative_media/l01_autoencoders_vae/vae.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready} autoplay>
    {#snippet children()}
      <div class="panels" class:is-wide={wide} style:--map={`${mapSize}px`} use:stage.observe>
        <section class="panel map" aria-label="The latent space">
          <header>
            <h4>The latent space: every digit is two numbers</h4>
          </header>
          <Plot
            {domain}
            {draw}
            point={probe}
            onpoint={moveProbe}
            maxSize={mapSize}
            label={`Latent space of the ${model === 'vae' ? 'VAE' : 'plain autoencoder'}: 2,000 test digits drawn as dots at their codes, some with their label. The probe is at z1 ${fmt(probe[0])}, z2 ${fmt(probe[1])}. Drag or use the arrow keys to move it.`}
          />
        </section>
        <section class="panel out" aria-label="The decoded image">
          <header>
            <h4>What the decoder draws there</h4>
          </header>
          <div class="decoded">
            <DigitImage
              {pixels}
              kind="prob"
              size={imageSize}
              label={around
                ? `The image decoded from the probe. The most common digit among the nearest codes is ${around.label}.`
                : 'The decoded image'}
            />
            <p class="z">
              z = (<b>{fmtSigned(probe[0])}</b>, <b>{fmtSigned(probe[1])}</b>)
            </p>
          </div>
        </section>
      </div>
    {/snippet}

    {#snippet caption()}
      {#if !ready}
        Loading the decoder…
      {:else if manual && inGap}
        None of the 2,000 digits drawn here is close to this point. The decoder still draws an
        image: it has no way to say "nothing lives here".
      {:else if manual}
        {#if around && around.votes > around.k / 2}
          The nearest codes belong mostly to {around.label}s ({around.votes} of {around.k}).
        {:else}
          The nearest codes are mixed; the most common is {around?.label} ({around?.votes} of {around?.k}).
        {/if}
        The decoder turned these two numbers into 784 pixels just now, in your browser.
      {:else if resting}
        The probe sits on a typical code of the {fromDigit}s. The decoder draws this image from two
        numbers and nothing else.
      {:else}
        Sliding from the {fromDigit}s to the {toDigit}s. Every point on the way decodes to an image,
        and neighboring points decode to similar images.
      {/if}
    {/snippet}

    {#snippet position()}
      {manual ? 'free' : `${fromDigit} → ${toDigit}`}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="z₁" value={fmtSigned(probe[0])} kind="vector" />
    <Readout label="z₂" value={fmtSigned(probe[1])} kind="vector" />
    <Readout
      label="nearest codes"
      value={around ? (inGap ? 'none close' : `${around.label}s`) : '…'}
    />
    <Legend
      items={[
        { kind: 'vector', label: '2,000 test digits, some labeled', mark: 'dot' },
        { kind: 'prob', label: 'probe and decoded image', mark: 'dot' },
        ...(showPrior
          ? [
              {
                kind: 'neutral' as const,
                label: model === 'vae' ? 'N(0, I): 1, 2, 3 std' : 'N(0, I): 3 std',
                mark: 'dash' as const,
              },
            ]
          : []),
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Model" bind:value={model} options={MODEL_OPTIONS} onchange={chooseModel} />
    <Toggle label="Show N(0, I)" bind:checked={showPrior} />
    <Button variant="quiet" onclick={samplePrior}>Sample z from N(0, I)</Button>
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
    grid-template-columns: minmax(0, var(--map)) auto;
    justify-content: center;
  }
  .panel {
    min-width: 0;
  }
  header {
    margin-bottom: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  h4 {
    margin: 0;
    font: inherit;
    letter-spacing: 0;
    color: var(--text-2);
    font-variation-settings: normal;
  }
  .decoded {
    display: grid;
    justify-items: center;
    gap: var(--sp-2);
  }
  .z {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
    white-space: nowrap;
  }
  .z b {
    color: var(--text);
    font-weight: 600;
  }
</style>
