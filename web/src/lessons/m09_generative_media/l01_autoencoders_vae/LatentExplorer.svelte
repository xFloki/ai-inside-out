<!--
  The star piece of the lesson: walk through a latent space and watch the decoder work.

  Left: where 2,000 test digits land in the two-number latent space (each drawn as
  its label). Right: the image the decoder produces for the probe's two numbers,
  computed in the browser on every move. The scene's timeline is a tour from the
  average code of one digit to the next; dragging the probe leaves the tour.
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
    manual ?? (space ? tourPoint(space.class_centers, tl.step, tl.atEnd ? 1 : tl.stepT) : [0, 0]),
  );
  const pixels = $derived(decoder ? decode(decoder, probe[0], probe[1]) : null);
  const around = $derived(space && latents ? neighbors(space, latents.labels, probe) : null);
  // "Empty" means: no test digit was encoded within 2% of the view's width.
  const inGap = $derived(around !== null && around.nearest > 0.02 * (domain[1] - domain[0]));
  const resting = $derived(!manual && !tl.atEnd && tl.stepT <= 0.2);

  function draw(p: Painter) {
    p.grid(ticks);
    const { ctx } = p;
    if (space && latents) {
      ctx.font = `10px ${p.token('--font-mono')}`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = p.color('vector');
      ctx.globalAlpha = 0.5;
      for (let i = 0; i < latents.n; i++) {
        ctx.fillText(String(latents.labels[i]), p.x(space.z1[i]), p.y(space.z2[i]));
      }
      ctx.globalAlpha = 1;
    }
    if (showPrior) {
      // Where z ~ N(0, I) falls: 1, 2 and 3 standard deviations around the origin.
      ctx.strokeStyle = p.token('--text-2');
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 4]);
      for (const radius of [1, 2, 3]) {
        ctx.beginPath();
        ctx.arc(p.x(0), p.y(0), p.x(radius) - p.x(0), 0, 2 * Math.PI);
        ctx.stroke();
      }
      ctx.setLineDash([]);
    }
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
      <div class="panels" class:is-wide={wide} use:stage.observe>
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
            label={`Latent space of the ${model === 'vae' ? 'VAE' : 'plain autoencoder'}: 2,000 test digits drawn at their codes. The probe is at z1 ${fmt(probe[0])}, z2 ${fmt(probe[1])}. Drag or use the arrow keys to move it.`}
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
                ? `The image decoded from the probe. The nearest codes are mostly ${around.label}s.`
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
        No test digit was encoded near this point. The decoder still draws something, but it was
        never trained on codes from here.
      {:else if manual}
        The nearest codes belong mostly to {around?.label}s ({around?.votes} of {around?.k}). The
        decoder turned these two numbers into 784 pixels just now, in your browser.
      {:else if resting}
        The probe sits on the average code of the {fromDigit}s. This image was never in the data:
        the decoder drew it from two numbers.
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
        { kind: 'vector', label: 'codes of test digits, drawn as their label' },
        { kind: 'prob', label: 'probe and decoded image', mark: 'dot' },
        ...(showPrior
          ? [{ kind: 'neutral' as const, label: 'N(0, I): 1, 2, 3 std', mark: 'dash' as const }]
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
    grid-template-columns: minmax(0, 30rem) auto;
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
