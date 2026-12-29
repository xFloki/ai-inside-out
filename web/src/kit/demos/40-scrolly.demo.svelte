<script module lang="ts">
  export const meta = {
    name: 'Scrolly',
    group: 'Frame and time',
    summary:
      'Scrollytelling: the graphic stays pinned while short steps scroll past, and it draws itself from the active step and the progress through it. Used inside a lesson component, never directly in MDX.',
    usage: `<Scrolly steps={['Text is cut into tokens.', 'Each token becomes a vector.', '…']} side="right">
  {#snippet graphic({ index, progress })}
    <Piece id="story" title="…" data="illustrative">
      …draw from index (the active step) and progress (0..1 within it)…
    </Piece>
  {/snippet}
</Scrolly>

<!-- Rich steps: pass a count and a snippet. -->
<Scrolly steps={3} bind:index>
  {#snippet graphic({ index, progress })} … {/snippet}
  {#snippet step(i)} <h4>{titles[i]}</h4> <p>{texts[i]}</p> {/snippet}
</Scrolly>`,
  };
</script>

<script lang="ts">
  import Piece from '../Piece.svelte';
  import Scrolly from '../Scrolly.svelte';
  import { ElementSize } from '../chart/size.svelte';
  import { kindMix } from '../kinds';
  import { clamp, easeOut } from '@core/math';
  import { fmtPct } from '@core/format';

  const steps = [
    'A language model never sees letters. First the sentence is cut into tokens, one box each.',
    'Each token is swapped for a vector: a column of numbers that says what the token means.',
    'Attention lets the last token collect information from the earlier ones. Thicker lines carry more.',
    'From what it collected, the model gives every possible next token a probability.',
  ];
  const stepNames = ['tokens', 'vectors', 'attention', 'probabilities'];

  const tokens = ['The', 'cat', 'sat', 'on', 'the'];
  // Hand-made numbers, for the look of the thing.
  const vectors = [
    [0.2, 0.7, 0.35, 0.5],
    [0.9, 0.3, 0.75, 0.15],
    [0.45, 0.85, 0.2, 0.6],
    [0.3, 0.25, 0.55, 0.8],
    [0.25, 0.65, 0.4, 0.45],
  ];
  const attention = [0.06, 0.44, 0.32, 0.18];
  const candidates = [
    { token: 'mat', p: 0.62 },
    { token: 'sofa', p: 0.2 },
    { token: 'floor', p: 0.11 },
    { token: 'moon', p: 0.02 },
  ];

  const box = new ElementSize(640, 310);
  const H = 310;
  const PAD = 12;
  const GAP = 6;
  const TOKEN_Y = 62;
  const TOKEN_H = 30;
  const CELL = 13;

  const tokenW = $derived(
    Math.min(92, (box.width - 2 * PAD - GAP * (tokens.length - 1)) / tokens.length),
  );
  const rowW = $derived(tokens.length * tokenW + GAP * (tokens.length - 1));
  const x0 = $derived((box.width - rowW) / 2);
  const tokenX = (i: number) => x0 + i * (tokenW + GAP);
  const midX = (i: number) => tokenX(i) + tokenW / 2;

  /** How far element `i` of `n` has appeared when the step is `p` of the way through. */
  const stagger = (p: number, i: number, n: number) => easeOut(clamp(p * (n + 1) - i, 0, 1));
</script>

<Scrolly {steps}>
  {#snippet graphic({ index, progress })}
    <Piece
      id="kit-scrolly"
      title="From a sentence to a prediction"
      data="illustrative"
      source="web/src/kit/demos/40-scrolly.demo.svelte"
    >
      {@const vecT = index > 1 ? 1 : index === 1 ? progress : 0}
      {@const attT = index > 2 ? 1 : index === 2 ? progress : 0}
      {@const probT = index === 3 ? progress : 0}
      <div use:box.observe>
        <svg
          width={box.width}
          height={H}
          role="img"
          aria-label={`Step ${index + 1} of ${steps.length}, ${stepNames[index]}: the sentence "The cat sat on the" on its way to a next-token prediction`}
        >
          <!-- Attention: from the last token back to the earlier ones. -->
          {#each attention as w, i (i)}
            {@const t = stagger(attT, i, attention.length)}
            {#if t > 0}
              {@const a = midX(tokens.length - 1)}
              {@const b = midX(i)}
              <path
                d={`M${a},${TOKEN_Y - 3} C${a},${TOKEN_Y - 46} ${b},${TOKEN_Y - 46} ${b},${TOKEN_Y - 3}`}
                fill="none"
                stroke="var(--c-attention)"
                stroke-width={1 + w * 9}
                stroke-linecap="round"
                opacity={t * (0.45 + w)}
              />
            {/if}
          {/each}

          <!-- Tokens. -->
          {#each tokens as token, i (i)}
            {@const t = index > 0 ? 1 : stagger(progress, i, tokens.length)}
            <rect
              x={tokenX(i)}
              y={TOKEN_Y}
              width={tokenW}
              height={TOKEN_H}
              rx="4"
              fill={kindMix('token', 0.22 * t)}
              stroke="var(--c-token)"
              stroke-width="1.5"
              stroke-opacity={t}
            />
            <text
              x={midX(i)}
              y={TOKEN_Y + TOKEN_H / 2}
              class="label"
              text-anchor="middle"
              dominant-baseline="central"
            >
              {token}
            </text>
          {/each}

          <!-- Vectors: one column of cells under each token. -->
          {#each vectors as vector, i (i)}
            {@const t = stagger(vecT, i, vectors.length)}
            {#if t > 0}
              {#each vector as v, k (k)}
                <rect
                  x={midX(i) - Math.min(tokenW, 44) / 2}
                  y={TOKEN_Y + TOKEN_H + 12 + k * (CELL + 2)}
                  width={Math.min(tokenW, 44)}
                  height={CELL}
                  rx="2"
                  fill={kindMix('vector', 0.15 + 0.85 * v)}
                  opacity={t}
                />
              {/each}
            {/if}
          {/each}

          <!-- Probabilities for the next token. -->
          {#if index === 3}
            {@const top = TOKEN_Y + TOKEN_H + 12 + 4 * (CELL + 2) + 34}
            {@const labelW = 52}
            {@const barMax = Math.max(40, rowW - labelW - 58)}
            <text x={x0} y={top - 10} class="note">next token</text>
            {#each candidates as c, i (c.token)}
              {@const t = stagger(probT, i, candidates.length)}
              {@const y = top + i * 24}
              <text
                x={x0}
                y={y + 8}
                class="label"
                dominant-baseline="central"
                opacity={0.35 + 0.65 * t}
              >
                {c.token}
              </text>
              <rect x={x0 + labelW} {y} width={barMax} height="16" rx="3" fill="var(--grid)" />
              <rect
                x={x0 + labelW}
                {y}
                width={Math.max(2, barMax * c.p * t)}
                height="16"
                rx="3"
                fill="var(--c-prob)"
              />
              <text
                x={x0 + labelW + barMax + 8}
                y={y + 8}
                class="value"
                dominant-baseline="central"
              >
                {fmtPct(c.p * t, 0)}
              </text>
            {/each}
          {/if}
        </svg>
      </div>
    </Piece>
  {/snippet}
</Scrolly>

<style>
  svg {
    display: block;
  }
  .label {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    fill: var(--text);
  }
  .note {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    fill: var(--text-3);
  }
  .value {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    fill: var(--text-2);
  }
</style>
