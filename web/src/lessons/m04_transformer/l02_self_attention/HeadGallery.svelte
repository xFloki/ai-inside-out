<!--
  HeadGallery: the 12 heads of one GPT-2 layer on the same sentence, as small heat maps.
  Pick one to see it large, with the tokens on both axes.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, kindMix } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, showWhitespace } from '@core/format';
  import { clamp } from '@core/math';
  import { LESSON, type GptLayerFile } from './walkthrough';

  let file = $state<GptLayerFile | null>(null);
  let failed = $state('');
  let head = $state(3);
  // The cell the readout describes: the one under the pointer, otherwise the one last picked by
  // a tap, a click or the arrow keys. It starts on the pair the lesson talks about.
  let hover = $state<{ from: number; to: number } | null>(null);
  let picked = $state<{ from: number; to: number }>({ from: 0, to: 0 });

  function startCell(data: GptLayerFile): { from: number; to: number } {
    const from = data.tokens.findIndex((t) => t.trim() === 'it');
    const to = data.tokens.findIndex((t) => t.trim() === 'animal');
    return from > 0 && to >= 0 && to <= from ? { from, to } : { from: 1, to: 0 };
  }

  onMount(() => {
    loadData<GptLayerFile>(LESSON, 'gpt2_layer')
      .then((data) => {
        file = data;
        picked = startCell(data);
      })
      .catch((error: Error) => (failed = error.message));
  });

  const tokens = $derived(
    file ? file.tokens.map((t, i) => (i === 0 ? '‹start›' : showWhitespace(t))) : [],
  );
  const n = $derived(tokens.length);
  const weights = $derived(file ? file.weights[head] : []);
  const THUMB = 5;
  const CELL = 22;
  const LABEL = 66;
  const shown = $derived(hover ?? picked);

  function onkeydown(event: KeyboardEvent) {
    const move: Record<string, [number, number]> = {
      ArrowUp: [-1, 0],
      ArrowDown: [1, 0],
      ArrowLeft: [0, -1],
      ArrowRight: [0, 1],
    };
    const step = move[event.key];
    if (!step) return;
    event.preventDefault();
    hover = null;
    // A token looks only at itself and at earlier tokens: stay inside the triangle.
    const from = clamp(picked.from + step[0], 0, n - 1);
    const to = clamp(picked.to + step[1], 0, from);
    picked = { from, to };
  }

  const shade = (w: number) => kindMix('attention', 0.06 + 0.94 * w);
</script>

<Piece
  id="gpt2-heads"
  title="Twelve heads, one sentence"
  data="real"
  prompt="Compare head 3 with head 11. Tap or point at a cell to read its weight. Then find a head that mostly stares at ‹start›."
  source="lessons/m04_transformer/l02_self_attention/gpt2_heads.py"
  onreset={() => {
    head = 3;
    hover = null;
    if (file) picked = startCell(file);
  }}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading GPT-2's attention…</p>
  {:else}
    <div class="gallery">
      <div class="thumbs" role="radiogroup" aria-label={`Heads of layer ${file.layer}`}>
        {#each file.weights as grid, h (h)}
          <label class="thumb" class:is-on={h === head}>
            <input
              type="radio"
              name="gpt2-head"
              value={h}
              checked={h === head}
              onchange={() => (head = h)}
            />
            <svg width={n * THUMB} height={n * THUMB} viewBox={`0 0 ${n} ${n}`} aria-hidden="true">
              {#each grid as row, i (i)}
                {#each row.slice(0, i + 1) as w, j (j)}
                  <rect x={j} y={i} width="1.02" height="1.02" fill={shade(w)} />
                {/each}
              {/each}
            </svg>
            <span>head {h}</span>
          </label>
        {/each}
      </div>

      <div class="big">
        <p class="big-title">
          layer {file.layer}, head {head}: row = token that asks, column = where it looks
        </p>
        <!-- One tab stop for the whole map; the arrow keys move over its cells. -->
        <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
        <svg
          width={LABEL + n * CELL}
          height={LABEL + n * CELL}
          viewBox={`0 0 ${LABEL + n * CELL} ${LABEL + n * CELL}`}
          role="application"
          tabindex="0"
          aria-label={`Attention weights of layer ${file.layer}, head ${head}. Arrow keys move over the cells. ${tokens[picked.from]} looks at ${tokens[picked.to]} with weight ${fmt(weights[picked.from][picked.to], 2)}.`}
          onpointerleave={() => (hover = null)}
          {onkeydown}
        >
          {#each tokens as token, i (i)}
            <text
              class="tick"
              class:is-lit={shown.from === i}
              x={LABEL - 6}
              y={LABEL + (i + 0.5) * CELL + 4}
              text-anchor="end"
            >
              {token}
            </text>
            <text
              class="tick"
              class:is-lit={shown.to === i}
              transform={`translate(${LABEL + (i + 0.5) * CELL + 4}, ${LABEL - 6}) rotate(-90)`}
            >
              {token}
            </text>
          {/each}
          {#each weights as row, i (i)}
            {#each row.slice(0, i + 1) as w, j (j)}
              <rect
                class="cell"
                class:is-on={shown.from === i && shown.to === j}
                x={LABEL + j * CELL + 1}
                y={LABEL + i * CELL + 1}
                width={CELL - 2}
                height={CELL - 2}
                rx="2"
                fill={shade(w)}
                role="presentation"
                onpointerenter={(event) => {
                  if (event.pointerType === 'mouse') hover = { from: i, to: j };
                }}
                onpointerdown={() => {
                  hover = null;
                  picked = { from: i, to: j };
                }}
              />
            {/each}
          {/each}
        </svg>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    {#if file}
      <Readout label="asks" value={tokens[shown.from]} kind="token" />
      <Readout label="looks at" value={tokens[shown.to]} kind="token" />
      <Readout
        label="weight"
        value={fmt(weights[shown.from][shown.to], 2)}
        kind="attention"
        hint="tap or point at a cell"
      />
    {:else}
      <Readout label="asks" value="–" kind="token" />
      <Readout label="looks at" value="–" kind="token" />
      <Readout label="weight" value="–" kind="attention" hint="tap or point at a cell" />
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
  .gallery {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-5) var(--sp-6);
    align-items: flex-start;
  }
  .thumbs {
    flex: 1 1 18rem;
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: var(--sp-2);
    max-width: 33rem;
  }
  .thumb {
    display: grid;
    justify-items: center;
    gap: var(--sp-1);
    padding: var(--sp-2) var(--sp-1);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    font-size: var(--fs-00);
    color: var(--text-2);
    cursor: pointer;
  }
  .thumb svg {
    max-width: 100%;
    height: auto;
  }
  .thumb input {
    position: absolute;
    opacity: 0;
    pointer-events: none;
  }
  .thumb:hover {
    border-color: var(--text-2);
  }
  .thumb.is-on {
    border-color: var(--text);
    color: var(--text);
    background: var(--surface-raised);
  }
  .thumb:has(input:focus-visible) {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .big {
    flex: 0 1 auto;
    min-width: 0;
  }
  .big svg {
    display: block;
    max-width: 100%;
    height: auto;
  }
  .big-title {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .big svg:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .tick {
    font-size: var(--fs-00);
    fill: var(--text-3);
  }
  .tick.is-lit {
    fill: var(--text);
  }
  .cell {
    cursor: pointer;
    stroke: transparent;
    stroke-width: 1.5;
  }
  .cell.is-on {
    stroke: var(--text);
  }
  @media (max-width: 34rem) {
    .thumbs {
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }
  }
</style>
