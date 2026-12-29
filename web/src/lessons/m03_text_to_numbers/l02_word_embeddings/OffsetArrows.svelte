<!--
  OffsetArrows: eight word pairs that share a relation, drawn on the two main axes (PCA)
  of their 16 real GloVe vectors. If a relation is a direction, the arrows are parallel.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, type AnalogiesFile } from './data';

  const HEIGHT = 340;
  const PAD = 40;
  const TITLES: Record<string, string> = {
    capital: 'country → capital',
    gender: 'male → female',
  };

  let file = $state<AnalogiesFile | null>(null);
  let failed = $state('');
  let family = $state('capital');
  let width = $state(560);

  onMount(() => {
    loadData<AnalogiesFile>(LESSON, 'analogies')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const figure = $derived(file?.offset_figures[family] ?? null);
  const arrows = $derived.by(() => {
    if (!figure) return [];
    const xs = figure.xy.map(([x]) => x);
    const ys = figure.xy.map(([, y]) => y);
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    // Each axis fills its side of the picture. Stretching one axis changes angles but keeps
    // parallel arrows parallel, which is the thing to look at.
    const px = (x: number) => PAD + ((x - x0) / (x1 - x0 || 1)) * (width - 2 * PAD);
    const py = (y: number) => HEIGHT - PAD - ((y - y0) / (y1 - y0 || 1)) * (HEIGHT - 2 * PAD);
    const out = [];
    for (let i = 0; i + 1 < figure.words.length; i += 2) {
      const from = { x: px(figure.xy[i][0]), y: py(figure.xy[i][1]) };
      const to = { x: px(figure.xy[i + 1][0]), y: py(figure.xy[i + 1][1]) };
      const length = Math.hypot(to.x - from.x, to.y - from.y) || 1;
      const ux = (to.x - from.x) / length;
      const uy = (to.y - from.y) / length;
      // The line stops where the head begins.
      const base = { x: to.x - ux * 12, y: to.y - uy * 12 };
      const head = `${to.x},${to.y} ${base.x - uy * 5},${base.y + ux * 5} ${base.x + uy * 5},${base.y - ux * 5}`;
      // Labels go on the far side of each end, away from the arrow.
      const down = to.y > from.y ? 1 : -1;
      out.push({ a: figure.words[i], b: figure.words[i + 1], from, to, base, head, down });
    }
    return out;
  });
</script>

<Piece
  id="offset-arrows"
  title="A relation is a direction"
  data="real"
  prompt="Compare the two families. Which arrows are close to parallel, and which pair breaks the pattern?"
  source="lessons/m03_text_to_numbers/l02_word_embeddings/export.py"
  onreset={() => (family = 'capital')}
  width="text"
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !figure}
    <p class="status">Loading…</p>
  {:else}
    <div class="plot" bind:clientWidth={width}>
      <svg
        {width}
        height={HEIGHT}
        viewBox={`0 0 ${width} ${HEIGHT}`}
        role="img"
        aria-label={`Eight word pairs for the relation ${TITLES[family]}, each drawn as an arrow from the first word to the second.`}
      >
        {#each arrows as arrow (arrow.a)}
          <line
            class="shaft"
            x1={arrow.from.x}
            y1={arrow.from.y}
            x2={arrow.base.x}
            y2={arrow.base.y}
          />
          <polygon class="head" points={arrow.head} />
          <circle class="from" cx={arrow.from.x} cy={arrow.from.y} r="3.5" />
          <text
            class="word"
            x={arrow.from.x}
            y={arrow.from.y + (arrow.down > 0 ? -9 : 17)}
            text-anchor="middle"
          >
            {arrow.a}
          </text>
          <text
            class="word"
            x={arrow.to.x}
            y={arrow.to.y + (arrow.down > 0 ? 17 : -9)}
            text-anchor="middle"
          >
            {arrow.b}
          </text>
        {/each}
      </svg>
    </div>
    <p class="note">
      16 real vectors with 300 numbers each, flattened to the 2 directions that keep most of their
      spread. Some of the pattern is lost in the flattening.
    </p>
  {/if}

  {#snippet controls()}
    <Segmented
      label="Relation"
      options={Object.keys(TITLES).map((value) => ({ value, label: TITLES[value] }))}
      bind:value={family}
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .plot {
    min-width: 0;
  }
  svg {
    display: block;
  }
  .shaft {
    stroke: var(--c-vector);
    stroke-width: 2;
  }
  .head {
    fill: var(--c-vector);
  }
  .from {
    fill: var(--c-vector);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .word {
    fill: var(--text);
    font-family: var(--font-mono);
    font-size: 12px;
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 3px;
  }
  .note {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
</style>
