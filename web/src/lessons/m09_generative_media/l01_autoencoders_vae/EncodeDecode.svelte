<!--
  Encode, then decode: one test digit goes through both models.

  Pick a digit. Its 784 pixels become two numbers (the plain autoencoder's code,
  or the VAE's mu and sigma plus a noise sample), and each decoder rebuilds an
  image from its two numbers, in the browser. "New noise" draws another eps for
  the VAE, which shows how little the image moves inside one sigma.

  Data: examples.json and both decoders from the lesson's export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Button, Readout, Legend, ElementSize } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmt, fmtSigned } from '@core/format';
  import { createRng, randn } from '@core/rng';
  import DigitImage from '@lessons/m09_generative_media/_shared/DigitImage.svelte';
  import type { Dense } from '@lessons/m09_generative_media/_shared/mlp';
  import { LESSON, decode, decoderFrom, klPerDim, reconstructionLoss, reparameterize } from './vae';

  interface Example {
    label: number;
    pixels: number[];
    ae: { z: number[]; recon: number };
    vae: { mu: number[]; sigma: number[]; kl: number; recon: number };
  }
  interface Examples {
    digits: Example[];
    worked: { label: number; eps: number[] };
  }

  let examples = $state<Examples | null>(null);
  let decoders = $state<{ ae: Dense[]; vae: Dense[] } | null>(null);
  let selected = $state(7);
  let eps = $state<number[]>([1, -0.5]);
  let draws = 0;
  const stage = new ElementSize(900, 300);

  onMount(async () => {
    const [data, ae, vae] = await Promise.all([
      loadData<Examples>(LESSON, 'examples'),
      loadTensors(LESSON, 'decoder_ae'),
      loadTensors(LESSON, 'decoder_vae'),
    ]);
    examples = data;
    selected = data.worked.label;
    eps = [...data.worked.eps];
    decoders = { ae: decoderFrom(ae), vae: decoderFrom(vae) };
  });

  const example = $derived(examples?.digits[selected] ?? null);
  const input = $derived(example ? example.pixels.map((v) => v / 255) : null);
  const z = $derived(example ? reparameterize(example.vae.mu, example.vae.sigma, eps) : [0, 0]);
  const kl = $derived(example ? klPerDim(example.vae.mu, example.vae.sigma) : [0, 0]);
  const aeImage = $derived(
    example && decoders ? decode(decoders.ae, example.ae.z[0], example.ae.z[1]) : null,
  );
  const vaeImage = $derived(example && decoders ? decode(decoders.vae, z[0], z[1]) : null);
  const aeLoss = $derived(aeImage && input ? reconstructionLoss(aeImage, input) : null);
  const vaeLoss = $derived(vaeImage && input ? reconstructionLoss(vaeImage, input) : null);

  // Three images and the codes in one row when there is room, else images as large as two fit.
  const wide = $derived(stage.width >= 760);
  const imageSize = $derived(
    Math.round(
      wide ? Math.min(210, (stage.width - 330) / 3) : Math.min(210, (stage.width - 16) / 2),
    ),
  );

  const pair = (v: readonly number[], digits = 2) =>
    `(${fmtSigned(v[0], digits)}, ${fmtSigned(v[1], digits)})`;

  function newNoise() {
    draws += 1;
    const rng = createRng(500 + draws);
    eps = [randn(rng), randn(rng)];
  }

  function reset() {
    if (!examples) return;
    selected = examples.worked.label;
    eps = [...examples.worked.eps];
    draws = 0;
  }
</script>

<Piece
  id="encode-decode"
  title="784 numbers, squeezed to 2, and back"
  data="real"
  prompt="Pick a digit and compare the two rebuilt images with the input. Then press New noise a few times and watch the VAE's z."
  source="lessons/m09_generative_media/l01_autoencoders_vae/export.py"
  grid={false}
  onreset={reset}
>
  <div class="picker" role="group" aria-label="Choose a test digit">
    {#each { length: 10 } as _, digit (digit)}
      <button
        type="button"
        class:is-selected={digit === selected}
        aria-pressed={digit === selected}
        onclick={() => (selected = digit)}
      >
        {digit}
      </button>
    {/each}
  </div>

  <div class="flow" class:is-wide={wide} use:stage.observe>
    <section>
      <h4>Input: 784 pixels</h4>
      <DigitImage
        pixels={input}
        kind="token"
        size={imageSize}
        label={`A handwritten ${selected} from the MNIST test set`}
      />
    </section>

    <section class="codes">
      <h4><span class="swatch" aria-hidden="true"></span>Code: 2 numbers</h4>
      {#if example}
        <dl>
          <dt>Plain autoencoder</dt>
          <dd>z = <b>{pair(example.ae.z)}</b></dd>
          <dt>VAE</dt>
          <dd>μ = <b>{pair(example.vae.mu)}</b></dd>
          <dd>σ = <b>({fmt(example.vae.sigma[0], 3)}, {fmt(example.vae.sigma[1], 3)})</b></dd>
          <dd>ε = {pair(eps)}</dd>
          <dd>z = μ + σ·ε = <b>{pair(z, 3)}</b></dd>
        </dl>
      {:else}
        <p class="loading">Loading…</p>
      {/if}
    </section>

    <section>
      <h4>Rebuilt from the code</h4>
      <div class="outputs">
        <figure>
          <DigitImage
            pixels={aeImage}
            kind="prob"
            size={imageSize}
            label={`The plain autoencoder's reconstruction of the ${selected}`}
          />
          <figcaption>autoencoder</figcaption>
        </figure>
        <figure>
          <DigitImage
            pixels={vaeImage}
            kind="prob"
            size={imageSize}
            label={`The VAE's reconstruction of the ${selected}`}
          />
          <figcaption>VAE</figcaption>
        </figure>
      </div>
    </section>
  </div>

  {#snippet readout()}
    <Readout
      label="KL"
      hint="dim 1 + dim 2"
      value={`${fmt(kl[0])} + ${fmt(kl[1])} = ${fmt(kl[0] + kl[1])}`}
      kind="grad"
    />
    <Readout
      label="reconstruction loss"
      hint="autoencoder"
      value={aeLoss === null ? '…' : fmt(aeLoss, 1)}
      kind="grad"
    />
    <Readout
      label="reconstruction loss"
      hint="VAE, at this z"
      value={vaeLoss === null ? '…' : fmt(vaeLoss, 1)}
      kind="grad"
    />
    <Legend
      items={[
        { kind: 'token', label: 'input image' },
        { kind: 'vector', label: 'code' },
        { kind: 'prob', label: 'decoder output' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Button variant="quiet" onclick={newNoise}>New noise ε</Button>
  {/snippet}
</Piece>

<style>
  .picker {
    display: grid;
    grid-template-columns: repeat(10, minmax(0, 1fr));
    max-width: 26rem;
    gap: var(--sp-1);
    margin-bottom: var(--sp-4);
  }
  .picker button {
    min-width: 0;
    padding: var(--sp-2) 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
    background: var(--surface-raised);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    cursor: pointer;
  }
  .picker button.is-selected {
    color: var(--text);
    border-color: var(--text);
  }
  .picker button:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .flow {
    display: grid;
    gap: var(--sp-5) var(--sp-6);
    align-items: start;
  }
  .flow.is-wide {
    grid-template-columns: auto auto auto;
    justify-content: space-between;
  }
  .flow.is-wide .codes {
    align-self: center;
  }
  .flow.is-wide dl {
    font-size: var(--fs-1);
  }
  .swatch {
    display: inline-block;
    width: 0.7em;
    height: 0.7em;
    margin-right: 0.5em;
    border-radius: 2px;
    background: var(--c-vector);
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
  dl {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  dt {
    margin-top: var(--sp-2);
    color: var(--text-3);
  }
  dt:first-child {
    margin-top: 0;
  }
  dd {
    margin: 0;
    white-space: nowrap;
  }
  dd b {
    color: var(--text);
    font-weight: 600;
  }
  .outputs {
    display: flex;
    gap: var(--sp-4);
  }
  figure {
    margin: 0;
  }
  figcaption {
    margin-top: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .loading {
    margin: 0;
    color: var(--text-3);
  }
</style>
