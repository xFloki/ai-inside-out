<!--
  PoolingPipeline: one sentence on its way to becoming one vector. Tokens, the vector the
  transformer returns for each token, their average (padding left out), the same vector
  scaled to length 1, and finally two sentences compared. The numbers are the first 12 of
  384 from the real all-MiniLM-L6-v2 run in export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Step, Segmented, Readout, Legend, Timeline, phase, signMix } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { clamp } from '@core/math';
  import { LESSON, type PipelineFile } from './data';

  const STEPS = ['Tokens', 'Token vectors', 'Average', 'Length 1', 'Compare'];
  /** Values at the strong end of the color scale, before and after normalizing. */
  const RAW_SCALE = 1.2;
  const UNIT_SCALE = 0.2;
  const PRODUCT_SCALE = 0.02;

  let file = $state<PipelineFile | null>(null);
  let failed = $state('');
  let which = $state(0);
  const tl = new Timeline({ duration: 15, steps: STEPS });

  onMount(() => {
    loadData<PipelineFile>(LESSON, 'pipeline')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const sentence = $derived(file?.sentences[which] ?? null);
  const real = $derived(sentence ? sentence.mask.reduce((n, m) => n + m, 0) : 0);
  const step = $derived(tl.step);
  const t = $derived(tl.stepT);

  const raw = (v: number) => signMix(clamp(v / RAW_SCALE, -1, 1));
  const unit = (v: number) => signMix(clamp(v / UNIT_SCALE, -1, 1));
  const product = (v: number) => signMix(clamp(v / PRODUCT_SCALE, -1, 1));
  const products = $derived(
    file
      ? file.sentences[0].unit.map((v, d) => v * (file as PipelineFile).sentences[1].unit[d])
      : [],
  );

  /**
   * Each step's result is drawn at the end of the step before it, so that a reader who steps
   * with the buttons lands on a finished picture that matches the caption.
   */
  const inkOf = (due: number) => (step >= due ? 1 : step === due - 1 ? phase(t, 0.55, 0.95) : 0);
  function rowInk(r: number, rows: number, isPad: boolean): number {
    if (step === 0) return phase(t, 0.3 + (r / rows) * 0.45, 0.5 + (r / rows) * 0.45);
    return isPad ? 1 - 0.8 * inkOf(2) : 1;
  }
  const pooledInk = $derived(inkOf(2));
  const unitInk = $derived(inkOf(3));

  function reset() {
    which = 0;
    tl.reset();
  }
</script>

{#snippet cells(values: number[], color: (v: number) => string, ink: number)}
  <span class="cells">
    {#each values as v, d (d)}
      <i
        style:background={`color-mix(in oklab, ${color(v)} ${ink * 100}%, var(--surface))`}
        title={fmt(v, 2)}
      ></i>
    {/each}
    <span class="more">…</span>
  </span>
{/snippet}

<Piece
  id="pooling-pipeline"
  title="From a sentence to one vector"
  data="real"
  prompt="Choose “Cats nap.” and step to the average. What happens to the padding? Then step on to compare the two sentences."
  source="lessons/m03_text_to_numbers/l03_sentence_embeddings/embed.py"
  onreset={reset}
  grid={false}
>
  <Scene timeline={tl} ready={file !== null}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !file || !sentence}
        <p class="status">Loading…</p>
      {:else if step < 4}
        <div
          class="table"
          role="img"
          aria-label={`The sentence “${sentence.text}” as ${sentence.tokens.length} tokens, each with a vector, then their average and the same vector with length 1.`}
        >
          <div class="row head">
            <span class="name">token</span>
            <span class="cells-head">
              the first {file.shown_dims} of {file.dim} numbers, full color at ±{RAW_SCALE}
            </span>
          </div>
          {#each sentence.tokens as token, r (r)}
            {@const isPad = sentence.mask[r] === 0}
            <div class="row" class:is-pad={isPad && step >= 2}>
              <span class="name">
                <span class="chip" class:is-special={token.startsWith('[')}>{token}</span>
              </span>
              {@render cells(
                sentence.token_vectors[r],
                raw,
                rowInk(r, sentence.tokens.length, isPad),
              )}
            </div>
          {/each}
          <div class="row sum">
            <span class="name">average of {real} rows</span>
            {@render cells(sentence.pooled, raw, pooledInk)}
          </div>
          <div class="row sum">
            <span class="name">÷ {fmt(sentence.norm, 2)}, so length 1</span>
            {@render cells(sentence.unit, unit, unitInk)}
          </div>
        </div>
      {:else}
        <div
          class="table"
          role="img"
          aria-label={`The two sentence vectors side by side. Their cosine similarity is ${fmt(file.cosine, 2)}.`}
        >
          <div class="row head">
            <span class="name">sentence</span>
            <span class="cells-head">
              the first {file.shown_dims} of {file.dim} numbers, full color at ±{UNIT_SCALE}
            </span>
          </div>
          {#each file.sentences as s (s.text)}
            <div class="row stacked">
              <span class="name wide">{s.text}</span>
              {@render cells(s.unit, unit, 1)}
            </div>
          {/each}
          <div class="row sum stacked">
            <span class="name">entry times entry, full color at ±{PRODUCT_SCALE}</span>
            {@render cells(products, product, 1)}
          </div>
          <p class="compare">
            add up all {file.dim} products:
            <strong>{fmt(file.cosine, 2)}</strong>
          </p>
        </div>
      {/if}
    {/snippet}
    {#snippet caption()}
      <Step at={0}>
        The tokenizer cuts the sentence into tokens and adds two markers, <code>[CLS]</code> at the
        start and <code>[SEP]</code> at the end. Shorter sentences in a batch are filled up with
        <code>[PAD]</code>.
      </Step>
      <Step at={1}>
        The transformer returns one vector of 384 numbers per token. Each vector already depends on
        the whole sentence, not only on its own token.
      </Step>
      <Step at={2}>
        Mean pooling: average the rows, column by column. Padding rows are left out, or short
        sentences would be dragged toward the padding.
      </Step>
      <Step at={3}>
        Divide by the vector's length so that it becomes 1. The numbers shrink, the pattern stays
        (this row reaches full color at ±{UNIT_SCALE}). A dot product of two such vectors is their
        cosine similarity.
      </Step>
      <Step at={4}>
        Two sentences, two vectors, one number. “The cat sleeps on the sofa.” and “Cats nap.” share
        no word, yet they score 0.51.
      </Step>
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if file && step === 4}
      <Readout
        label="cosine similarity"
        value={fmt(file.cosine, 2)}
        kind="vector"
        hint="of the two sentences"
      />
    {:else if file && sentence}
      <Readout label="tokens" value={String(real)} kind="token" hint="without padding" />
      <Readout label="numbers per token" value={String(file.dim)} kind="vector" />
      <Readout label="length before scaling" value={fmt(sentence.norm, 2)} />
    {/if}
    <Legend
      items={[
        { kind: 'neg', label: 'negative' },
        { kind: 'pos', label: 'positive' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    {#if file}
      <Segmented
        label="Sentence"
        options={file.sentences.map((s, i) => ({ value: i, label: s.text }))}
        bind:value={which}
        disabled={step === 4}
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .table {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-height: 23.5rem;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .row {
    display: grid;
    grid-template-columns: minmax(6.5rem, 11rem) minmax(0, 1fr);
    align-items: center;
    gap: var(--sp-3);
    min-height: 1.6rem;
  }
  .row.head {
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .row.sum {
    margin-top: var(--sp-2);
    padding-top: var(--sp-2);
    border-top: 1px solid var(--line);
  }
  .row.is-pad .chip {
    opacity: 0.35;
  }
  .name {
    min-width: 0;
    color: var(--text-2);
    font-size: var(--fs-00);
  }
  .name.wide {
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .chip {
    display: inline-block;
    padding: 0.12rem 0.4rem;
    border: 1px solid color-mix(in oklab, var(--c-token) 60%, var(--surface));
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--c-token) 12%, var(--surface));
    color: var(--text);
    font-size: var(--fs-0);
  }
  .chip.is-special {
    border-style: dashed;
    color: var(--text-2);
  }
  .cells {
    display: flex;
    align-items: center;
    gap: 2px;
    min-width: 0;
  }
  .cells i {
    flex: 1 1 0;
    height: 1.35rem;
    border-radius: 2px;
    outline: 1px solid var(--grid);
    outline-offset: -1px;
  }
  .more {
    padding-left: var(--sp-1);
    color: var(--text-3);
  }
  .compare {
    margin: var(--sp-4) 0 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .compare strong {
    margin-left: var(--sp-2);
    font-size: var(--fs-4);
    color: var(--c-vector);
  }
  code {
    padding: 0.05rem 0.3rem;
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
    color: var(--text);
    font-size: 0.92em;
  }
  @media (max-width: 30rem) {
    .table {
      min-height: 26.5rem;
    }
    .row {
      grid-template-columns: 5.2rem minmax(0, 1fr);
      gap: var(--sp-2);
    }
    .row.stacked {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
