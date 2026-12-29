<script module lang="ts">
  export const meta = {
    name: 'Heatmap',
    group: 'Data views',
    summary:
      'A matrix of cells: attention maps, weight matrices, similarity matrices, Q-values. One hue for amounts, two for signed values, numbers in the cells when they fit, canvas above 2,500 cells.',
    usage: `<Heatmap label="Attention between tokens" values={attention} kind="attention"
         rowLabels={words} colLabels={words} rowTitle="query token" colTitle="key token"
         highlightRow={query} bind:selected onhover={(cell) => …} onselect={(cell) => …} />

<Heatmap label="Raw scores" values={scores} diverging />          <!-- signed, symmetric around 0 -->
<Heatmap label="Weights" values={w} diverging cellSize={8} />     <!-- 64 × 64: drawn on a canvas -->`,
  };
</script>

<script lang="ts">
  import { Piece, Segmented, Readout } from '@kit';
  import { softmax, argmax } from '@core/math';
  import { fmt, fmtPct } from '@core/format';
  import { createRng, randn } from '@core/rng';
  import Heatmap from '../Heatmap.svelte';
  import TokenStrip from '../TokenStrip.svelte';

  const words = ['The', 'cat', 'sat', 'on', 'the', 'mat', 'because', 'it', 'was', 'tired'];

  // Hand-made scores: every token looks at itself and its left neighbour, plus a
  // few links a trained head might learn ("it" → "cat").
  const rng = createRng(7);
  const scores = words.map((_, q) =>
    words.map((_, k) => randn(rng) * 0.55 - 0.5 + (q === k ? 1.1 : 0) + (k === q - 1 ? 0.8 : 0)),
  );
  const links: [number, number, number][] = [
    [7, 1, 3.2],
    [7, 5, 1.0],
    [9, 1, 2.3],
    [9, 7, 1.7],
    [2, 1, 2.1],
    [3, 5, 1.3],
    [5, 3, 1.4],
    [4, 5, 1.7],
    [0, 1, 1.6],
    [8, 7, 1.9],
    [8, 9, 1.2],
    [6, 2, 1.2],
    [6, 9, 1.1],
  ];
  for (const [q, k, s] of links) scores[q][k] += s;
  const attention = scores.map((row) => softmax(row));

  // A 64 × 64 weight matrix with some structure, to show the canvas path.
  const wRng = createRng(11);
  const weights = Array.from({ length: 64 }, (_, r) =>
    Array.from(
      { length: 64 },
      (_, c) =>
        0.5 * randn(wRng) +
        1.1 * Math.cos((r * c) / 90) * Math.exp(-Math.abs(r - c) / 40) +
        (Math.abs(r - c) < 2 ? 0.9 : 0),
    ),
  );

  type View = 'attention' | 'scores' | 'weights';
  let view = $state<View>('attention');
  let query = $state<number | null>(7);
  let cell = $state<{ row: number; col: number } | null>(null);

  const row = $derived(query === null ? null : attention[query]);
  const top = $derived(row ? argmax(row) : null);

  function reset() {
    view = 'attention';
    query = 7;
    cell = null;
  }
</script>

<Piece
  id="kit-heatmap"
  title="Who attends to whom"
  data="illustrative"
  prompt="Click a token, or a cell of the map, to read one row of attention. Then switch to the raw scores."
  source="web/src/kit/demos/10-heatmap.demo.svelte"
  onreset={reset}
>
  <div class="stack">
    {#if view !== 'weights'}
      <TokenStrip
        label="Tokens of the sentence, filled by the attention of the selected token"
        tokens={words}
        weights={row ?? undefined}
        showWhitespace={false}
        bind:selected={query}
        onselect={() => (cell = null)}
      />
      <Heatmap
        label={view === 'attention'
          ? 'Attention weights between the tokens of the sentence'
          : 'Raw attention scores between the tokens of the sentence'}
        values={view === 'attention' ? attention : scores}
        kind="attention"
        diverging={view === 'scores'}
        rowLabels={words}
        colLabels={words}
        rowTitle="query token"
        colTitle="key token"
        cellSize={44}
        highlightRow={query}
        bind:selected={cell}
        onselect={(picked) => (query = picked ? picked.row : query)}
      />
    {:else}
      <Heatmap
        label="A 64 by 64 weight matrix"
        values={weights}
        diverging
        rowTitle="output unit"
        colTitle="input unit"
        cellSize={8}
        bind:selected={cell}
      />
    {/if}
  </div>

  {#snippet readout()}
    {#if view === 'weights'}
      <Readout label="cells" value="4,096" kind="param" hint="canvas" />
      <Readout
        label="selected weight"
        value={cell ? fmt(weights[cell.row][cell.col]) : '–'}
        kind="param"
      />
    {:else}
      <Readout label="query" value={query === null ? '–' : words[query]} kind="token" />
      <Readout
        label="attends most to"
        value={top === null || !row ? '–' : `${words[top]} ${fmtPct(row[top], 0)}`}
        kind="attention"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Show"
      bind:value={view}
      onchange={() => (cell = null)}
      options={[
        { value: 'attention', label: 'Attention' },
        { value: 'scores', label: 'Raw scores' },
        { value: 'weights', label: 'Weights 64×64' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .stack {
    display: flex;
    flex-direction: column;
    gap: var(--sp-5);
  }
</style>
