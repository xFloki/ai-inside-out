<!--
  ResidualRiver: the residual stream of GPT-2 small above one token, drawn as a river.
  Every block pours two tributaries into it (what attention adds, what the MLP adds), and
  below the river you see what the model would predict if it stopped at that depth.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Slider, Segmented, Readout, ElementSize, captureTarget } from '@kit';
  import { SteppingTimeline } from '@lessons/m04_transformer/_shared/stepping.svelte';
  import { loadData } from '@core/data';
  import { fmt, fmtPct, showWhitespace } from '@core/format';
  import { clamp, easeOut, lerp } from '@core/math';
  import { LESSON, at, column, depthName, longest, thickness, type StreamFile } from './stream';

  const ID = 'residual-river';
  const NAMES: Record<string, string> = {
    mary: 'Mary',
    count: 'Counting',
    keys: 'Keys',
    obama: 'Obama',
  };
  const STEP_SECONDS = 0.8;
  const TRIBUTARY = 44;

  let file = $state<StreamFile | null>(null);
  let failed = $state('');
  let sentenceId = $state('mary');
  let picked = $state<number | null>(null);
  let capturing = $state(false);
  const tl = new SteppingTimeline({ duration: 13 * STEP_SECONDS, steps: 13 });
  const box = new ElementSize(720, 300);

  onMount(() => {
    capturing = captureTarget() === ID;
    loadData<StreamFile>(LESSON, 'stream')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const sentence = $derived(file?.sentences.find((s) => s.id === sentenceId) ?? null);
  const token = $derived(sentence ? (picked ?? sentence.tokens.length - 1) : 0);
  const nLayer = $derived(file?.n_layer ?? 12);
  const animating = $derived(tl.playing || capturing);
  /** How far the water has come, in blocks. Paused, it sits exactly on the chosen depth. */
  const front = $derived(
    !animating || tl.step === 0 ? tl.step : tl.step - 1 + easeOut(clamp(tl.stepT / 0.7, 0, 1)),
  );
  /** The last block the water has reached: guesses and readouts wait for it. */
  const depth = $derived(Math.floor(front + 0.02));

  const stream = $derived(sentence ? column(sentence.stream_norm, token) : []);
  const attn = $derived(sentence ? column(sentence.attn_norm, token) : []);
  const mlp = $derived(sentence ? column(sentence.mlp_norm, token) : []);
  const answerProb = $derived(sentence ? column(sentence.answer_prob, token) : []);
  const max = $derived(sentence ? longest(sentence) : 1);

  // Layout in real pixels, so that labels stay readable on a phone.
  const width = $derived(Math.max(280, box.width));
  const inset = $derived(width < 480 ? 12 : 26);
  const gap = $derived((width - 2 * inset) / nLayer);
  const tMax = $derived(clamp(gap * 1.05, 26, 58));
  const y0 = $derived(18 + TRIBUTARY + tMax / 2);
  const riverBottom = $derived(y0 + tMax / 2 + TRIBUTARY);
  const chartTop = $derived(riverBottom + 50);
  const chartHeight = 64;
  const height = $derived(chartTop + chartHeight + 6);
  const x = (d: number) => inset + d * gap;
  const half = (d: number) => thickness(at(stream, d), max, tMax) / 2;
  const py = (p: number) => chartTop + (1 - p) * chartHeight;

  const river = $derived.by(() => {
    if (!stream.length) return '';
    const top: string[] = [];
    const bottom: string[] = [];
    for (let d = 0; d <= nLayer; d++) {
      top.push(`${x(d).toFixed(1)},${(y0 - half(d)).toFixed(1)}`);
      bottom.unshift(`${x(d).toFixed(1)},${(y0 + half(d)).toFixed(1)}`);
    }
    return `M${top.join('L')}L${bottom.join('L')}Z`;
  });

  function tributary(block: number, kind: 'attn' | 'mlp'): { d: string; w: number; at: number } {
    const where = block + (kind === 'attn' ? 0.36 : 0.74);
    const xe = x(where);
    const xs = xe - gap * 0.26;
    const sign = kind === 'attn' ? -1 : 1;
    const ys = y0 + sign * (tMax / 2 + TRIBUTARY);
    const ye = y0 + sign * Math.max(1, half(where) - 1);
    const ym = (ys + ye) / 2;
    const w = thickness((kind === 'attn' ? attn : mlp)[block], max, tMax);
    return {
      d: `M${xs.toFixed(1)},${ys.toFixed(1)}C${xs.toFixed(1)},${ym.toFixed(1)} ${xe.toFixed(1)},${ym.toFixed(1)} ${xe.toFixed(1)},${ye.toFixed(1)}`,
      w: Math.max(1.5, w),
      at: where,
    };
  }

  const probLine = $derived(
    answerProb.map((p, d) => `${d ? 'L' : 'M'}${x(d).toFixed(1)},${py(p).toFixed(1)}`).join(''),
  );
  const guesses = $derived(
    sentence
      ? sentence.top_tokens[depth][token].map((t, i) => ({
          token: t,
          prob: sentence.top_probs[depth][token][i],
        }))
      : [],
  );
  const answer = $derived(sentence ? sentence.answer[token] : '');
  const show = (t: string) => (t === '\n' ? '⏎' : showWhitespace(t));
  // One decimal where rounding would hide the story: 99.8% is not 100%, 0.4% is not 0%.
  const pct = (p: number) => fmtPct(p, p < 0.1 || (p > 0.99 && p < 0.9995) ? 1 : 0);
  const len = (v: number) => fmt(v, v < 10 ? 1 : 0);
  // What a reader should know about a sentence that the numbers do not say.
  const REMARKS: Record<string, string> = {
    obama: 'GPT-2 small gets this one wrong. Obama was born in Hawaii.',
  };
  const labelEvery = $derived(gap < 30 ? 2 : 1);

  function goTo(d: number) {
    tl.pause();
    tl.goToStep(clamp(Math.round(d), 0, nLayer));
  }
  function pickSentence(id: string) {
    sentenceId = id;
    picked = null;
  }
  function reset() {
    sentenceId = 'mary';
    picked = null;
    tl.reset();
  }
</script>

<Piece
  id={ID}
  title="The residual stream, block by block"
  data="real"
  prompt="Press play and watch the guesses under the river. After which block does “Mary” become the top guess?"
  source="lessons/m04_transformer/l04_transformer_block/gpt2_stream.py"
  onreset={reset}
>
  <Scene timeline={tl} ready={file !== null}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !sentence}
        <p class="status">Loading…</p>
      {:else}
        <div class="tokens">
          <span class="tokens-label">the stream of token</span>
          <ul>
            {#each sentence.tokens as t, i (i)}
              {#if i > 0}
                <li>
                  <button
                    type="button"
                    class:is-on={i === token}
                    aria-pressed={i === token}
                    onclick={() => (picked = i)}
                  >
                    {show(t)}
                  </button>
                </li>
              {/if}
            {/each}
          </ul>
        </div>

        <div class="plot" use:box.observe>
          <svg
            {width}
            {height}
            viewBox={`0 0 ${width} ${height}`}
            role="img"
            aria-label={`Residual stream above the token ${show(sentence.tokens[token])}, ${depthName(depth)}: length ${len(stream[depth])}. Top guess for the next token: ${show(guesses[0].token)}, ${pct(guesses[0].prob)}.`}
          >
            <defs>
              <clipPath id="river-lit">
                <rect x="0" y="0" width={x(front)} {height} />
              </clipPath>
            </defs>

            <text class="lane" x={inset} y="12">attention adds</text>
            <text class="lane" x={inset} y={riverBottom + 12}>the MLP adds</text>

            {#each attn as _, b (b)}
              {@const a = tributary(b, 'attn')}
              {@const m = tributary(b, 'mlp')}
              <path
                d={a.d}
                fill="none"
                stroke="var(--c-attention)"
                stroke-width={a.w}
                opacity={a.at <= front + 0.01 ? 0.85 : 0.4}
              />
              <path
                d={m.d}
                fill="none"
                stroke="var(--c-param)"
                stroke-width={m.w}
                opacity={m.at <= front + 0.01 ? 0.85 : 0.4}
              />
            {/each}

            <path d={river} fill="var(--c-vector)" opacity="0.3" />
            <path d={river} fill="var(--c-vector)" opacity="0.8" clip-path="url(#river-lit)" />

            {#each stream as _, d (d)}
              <line
                class="station"
                x1={x(d)}
                x2={x(d)}
                y1={y0 - half(d) - 3}
                y2={y0 + half(d) + 3}
              />
              {#if d % labelEvery === 0 || d === depth}
                <text
                  class="tick"
                  class:is-on={d === depth}
                  x={x(d)}
                  y={riverBottom + 32}
                  text-anchor="middle"
                >
                  {d === 0 ? 'emb' : d}
                </text>
              {/if}
            {/each}

            <!-- The cursor, in two parts so that it does not cross the depth labels. -->
            <line
              class="front"
              x1={x(front)}
              x2={x(front)}
              y1={y0 - tMax / 2 - 6}
              y2={riverBottom}
            />
            <line
              class="front"
              x1={x(front)}
              x2={x(front)}
              y1={riverBottom + 38}
              y2={chartTop + chartHeight}
            />

            <line class="axis" x1={inset} x2={x(nLayer)} y1={py(0)} y2={py(0)} />
            <line class="axis" x1={inset} x2={x(nLayer)} y1={py(1)} y2={py(1)} />
            <text class="lane" x={inset + 7} y={py(1) + 12}>100%</text>
            <text class="lane" x={inset + 7} y={py(0) - 5}>0%</text>
            <path
              d={`${probLine}L${x(nLayer)},${py(0)}L${x(0)},${py(0)}Z`}
              fill="var(--c-prob)"
              opacity="0.12"
              clip-path="url(#river-lit)"
            />
            <path
              d={probLine}
              fill="none"
              stroke="var(--c-prob)"
              stroke-width="2"
              stroke-linejoin="round"
              clip-path="url(#river-lit)"
            />
            <circle
              cx={x(front)}
              cy={py(
                lerp(
                  answerProb[depth],
                  answerProb[Math.min(nLayer, depth + 1)],
                  Math.max(0, front - depth),
                ),
              )}
              r="5"
              fill="var(--c-prob)"
              stroke="var(--surface)"
              stroke-width="2"
            />

            {#each stream as _, d (d)}
              <rect
                class="hit"
                x={x(d) - gap / 2}
                y="0"
                width={gap}
                {height}
                role="presentation"
                onclick={() => goTo(d)}
              />
            {/each}
          </svg>
        </div>

        <p class="chart-label">
          Green line: chance of “{show(answer)}”, the model’s final answer, if it stopped at that
          depth.
        </p>

        <div class="guesses">
          <p>
            {depthName(depth)}, the three most likely next tokens:
            {#if sentence && REMARKS[sentence.id] && token === sentence.tokens.length - 1 && depth === nLayer}<span
                class="remark"
              >
                {REMARKS[sentence.id]}
              </span>{/if}
          </p>
          <ol>
            {#each guesses as g, i (i)}
              <li>
                <span class="guess-token">{show(g.token)}</span>
                <span class="guess-bar"><span style:width={`${g.prob * 100}%`}></span></span>
                <span class="guess-prob">{pct(g.prob)}</span>
              </li>
            {/each}
          </ol>
        </div>
      {/if}
    {/snippet}
    {#snippet position()}
      {depth === 0 ? 'emb' : `block ${depth}`}
    {/snippet}
    {#snippet caption()}
      <p class="note">
        Thickness is the length of each vector on a square-root scale. Lengths do not add up like
        water: a write can point with the stream or against it.
      </p>
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if sentence}
      <Readout label="depth" value={depth === 0 ? 'emb' : `block ${depth}`} hint={`of ${nLayer}`} />
      <Readout label="stream length" value={len(stream[depth])} kind="vector" />
      <Readout
        label="attention added"
        value={depth ? len(attn[depth - 1]) : '–'}
        kind="attention"
      />
      <Readout label="MLP added" value={depth ? len(mlp[depth - 1]) : '–'} kind="param" />
      <Readout label={`chance of ${show(answer)}`} value={pct(answerProb[depth])} kind="prob" />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if file}
      <Segmented
        label="Sentence"
        value={sentenceId}
        options={file.sentences.map((s) => ({ value: s.id, label: NAMES[s.id] ?? s.id }))}
        onchange={pickSentence}
      />
      <Slider
        label="Depth"
        value={depth}
        min={0}
        max={nLayer}
        step={1}
        format={(v) => (v === 0 ? 'emb' : String(v))}
        width="14rem"
        oninput={goTo}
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
  .tokens {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: var(--sp-2);
    margin-bottom: var(--sp-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .tokens-label {
    color: var(--text-3);
  }
  .tokens ul {
    display: flex;
    flex-wrap: wrap;
    gap: 3px;
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .tokens li {
    margin: 0;
  }
  .tokens button {
    padding: 0.15rem 0.4rem;
    border: 1px solid color-mix(in oklab, var(--c-token) 35%, transparent);
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--c-token) 10%, transparent);
    color: var(--text);
    font: inherit;
    white-space: pre;
    cursor: pointer;
  }
  .tokens button:hover {
    background: color-mix(in oklab, var(--c-token) 24%, transparent);
  }
  .tokens button.is-on {
    border-color: var(--c-token);
    background: color-mix(in oklab, var(--c-token) 38%, transparent);
  }
  .tokens button:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .plot {
    width: 100%;
  }
  .plot svg {
    display: block;
  }
  .lane {
    font-size: 11px;
    fill: var(--text-3);
  }
  .tick {
    font-size: 11px;
    fill: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .tick.is-on {
    fill: var(--text);
    font-weight: 600;
  }
  .station {
    stroke: var(--surface);
    stroke-width: 1;
    opacity: 0.6;
  }
  .front {
    stroke: var(--text-2);
    stroke-dasharray: 2 3;
  }
  .axis {
    stroke: var(--grid-strong);
  }
  .hit {
    fill: transparent;
    cursor: pointer;
  }
  .chart-label {
    margin: var(--sp-1) 0 var(--sp-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-3);
  }
  .guesses {
    display: grid;
    grid-template-columns: minmax(0, 15rem) minmax(0, 22rem);
    gap: var(--sp-2) var(--sp-5);
    align-items: start;
    margin-top: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .guesses p {
    margin: 0;
    color: var(--text-2);
    line-height: 1.5;
  }
  .guesses ol {
    display: grid;
    gap: 4px;
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .guesses li {
    display: grid;
    grid-template-columns: 6.5rem 1fr 3.2rem;
    align-items: center;
    gap: var(--sp-2);
    margin: 0;
  }
  .guess-token {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: pre;
    color: var(--text);
  }
  .guess-bar {
    height: 0.55rem;
    border-radius: 2px;
    background: color-mix(in oklab, var(--c-prob) 12%, transparent);
  }
  .guess-bar span {
    display: block;
    height: 100%;
    min-width: 2px;
    border-radius: 2px;
    background: var(--c-prob);
  }
  .guess-prob {
    text-align: right;
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
  }
  .remark {
    display: block;
    font-family: var(--font-body);
    color: var(--text-2);
  }
  .note {
    margin: 0;
  }
  @media (max-width: 34rem) {
    .guesses {
      grid-template-columns: 1fr;
    }
  }
</style>
