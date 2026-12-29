<!--
  Quantization on GPT-2 small. Left: 64 real weights and the levels they may
  take, quantized live in the browser. Right: what the whole quantized model
  writes and predicts, measured in Python. The scene removes bits step by step.

  Data: weights, matrices and drift from lessons/m05_llms/l06_efficient_inference/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    Readout,
    Legend,
    BarList,
    ElementSize,
    Timeline,
    type BarItem,
  } from '@kit';
  import { loadData, loadTensors, type Tensor } from '@core/data';
  import { fmt, fmtPct, showWhitespace } from '@core/format';
  import { easeInOut, lerp } from '@core/math';
  import {
    LESSON,
    effectiveBits,
    levelsWithin,
    maxAbs,
    roundTrip,
    type Drift,
    type Grid,
    type Matrices,
    type Scheme,
  } from './quant';

  const N_SHOWN = 64; // two blocks of 32
  const ROW = 0;
  const VOCABULARY = 50257;
  // 32 is the original; 16 bits changes nothing visible, so the scene skips it.
  const BITS = [32, 8, 6, 5, 4, 3, 2];

  let tensors = $state.raw<Record<string, Tensor> | null>(null);
  let facts = $state.raw<Matrices | null>(null);
  let drift = $state.raw<Drift | null>(null);
  let scheme = $state<Scheme>('mixed');
  let matrixKey = $state('mlp_5');
  let promptId = $state('count');

  const tl = new Timeline({ duration: 7, steps: BITS.map((b) => `${b} bits`) });

  onMount(async () => {
    [tensors, facts, drift] = await Promise.all([
      loadTensors(LESSON, 'weights'),
      loadData<Matrices>(LESSON, 'matrices'),
      loadData<Drift>(LESSON, 'drift'),
    ]);
  });

  function reset() {
    scheme = 'mixed';
    matrixKey = 'mlp_5';
    promptId = 'count';
    tl.reset();
  }

  const step = $derived(tl.step);
  const bits = $derived(BITS[step]);
  // Each step rests on its finished picture, then moves to the next one.
  const move = $derived(
    step === BITS.length - 1 ? 0 : easeInOut(Math.max(0, (tl.stepT - 0.55) / 0.45)),
  );

  // ── Left: the weights ──
  const matrix = $derived(facts?.matrices.find((m) => m.key === matrixKey));
  const row = $derived(
    tensors
      ? tensors[matrixKey].data.slice(
          ROW * tensors[matrixKey].shape[1],
          (ROW + 1) * tensors[matrixKey].shape[1],
        )
      : null,
  );
  const shown = $derived(row ? Array.from(row.slice(0, N_SHOWN)) : []);
  const range = $derived(maxAbs(shown) * 1.12 || 1);

  function pictureAt(index: number): { restored: number[]; grids: Grid[] } {
    const b = BITS[Math.min(index, BITS.length - 1)];
    if (!row || !matrix || b === 32) return { restored: shown, grids: [] };
    const used = effectiveBits(b, scheme, matrix.is_embedding, facts!.embedding_bits);
    return roundTrip(row, N_SHOWN, used, scheme, matrix.max_abs);
  }
  const now = $derived(pictureAt(step));
  const next = $derived(pictureAt(step + 1));
  const values = $derived(now.restored.map((v, i) => lerp(v, next.restored[i], move)));

  const H = 290;
  const box = new ElementSize(560, H);
  const PAD = { left: 44, right: 8, top: 10, bottom: 10 };
  const x = (i: number) =>
    PAD.left + 4 + ((box.width - PAD.left - PAD.right - 8) * i) / (N_SHOWN - 1);
  const y = (w: number) => PAD.top + ((range - w) / (2 * range)) * (H - PAD.top - PAD.bottom);
  /** Levels closer together than this many pixels are drawn as an even wash. */
  const MIN_GAP = 3;
  const gapPx = (g: Grid) => y(0) - y(g.scale);
  const edge = (i: number) =>
    i === 0 ? PAD.left : i >= N_SHOWN ? box.width - PAD.right : (x(i - 1) + x(i)) / 2;

  const usedBits = $derived(
    matrix && facts && bits !== 32
      ? effectiveBits(bits, scheme, matrix.is_embedding, facts.embedding_bits)
      : bits,
  );
  const scaleNote = $derived.by(() => {
    if (bits === 32) return 'original weights, 32-bit floats';
    const count = `${2 ** usedBits - 1} levels`;
    if (scheme === 'tensor') return `${count}, one scale for all`;
    if (scheme === 'row') return `${count}, one scale per row`;
    return `${count}, one scale per block of 32`;
  });

  // ── Right: the whole model ──
  const setting = $derived(
    drift && (bits === 32 ? drift.original : drift.settings[scheme][drift.bits.indexOf(bits)]),
  );
  const prompt = $derived(drift?.prompts.find((p) => p.id === promptId));
  const outputAt = $derived((index: number) => {
    const b = BITS[Math.min(index, BITS.length - 1)];
    if (!prompt || !drift) return null;
    if (b === 32) {
      return {
        probs: prompt.original.probs,
        continuation: prompt.original.continuation,
        top_token: prompt.top_tokens[0],
        top_prob: prompt.original.probs[0],
      };
    }
    return prompt.quantized[scheme][drift.bits.indexOf(b)];
  });
  const output = $derived(outputAt(step));
  const bars = $derived.by<BarItem[]>(() => {
    const after = outputAt(step + 1);
    if (!prompt || !output || !after) return [];
    return prompt.top_tokens.map((token, i) => ({
      label: token,
      value: lerp(output.probs[i], after.probs[i], move),
    }));
  });
  const barMax = $derived(prompt ? Math.min(1, Math.max(0.2, prompt.original.probs[0] * 1.15)) : 1);
  const surprise = $derived(output && prompt && !prompt.top_tokens.includes(output.top_token));

  const PROMPT_NAMES: Record<string, string> = {
    count: 'counting',
    story: 'story',
    hot: 'opposites',
    paris: 'landmark',
  };
  const MATRIX_NAMES: Record<string, string> = {
    attn_0: 'attention',
    mlp_5: 'MLP',
    wte: 'embeddings',
  };
  const ppl = (v: number) =>
    v >= VOCABULARY ? '> 50,257' : v >= 1000 ? Math.round(v).toLocaleString('en-US') : fmt(v, 1);
</script>

{#snippet levels(grids: Grid[], opacity: number)}
  {@const lines = grids.every((g) => gapPx(g) >= MIN_GAP)}
  <g {opacity}>
    {#each grids as g (g.from)}
      {#if lines}
        {#each levelsWithin(g, range) as level (level)}
          <line
            class="level"
            x1={edge(g.from) + 1}
            x2={edge(g.to) - 1}
            y1={y(level)}
            y2={y(level)}
          />
        {/each}
      {:else}
        <rect
          class="wash"
          x={edge(g.from) + 1}
          width={edge(g.to) - edge(g.from) - 2}
          y={PAD.top}
          height={H - PAD.top - PAD.bottom}
        />
      {/if}
    {/each}
  </g>
{/snippet}

<Piece
  id="quantization-lab"
  title="GPT-2 with fewer and fewer bits"
  data="real"
  prompt="Press play to remove bits. Then choose “one scale” and find the bit count where the counting breaks."
  source="lessons/m05_llms/l06_efficient_inference/export.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={tensors !== null && facts !== null && drift !== null}>
    {#snippet children()}
      {#if row && matrix && prompt && output && drift}
        <div class="panels">
          <section class="panel" aria-label="Real weights and their levels">
            <header>
              <h4>64 real weights, {MATRIX_NAMES[matrixKey]}</h4>
              <p class="note">{scaleNote}</p>
            </header>
            <div use:box.observe>
              <svg
                width={box.width}
                height={H}
                role="img"
                aria-label={`64 weights of GPT-2 stored with ${usedBits} bits each. ${scaleNote}.`}
              >
                {@render levels(now.grids, 1 - move)}
                {#if move > 0}{@render levels(next.grids, move)}{/if}
                {#each [range / 1.12, 0, -range / 1.12] as tick (tick)}
                  <text class="tick" x={PAD.left - 6} y={y(tick) + 4} text-anchor="end">
                    {fmt(tick, 2)}
                  </text>
                {/each}
                {#each shown as w, i (i)}
                  <line class="error" x1={x(i)} x2={x(i)} y1={y(w)} y2={y(values[i])} />
                  <circle class="original" cx={x(i)} cy={y(w)} r="2.5" />
                  <circle class="stored" cx={x(i)} cy={y(values[i])} r="3.5" />
                {/each}
              </svg>
            </div>
            <Legend
              items={[
                { kind: 'param', label: 'stored weight', mark: 'dot' },
                {
                  kind: 'neutral',
                  label: 'ring and stem: original weight, rounding error',
                  mark: 'line',
                },
              ]}
            />
          </section>

          <section class="panel" aria-label="What the quantized model writes">
            <header>
              <h4>The whole model at this setting</h4>
              <p class="note">always the most likely token</p>
            </header>
            <p class="text">
              <span class="given">{prompt.text}</span><span class="written">
                {output.continuation.replaceAll('\n', '⏎')}
              </span>
            </p>
            <h4 class="sub">Probability of the next token</h4>
            <BarList
              label="Probability of the original model's six most likely next tokens"
              items={bars}
              max={barMax}
              compare={prompt.original.probs}
              compareLabel="original model"
              format={(v) => fmtPct(v, 1)}
              showWhitespace
              labelWidth="6.5rem"
            />
            <p class="note top" class:is-new={surprise}>
              {#if surprise}
                its top choice now: “{showWhitespace(output.top_token)}” at {fmtPct(
                  output.top_prob,
                  1,
                )}
              {:else}
                outlines: the original model
              {/if}
            </p>
          </section>
        </div>
      {:else}
        <p class="loading">Loading GPT-2's weights…</p>
      {/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if setting}
      <Readout label="bits per code" value={`${bits}`} large />
      <Readout
        label="model file"
        hint={bits === 32
          ? 'original'
          : `${fmtPct(setting.size_mb / drift!.original.size_mb, 0)} of the original`}
        value={`${fmt(setting.size_mb, 0)} MB`}
        kind="param"
        large
      />
      <Readout
        label="perplexity"
        hint={`${drift!.n_eval_tokens} tokens, lower is better`}
        value={ppl(setting.perplexity)}
      />
      <Readout
        label="same top token as the original"
        value={fmtPct(setting.top1_agreement, 0)}
        kind="prob"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Bits per weight"
      value={bits}
      options={BITS.map((b) => ({ value: b, label: `${b}` }))}
      onchange={(b) => {
        tl.pause();
        tl.goToStep(BITS.indexOf(b));
      }}
    />
    <Segmented
      label="Scale shared by"
      bind:value={scheme}
      options={[
        { value: 'tensor', label: 'one scale' },
        { value: 'row', label: 'row' },
        { value: 'block', label: 'block' },
        { value: 'mixed', label: 'block, 8-bit embeddings' },
      ]}
    />
    <Segmented
      label="Prompt"
      bind:value={promptId}
      options={['count', 'story', 'hot', 'paris'].map((id) => ({
        value: id,
        label: PROMPT_NAMES[id],
      }))}
    />
    <Segmented
      label="Weights shown"
      bind:value={matrixKey}
      options={['mlp_5', 'attn_0', 'wte'].map((k) => ({ value: k, label: MATRIX_NAMES[k] }))}
    />
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
    gap: var(--sp-4) var(--sp-6);
  }
  .panel {
    min-width: 0;
  }
  header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: baseline;
    gap: 0 var(--sp-3);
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
  .sub {
    margin: var(--sp-3) 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .note {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .top {
    margin-top: var(--sp-2);
  }
  .top.is-new {
    color: var(--text);
  }
  svg {
    display: block;
  }
  .tick {
    font-family: var(--font-mono);
    font-size: 11px;
    fill: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .level {
    stroke: var(--grid-strong);
  }
  .wash {
    fill: var(--grid);
  }
  .error {
    stroke: var(--c-neutral);
    stroke-width: 1;
  }
  .original {
    fill: var(--surface);
    stroke: var(--c-neutral);
  }
  .stored {
    fill: var(--c-param);
    stroke: var(--surface);
    stroke-width: 1;
  }
  .text {
    margin: 0;
    /* Three lines, so the panel does not jump when the text changes. */
    min-height: 4.8em;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.6;
    overflow-wrap: anywhere;
  }
  .given {
    color: var(--text-3);
  }
  .written {
    color: var(--text);
    background: color-mix(in oklab, var(--c-token) 20%, transparent);
    border-radius: var(--r-chip);
  }
  .loading {
    margin: 0;
    min-height: 320px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
