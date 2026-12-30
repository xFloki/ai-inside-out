<!--
  The main piece of the lesson: ask for a digit and choose how hard to insist.

  Left: the latent space of the lesson's own VAE. Random codes travel from noise to
  the region of the requested digit; the guidance scale bends the paths. Right: the
  VAE decoder turns twelve of the codes into images at every moment. The scene's
  timeline is the sampling run, computed in the browser when a control changes.

  Data: nets.bin, decoder.bin and latents.json from the lesson's export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    Slider,
    Button,
    Readout,
    Legend,
    Timeline,
    ElementSize,
    isCapturing,
    phase,
  } from '@kit';
  import { loadData, loadTensors, type Tensor } from '@core/data';
  import { fmt } from '@core/format';
  import { lerp } from '@core/math';
  import Plot, { type Painter } from '@lessons/m09_generative_media/_shared/Plot.svelte';
  import DigitImage from '@lessons/m09_generative_media/_shared/DigitImage.svelte';
  import { layersFrom, type Dense } from '@lessons/m09_generative_media/_shared/mlp';
  import {
    DOMAIN,
    LESSON,
    decodeAll,
    gaussianPoints,
    neighborhood,
    netFrom,
    samplePath,
    spread,
    type Latents,
    type ModelKind,
  } from './latent';

  const N = 60; // codes generated together
  const SHOWN = 12; // of which this many are drawn as images
  const DIGITS = Array.from({ length: 10 }, (_, i) => ({ value: i, label: String(i) }));
  const MODELS = [
    { value: 'diffusion', label: 'Diffusion' },
    { value: 'flow', label: 'Flow matching' },
  ] as const;
  const STEP_OPTIONS = [1, 2, 4, 8, 20, 50] as const;

  let nets = $state.raw<Record<string, Tensor> | null>(null);
  let decoder = $state.raw<Dense[] | null>(null);
  let latents = $state.raw<Latents | null>(null);
  let digit = $state<number>(3);
  let scale = $state(2);
  let kind = $state<ModelKind>('diffusion');
  let nSteps = $state<number>(20);
  let seed = $state(1);
  let capturing = $state(false);

  const tl = new Timeline({ duration: 7 });
  const stage = new ElementSize(900, 480);

  onMount(async () => {
    capturing = isCapturing();
    const [n, d, l] = await Promise.all([
      loadTensors(LESSON, 'nets'),
      loadTensors(LESSON, 'decoder'),
      loadData<Latents>(LESSON, 'latents'),
    ]);
    nets = n;
    decoder = layersFrom(d);
    latents = l;
  });

  const path = $derived(
    nets
      ? samplePath(kind, netFrom(nets, kind), gaussianPoints(seed, N), digit, scale, nSteps)
      : null,
  );
  const ready = $derived(path !== null && decoder !== null && latents !== null);
  const progress = $derived(phase(tl.t / tl.duration, 0.06, 0.84) * nSteps);
  const codes = $derived.by(() => {
    if (!path) return null;
    const i = Math.min(nSteps, Math.floor(progress));
    const to = path[Math.min(nSteps, i + 1)];
    return path[i].map((v, k) => lerp(v, to[k], progress - i));
  });
  const images = $derived(decoder && codes ? decodeAll(decoder, codes.slice(0, SHOWN * 2)) : null);
  // Judged on the finished codes, so the numbers describe the settings, not the moment.
  const end = $derived(path ? path[nSteps] : null);
  const ends = $derived(end && latents ? neighborhood(end, latents, digit) : null);
  const hits = $derived(ends?.hits ?? 0);
  const finalSpread = $derived(end ? spread(end) : 0);

  const others = $derived(latents ? split(latents, digit, false) : null);
  const target = $derived(latents ? split(latents, digit, true) : null);
  const realSpread = $derived(target ? spread(target) : 0);
  function split(l: Latents, wanted: number, same: boolean): number[] {
    const out: number[] = [];
    for (let i = 0; i < l.n; i++) {
      if ((l.labels[i] === wanted) === same) out.push(l.z1[i], l.z2[i]);
    }
    return out;
  }

  const wide = $derived(stage.width >= 700);
  const mapSize = $derived(capturing ? 440 : 480);
  const columns = $derived(wide ? 3 : 4);
  const thumb = $derived(wide ? (capturing ? 100 : 108) : Math.floor((stage.width - 3 * 8) / 4));

  function draw(p: Painter) {
    p.grid([-4, -2, 0, 2, 4]);
    const { ctx } = p;
    if (others) p.dots(others, others.length / 2, p.color('vector'), 1.4, 0.22);
    if (target) p.dots(target, target.length / 2, p.color('vector'), 2, 0.95);
    if (path && codes) {
      ctx.strokeStyle = p.color('prob');
      ctx.lineWidth = 1.25;
      ctx.globalAlpha = 0.5;
      const whole = Math.min(nSteps, Math.floor(progress));
      for (let i = 0; i < N; i++) {
        ctx.beginPath();
        ctx.moveTo(p.x(path[0][i * 2]), p.y(path[0][i * 2 + 1]));
        for (let s = 1; s <= whole; s++) {
          ctx.lineTo(p.x(path[s][i * 2]), p.y(path[s][i * 2 + 1]));
        }
        ctx.lineTo(p.x(codes[i * 2]), p.y(codes[i * 2 + 1]));
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = p.token('--surface');
      ctx.fillStyle = p.color('prob');
      for (let i = 0; i < N; i++) {
        ctx.beginPath();
        ctx.arc(p.x(codes[i * 2]), p.y(codes[i * 2 + 1]), 4, 0, 2 * Math.PI);
        ctx.fill();
        ctx.stroke();
      }
    }
    p.axes('z₁', 'z₂');
  }

  const finished = $derived(progress >= nSteps);

  function replay() {
    tl.reset();
    tl.play();
  }

  /** While the guidance slider moves, show the finished picture: that is what it changes. */
  function toEnd() {
    tl.pause();
    tl.seek(tl.duration);
  }

  function reset() {
    digit = 3;
    scale = 2;
    kind = 'diffusion';
    nSteps = 20;
    seed = 1;
    tl.reset();
  }
</script>

<Piece
  id="guided-paths"
  title="Ask for a digit, and choose how hard to insist"
  data="real"
  prompt="Drag `Guidance` from 0 to 8 and compare the images. Then pick another digit."
  source="lessons/m09_generative_media/l04_latent_diffusion/latent_diffusion.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready} autoplay>
    {#snippet children()}
      <div class="panels" class:is-wide={wide} style:--map={`${mapSize}px`} use:stage.observe>
        <section aria-label="The latent space">
          <h4>In the latent space: noise becomes codes</h4>
          <Plot
            domain={DOMAIN}
            {draw}
            maxSize={mapSize}
            label={`${N} codes on their way from noise to the region of the ${digit}s. With guidance ${fmt(scale, 1)}, ${hits} of them end there.`}
          />
        </section>
        <section aria-label="The decoded images">
          <h4>After the decoder: {SHOWN} of the codes as images</h4>
          <div class="images" style:grid-template-columns={`repeat(${columns}, ${thumb}px)`}>
            {#each { length: SHOWN } as _, i (i)}
              <DigitImage
                pixels={images ? images.subarray(i * 784, (i + 1) * 784) : null}
                size={thumb}
                kind="prob"
                label={`Image ${i + 1} of ${SHOWN}, decoded from its code`}
              />
            {/each}
          </div>
        </section>
      </div>
    {/snippet}

    {#snippet caption()}
      {#if !ready}
        Loading the networks…
      {:else if progress === 0}
        {N} random codes. The decoder turns each into some digit, but nobody asked for these.
      {:else if !finished && scale === 0}
        At guidance 0 the difference between the two predictions is multiplied by 0, so the label
        {digit} changes nothing.
      {:else if !finished}
        At every step the network looks at each code twice, with the label {digit} and without it, and
        the difference pulls the codes towards the {digit}s.
      {:else if hits < 0.7 * N && scale < 1}
        With so little guidance the label hardly counts: only {hits} of {N} codes ended among the
        {digit}s.
      {:else if hits < 0.7 * N && ends && ends.missDistance < 0.15}
        Only {hits} of {N} codes count as {digit}s. Most of the others are close to real {digit}s
        too, in a part of the map where other digits, above all {ends.rival}s, are more common.
      {:else if hits < 0.7 * N && scale > 3}
        Only {hits} of {N} codes ended among the {digit}s. Most of the others are outside the {digit}s'
        region.{nSteps < 50 ? ' Strong guidance takes long steps: try more, shorter ones.' : ''}
      {:else if hits < 0.7 * N}
        {hits} of {N} codes ended among the {digit}s. Try {nSteps < 20 ? 'more steps, or ' : ''}a
        different guidance.
      {:else if ends && ends.share < 0.67}
        {hits} of {N} codes count as {digit}s, but in a part of the map shared with other digits,
        above all {ends.rival}s. Some images may look like those.
      {:else if finalSpread < 0.8 * realSpread}
        {hits} of {N} codes ended among the {digit}s, but they fill only part of the region: their
        spread is {fmt(finalSpread)}, against {fmt(realSpread)} for real {digit}s.
      {:else if finalSpread > 1.25 * realSpread}
        {hits} of {N} codes ended among the {digit}s, scattered more widely than real ones: their
        spread is {fmt(finalSpread)}, against {fmt(realSpread)}.
      {:else}
        {hits} of {N} codes ended among the {digit}s, about as varied as real ones.
      {/if}
    {/snippet}

    {#snippet position()}
      step {Math.floor(progress + 1e-6)}/{nSteps}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout
      label={`end among the ${digit}s`}
      value={finished ? `${hits} of ${N}` : '…'}
      kind="prob"
    />
    <Readout label="spread of the ends" value={finished ? fmt(finalSpread) : '…'} />
    <Legend
      items={[
        { kind: 'vector', label: `real codes, the ${digit}s bright`, mark: 'dot' },
        { kind: 'prob', label: 'generated codes and images', mark: 'dot' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Guidance"
      bind:value={scale}
      min={0}
      max={8}
      step={0.5}
      kind="prob"
      width="16rem"
      format={(v) => fmt(v, 1)}
      oninput={toEnd}
    />
    <Segmented label="Digit" bind:value={digit} options={DIGITS} onchange={replay} />
    <Segmented label="Model" bind:value={kind} options={MODELS} onchange={replay} />
    <Segmented label="Steps" bind:value={nSteps} options={STEP_OPTIONS} onchange={replay} />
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
    grid-template-columns: minmax(0, var(--map)) auto;
    justify-content: center;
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
  .images {
    display: grid;
    gap: var(--sp-2);
  }
</style>
