<!--
  HeroPiece: the instrument on the landing page. One sentence goes through
  GPT-2 in five steps, and each step uses one color of the data palette:
  tokens, vectors, attention, probabilities, and the token that gets picked.

    <HeroPiece client:load tokens={…} attention={…} next={…} head="layer 5, head 4" />

  Every number comes from the exports of m04_transformer/l01_attention_intuition
  and l02_self_attention (real GPT-2 activations); pages/index.astro reads them
  at build time and passes them in. The cells under a token are a drawing of
  "a vector", not its values, and the caption says how many numbers it has.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Step,
    Readout,
    Legend,
    Timeline,
    ElementSize,
    phase,
    prefersReducedMotion,
    isCapturing,
  } from '@kit';
  import { easeInOut, easeOut, lerp } from '@core/math';
  import { fmtPct } from '@core/format';

  interface Props {
    /** The tokens of the sentence, in order, as the tokenizer printed them. */
    tokens: readonly string[];
    /** Attention weights from the token at `source` to every token of the sentence. */
    attention: readonly number[];
    /** Index of the token that is looking back. */
    source: number;
    /** The model's most likely next tokens, most likely first. */
    next: readonly { token: string; prob: number }[];
    /** Which attention head the weights come from, for the readout. */
    head: string;
    /** Size of each token's vector in this model. */
    dModel: number;
  }

  let { tokens, attention, source, next, head, dModel }: Props = $props();

  const tl = new Timeline({
    duration: 12.5,
    steps: ['Tokens', 'Vectors', 'Attention', 'Probabilities', 'Next token'],
  });
  const box = new ElementSize(1040, 380);

  const FONT = 14;
  const ADVANCE = 0.6 * FONT;
  const CHIP_H = 30;
  const PAD_X = 9;
  const GAP = 6;
  const CELL = 7;

  const clean = (token: string) => token.trim() || '␣';
  const picked = $derived(next[0]);
  const target = $derived(attention.indexOf(Math.max(...attention)));
  const narrow = $derived(box.width < 620);
  const cells = $derived(narrow ? 3 : 5);
  const vecH = $derived(cells * (CELL + 2));

  // Flow layout in real pixels: the sentence plus the token that will be added,
  // wrapped into as many rows as the width needs, each row centered.
  const layout = $derived.by(() => {
    const labels = [...tokens.map(clean), clean(picked.token)];
    const widths = labels.map((label) => label.length * ADVANCE + 2 * PAD_X);
    const maxWidth = Math.max(200, box.width - 16);
    const rows: number[][] = [[]];
    let used = 0;
    widths.forEach((w, i) => {
      const row = rows[rows.length - 1];
      if (row.length > 0 && used + GAP + w > maxWidth) {
        rows.push([i]);
        used = w;
      } else {
        row.push(i);
        used += (row.length > 1 ? GAP : 0) + w;
      }
    });
    const arcRoom = narrow ? 50 : 72;
    const rowPitch = CHIP_H + 6 + vecH + (narrow ? 34 : 40);
    const pos = labels.map(() => ({ x: 0, y: 0, w: 0, row: 0 }));
    rows.forEach((row, r) => {
      const total = row.reduce((s, i) => s + widths[i], 0) + GAP * (row.length - 1);
      let x = (box.width - total) / 2;
      for (const i of row) {
        pos[i] = { x, y: arcRoom + r * rowPitch, w: widths[i], row: r };
        x += widths[i] + GAP;
      }
    });
    const bottom = arcRoom + (rows.length - 1) * rowPitch + CHIP_H + 6 + vecH;
    return { labels, pos, bottom };
  });

  const BAR_H = 20;
  const BAR_GAP = 5;
  const bars = $derived.by(() => {
    const width = Math.min(box.width - 16, narrow ? 360 : 420);
    const x = narrow ? (box.width - width) / 2 : box.width - width - 8;
    const y = layout.bottom + (narrow ? 26 : 30);
    const labelW = Math.max(...next.map((n) => clean(n.token).length)) * ADVANCE + 2 * PAD_X + 8;
    const pctW = 52;
    const max = Math.max(...next.map((n) => n.prob));
    return { x, y, width, labelW, track: width - labelW - pctW, max };
  });
  const height = $derived(bars.y + next.length * (BAR_H + BAR_GAP) + 8);

  // ── The picture as a function of the timeline ──
  const s = $derived(tl.step);
  const u = $derived(tl.stepT);
  /** How far apart the chips are: 0 while the sentence is still one piece of text. */
  const cut = $derived(s === 0 ? easeInOut(phase(u, 0.15, 0.7)) : 1);
  const vectorT = (i: number) =>
    s < 1 ? 0 : s > 1 ? 1 : easeOut(phase(u, 0.05 + 0.04 * i, 0.4 + 0.04 * i));
  const arcT = (rank: number) =>
    s < 2 ? 0 : s > 2 ? 1 : easeInOut(phase(u, 0.1 + 0.05 * rank, 0.55 + 0.05 * rank));
  const barT = (i: number) =>
    s < 3 ? 0 : s > 3 ? 1 : easeOut(phase(u, 0.08 + 0.07 * i, 0.5 + 0.07 * i));
  const moveT = $derived(s < 4 ? 0 : easeInOut(phase(u, 0.1, 0.6)));
  const lastVectorT = $derived(s < 4 ? 0 : easeOut(phase(u, 0.6, 0.9)));

  /** Chip position: before the cut, the chips of a row touch, like plain text. */
  function chipX(i: number): number {
    const p = layout.pos[i];
    const rowmates = layout.pos.filter((q, j) => q.row === p.row && j < tokens.length);
    const k = layout.pos.slice(0, i).filter((q) => q.row === p.row).length;
    const mid = (rowmates.length - 1) / 2;
    return p.x - (1 - cut) * (k - mid) * GAP;
  }

  const arcs = $derived(
    attention
      .map((weight, i) => ({ weight, i }))
      .filter((a) => a.i < source && a.weight >= 0.004)
      .sort((a, b) => b.weight - a.weight)
      .map((a, rank) => {
        const from = layout.pos[source];
        const to = layout.pos[a.i];
        const x1 = from.x + from.w / 2;
        const x2 = to.x + to.w / 2;
        const lift =
          from.row === to.row ? Math.min(narrow ? 36 : 54, 16 + 0.16 * Math.abs(x1 - x2)) : 26;
        const d = `M${x1.toFixed(1)},${from.y - 3} C${x1.toFixed(1)},${(from.y - lift * 1.25).toFixed(1)} ${x2.toFixed(1)},${(to.y - lift * 1.25).toFixed(1)} ${x2.toFixed(1)},${to.y - 3}`;
        // Where the weight is printed: over the top of the arc when it stays in one
        // row, over the token it lands on when it crosses rows.
        const sameRow = from.row === to.row;
        const tagX = sameRow ? (x1 + x2) / 2 : x2;
        const tagY = sameRow ? from.y - lift * 0.94 - 9 : to.y - lift - 8;
        return { ...a, rank, d, tagX, tagY };
      }),
  );

  const newIndex = $derived(tokens.length);
  const moving = $derived.by(() => {
    const end = layout.pos[newIndex];
    const startX = bars.x + 4;
    const startY = bars.y + (BAR_H - CHIP_H) / 2;
    return { x: lerp(startX, end.x, moveT), y: lerp(startY, end.y, moveT), w: end.w };
  });

  // With reduced motion the scene does not play by itself, so it opens on its
  // last frame: the whole picture, which the reader can still step back through.
  onMount(() => {
    if (prefersReducedMotion() && !isCapturing()) tl.seek(tl.duration);
  });

  function reset() {
    tl.reset();
  }
</script>

<Piece
  id="hero-sentence-through-gpt2"
  title="One sentence through GPT-2"
  data="real"
  prompt="Press play, or step through it with the arrow keys."
  source="lessons/m04_transformer/l01_attention_intuition/export.py"
  onreset={reset}
>
  <Scene timeline={tl} autoplay>
    {#snippet children()}
      <div use:box.observe>
        <svg
          width={box.width}
          {height}
          role="img"
          aria-label={`The sentence "${tokens.join('')}" is cut into ${tokens.length} tokens, each token becomes a vector, the token "${clean(tokens[source])}" attends to "${clean(tokens[target])}" with weight ${fmtPct(attention[target], 0)}, and GPT-2 predicts "${clean(picked.token)}" as the next token with probability ${fmtPct(picked.prob)}.`}
        >
          <!-- Attention: arcs from the token that looks back to the ones it looks at. -->
          {#each arcs as arc (arc.i)}
            {@const t = arcT(arc.rank)}
            {#if t > 0}
              <path
                d={arc.d}
                fill="none"
                stroke="var(--c-attention)"
                stroke-width={1 + 5 * arc.weight}
                stroke-opacity={0.3 + 0.7 * Math.sqrt(arc.weight)}
                stroke-linecap="round"
                pathLength="1"
                stroke-dasharray="1"
                stroke-dashoffset={1 - t}
              />
            {/if}
          {/each}
          {#if arcs.length > 0 && arcT(0) > 0.9}
            {@const top = arcs[0]}
            <text
              class="tag"
              x={top.tagX}
              y={top.tagY}
              text-anchor="middle"
              opacity={phase(arcT(0), 0.9, 1)}
            >
              {fmtPct(top.weight, 0)}
            </text>
          {/if}

          <!-- Tokens, and under each one the drawing of its vector. -->
          {#each tokens as token, i (i)}
            {@const p = layout.pos[i]}
            {@const x = chipX(i)}
            {@const v = vectorT(i)}
            <g>
              <rect
                {x}
                y={p.y}
                width={p.w}
                height={CHIP_H}
                rx="4"
                fill="color-mix(in oklab, var(--c-token) 14%, var(--surface))"
                stroke={s >= 2 && i === source ? 'var(--c-attention)' : 'var(--c-token)'}
                stroke-width={s >= 2 && (i === source || i === target) ? 2 : 1.25}
                stroke-opacity={s >= 2 && i === source ? 1 : 0.25 + 0.75 * cut}
                fill-opacity={cut}
              />
              <text class="tok" x={x + p.w / 2} y={p.y + CHIP_H / 2 + 5} text-anchor="middle">
                {clean(token)}
              </text>
              {#each { length: cells } as _, c (c)}
                {@const show = phase(v, c / cells, (c + 1) / cells)}
                {#if show > 0}
                  <rect
                    x={x + p.w / 2 - CELL / 2}
                    y={p.y + CHIP_H + 6 + c * (CELL + 2)}
                    width={CELL}
                    height={CELL}
                    rx="1.5"
                    fill="var(--c-vector)"
                    opacity={show * 0.85}
                  />
                {/if}
              {/each}
            </g>
          {/each}

          <!-- Probabilities for the next token. -->
          {#each next as option, i (option.token)}
            {@const t = barT(i)}
            {@const y = bars.y + i * (BAR_H + BAR_GAP)}
            {#if t > 0}
              <g opacity={Math.min(1, t * 3)}>
                {#if !(i === 0 && s >= 4)}
                  <text class="tok" x={bars.x + PAD_X + 4} y={y + BAR_H / 2 + 5}>
                    {clean(option.token)}
                  </text>
                {/if}
                <rect
                  x={bars.x + bars.labelW}
                  {y}
                  width={Math.max(2, (bars.track * option.prob * t) / bars.max)}
                  height={BAR_H}
                  rx="3"
                  fill="var(--c-prob)"
                  opacity={i === 0 || s < 4 ? 1 : 0.45}
                />
                <text
                  class="pct"
                  x={bars.x + bars.labelW + (bars.track * option.prob * t) / bars.max + 8}
                  y={y + BAR_H / 2 + 4.5}
                >
                  {fmtPct(option.prob * t)}
                </text>
              </g>
            {/if}
          {/each}
          {#if s >= 3}
            <text class="note" x={bars.x + bars.labelW} y={bars.y - 10} opacity={barT(0)}>
              what comes next?
            </text>
          {/if}

          <!-- The picked token travels up and joins the sentence. -->
          {#if s >= 4}
            <g>
              <rect
                x={moving.x}
                y={moving.y}
                width={moving.w}
                height={CHIP_H}
                rx="4"
                fill="color-mix(in oklab, var(--c-token) 14%, var(--surface))"
                stroke={moveT < 1 ? 'var(--c-prob)' : 'var(--c-token)'}
                stroke-width="1.5"
              />
              <text
                class="tok"
                x={moving.x + moving.w / 2}
                y={moving.y + CHIP_H / 2 + 5}
                text-anchor="middle"
              >
                {clean(picked.token)}
              </text>
              {#each { length: cells } as _, c (c)}
                {@const show = phase(lastVectorT, c / cells, (c + 1) / cells)}
                {#if show > 0}
                  <rect
                    x={moving.x + moving.w / 2 - CELL / 2}
                    y={moving.y + CHIP_H + 6 + c * (CELL + 2)}
                    width={CELL}
                    height={CELL}
                    rx="1.5"
                    fill="var(--c-vector)"
                    opacity={show * 0.85}
                  />
                {/if}
              {/each}
            </g>
          {/if}
        </svg>
      </div>
    {/snippet}
    {#snippet caption()}
      <Step at={0}>
        GPT-2 is a language model from 2019. It never sees letters: the sentence is cut into {tokens.length}
        pieces called tokens.
      </Step>
      <Step at={1}>
        Each token becomes a vector: {dModel} numbers the model can compute with.
      </Step>
      <Step at={2}>
        Attention lets a token look back. GPT-2 does it in 144 separate ways, called heads. In this
        one, "{clean(tokens[source])}" puts {fmtPct(attention[target], 0)} of its weight on "{clean(
          tokens[target],
        )}".
      </Step>
      <Step at={3}>
        From the last vector, GPT-2 scores all 50,257 tokens it knows. These are its five favorites.
      </Step>
      <Step at={4}>
        One is picked and joins the text. Then everything runs again for the token after it.
      </Step>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout
      label="tokens"
      value={String(tokens.length + (s >= 4 && moveT >= 1 ? 1 : 0))}
      kind="token"
    />
    <Readout label="vector size" value={s >= 1 ? String(dModel) : '–'} kind="vector" />
    <Readout
      label={s >= 2 ? `${clean(tokens[source])} → ${clean(tokens[target])}` : 'attention'}
      value={s >= 2 ? fmtPct(attention[target] * arcT(0), 0) : '–'}
      kind="attention"
      hint={s >= 2 ? head : undefined}
    />
    <Readout
      label={s >= 3 ? `next: ${clean(picked.token)}` : 'next token'}
      value={s >= 3 ? fmtPct(picked.prob * barT(0)) : '–'}
      kind="prob"
    />
    <Legend
      items={[
        { kind: 'token', label: 'tokens', mark: 'box' },
        { kind: 'vector', label: 'vectors', mark: 'box' },
        { kind: 'attention', label: 'attention', mark: 'line' },
        { kind: 'prob', label: 'probabilities', mark: 'box' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  svg {
    display: block;
  }
  text {
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
  }
  .tok {
    font-size: 14px;
    fill: var(--text);
  }
  .pct,
  .tag {
    font-size: 13px;
    fill: var(--text);
  }
  .tag {
    font-weight: 600;
  }
  .note {
    font-size: 12px;
    fill: var(--text-3);
  }
</style>
