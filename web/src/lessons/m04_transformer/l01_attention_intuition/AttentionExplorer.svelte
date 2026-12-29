<!--
  AttentionExplorer: what GPT-2 small attends to, head by head.

  Left: the tokens of a sentence twice, as "the token that asks" and "the tokens it looks at",
  joined by lines whose strength is the attention weight. Right: all 144 heads as a grid.
  The scene is a tour of six preset heads; any interaction switches to free exploration
  until the next step of the tour.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import {
    Piece,
    Scene,
    Slider,
    Segmented,
    Readout,
    ElementSize,
    captureTarget,
    kindMix,
  } from '@kit';
  import { loadData, loadTensors, type Tensor } from '@core/data';
  import { clamp, easeOut } from '@core/math';
  import { fmt, showWhitespace } from '@core/format';
  import { SteppingTimeline } from '@lessons/m04_transformer/_shared/stepping.svelte';
  import { LESSON, PARKED, TOUR, attentionRow, headFocus, type SentencesFile } from './attention';

  interface View {
    sentence: string;
    layer: number;
    head: number;
    source: number | null;
  }

  const STEP_SECONDS = 2;
  const SHORT_NAMES: Record<string, string> = {
    animal: 'it',
    mary: 'Mary',
    keys: 'keys',
    chef: 'her',
    dursley: 'Dursley',
  };

  const ID = 'attention-explorer';

  let info = $state<SentencesFile | null>(null);
  let capturing = $state(false);
  let tensors = $state<Record<string, Tensor> | null>(null);
  let failed = $state('');
  let manual = $state<View | null>(null);
  let hover = $state<number | null>(null);

  const tl = new SteppingTimeline({ duration: TOUR.length * STEP_SECONDS, steps: TOUR });
  const box = new ElementSize(220, 300);

  onMount(() => {
    capturing = captureTarget() === ID;
    Promise.all([loadData<SentencesFile>(LESSON, 'sentences'), loadTensors(LESSON, 'attention')])
      .then(([sentences, attention]) => {
        info = sentences;
        tensors = attention;
      })
      .catch((error: Error) => (failed = error.message));
  });

  // A new step of the tour replaces whatever the learner had set by hand.
  $effect(() => {
    void tl.step;
    untrack(() => {
      manual = null;
      hover = null;
    });
  });

  const preset = $derived(info ? info.presets[Math.min(tl.step, info.presets.length - 1)] : null);
  // Every sentence gets the rows of the longest one, so the piece keeps its height during the tour.
  const maxRows = $derived(info ? Math.max(...info.sentences.map((s) => s.tokens.length)) : 15);
  const view = $derived<View | null>(
    manual ??
      (preset
        ? {
            sentence: preset.sentence,
            layer: preset.layer,
            head: preset.head,
            source: preset.source,
          }
        : null),
  );
  const sentence = $derived(
    info && view ? info.sentences.find((s) => s.id === view.sentence)! : null,
  );
  const tokens = $derived(sentence?.tokens ?? []);
  const attention = $derived(tensors && view ? tensors[view.sentence] : null);
  const source = $derived(hover ?? view?.source ?? null);
  const weights = $derived(
    attention && view && source !== null
      ? attentionRow(attention, view.layer, view.head, source)
      : null,
  );
  const allRows = $derived(
    attention && view && source === null
      ? tokens.map((_, i) => attentionRow(attention, view.layer, view.head, i))
      : null,
  );
  const focus = $derived(attention ? headFocus(attention, source) : null);
  const top = $derived(weights ? weights.indexOf(Math.max(...weights)) : null);

  // Lines draw in at the start of each tour step while it plays (and while it is filmed). The
  // first step starts complete, so that a film opens on the picture and not on an empty one.
  const reveal = $derived(
    manual || tl.step === 0 || !(tl.playing || capturing)
      ? 1
      : easeOut(clamp(tl.stepT * 2.5, 0, 1)),
  );

  const lines = $derived.by(() => {
    const out: { from: number; to: number; weight: number }[] = [];
    if (weights && source !== null) {
      weights.forEach((weight, to) => weight >= 0.01 && out.push({ from: source, to, weight }));
    } else if (allRows) {
      allRows.forEach((row, from) =>
        row.forEach((weight, to) => weight >= 0.04 && out.push({ from, to, weight })),
      );
    }
    return out;
  });

  /** Opacity of a line. With one token selected, a small but real weight stays visible. */
  function ink(weight: number): number {
    if (source === null) return 0.75 * weight;
    return weight < 0.05 ? weight : 0.25 + 0.75 * weight;
  }

  /** What to add to the caption when most of the weight sits on the start token. */
  function onStart(from: number, weight: number): string {
    if (from === 0) return ', itself. It is the first token, so it can see nothing else.';
    if (from === 1) return ', the start token, the only one before it.';
    return weight >= PARKED
      ? ', the start token. This head found nothing it was looking for.'
      : ', the start token, and spreads the rest over the words.';
  }

  function label(token: string): string {
    return token === info?.model.start_token ? '‹start›' : showWhitespace(token);
  }

  function set(change: Partial<View>) {
    if (!view) return;
    tl.pause();
    manual = { ...view, source: hover ?? view.source, ...change };
  }

  function pickSentence(id: string) {
    hover = null;
    set({ sentence: id, source: null });
  }

  function reset() {
    manual = null;
    hover = null;
    tl.reset();
  }

  // Rows are tighter on a phone, so that the lines and the play button are closer together.
  const ROW = $derived(box.width < 120 ? 22 : 26);
  const y = (index: number) => (index + 0.5) * ROW;
  const CELL = 19;
  const GRID_PAD = 22;
  const gridSize = 12 * CELL + GRID_PAD;
</script>

<Piece
  id={ID}
  title="What GPT-2 looks at"
  data="real"
  prompt="Press play for a tour of six attention heads. Then point at or tap the tokens on the left, and pick any of the 144 heads in the grid."
  source="lessons/m04_transformer/l01_attention_intuition/gpt2_traces.py"
  onreset={reset}
>
  <Scene timeline={tl} ready={info !== null && tensors !== null}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !view || !sentence}
        <p class="status">Loading GPT-2's attention…</p>
      {:else}
        <div class="explorer">
          <div class="links" style:--rows={maxRows} style:--row={`${ROW}px`}>
            <p class="col-head from-head">token that asks</p>
            <p class="col-head to-head">where it looks</p>
            <ul class="from" onpointerleave={() => (hover = null)}>
              {#each tokens as token, i (i)}
                <li>
                  <button
                    type="button"
                    class="chip"
                    class:is-on={source === i}
                    class:is-start={i === 0}
                    aria-pressed={view.source === i}
                    onpointerenter={() => (hover = i)}
                    onfocus={() => (hover = i)}
                    onblur={() => (hover = null)}
                    onclick={() => set({ source: view.source === i && manual ? null : i })}
                  >
                    {label(token)}
                  </button>
                </li>
              {/each}
            </ul>
            <div class="wires" use:box.observe>
              <svg width={box.width} height={tokens.length * ROW} aria-hidden="true">
                {#each lines as line (`${line.from}-${line.to}`)}
                  <line
                    x1="2"
                    y1={y(line.from)}
                    x2={box.width - 2}
                    y2={y(line.to)}
                    stroke="var(--c-attention)"
                    stroke-width={1 + 3 * line.weight}
                    stroke-linecap="round"
                    stroke-opacity={ink(line.weight) * reveal}
                  />
                {/each}
              </svg>
            </div>
            <ul class="to">
              {#each tokens as token, j (j)}
                {@const weight = weights ? weights[j] : null}
                <li class:is-top={top === j && weight !== null && weight > 0.2}>
                  <span class="chip is-plain" class:is-start={j === 0}>{label(token)}</span>
                  <span
                    class="bar"
                    class:is-off={weight === null}
                    style:--w={(weight ?? 0) * reveal}
                  ></span>
                  <span
                    class="num"
                    class:is-off={weight === null}
                    class:is-faint={(weight ?? 0) < 0.005}
                  >
                    {fmt(weight ?? 0, 2)}
                  </span>
                </li>
              {/each}
            </ul>
          </div>

          <div class="heads">
            <p class="col-head">144 heads: layer {view.layer}, head {view.head} selected</p>
            <svg
              width={gridSize}
              height={gridSize}
              viewBox={`0 0 ${gridSize} ${gridSize}`}
              role="img"
              aria-label={`Grid of 12 layers by 12 heads. Layer ${view.layer}, head ${view.head} is selected.`}
            >
              {#each [0, 3, 6, 9, 11] as n (n)}
                <text class="tick" x={GRID_PAD + (n + 0.5) * CELL} y="12" text-anchor="middle">
                  {n}
                </text>
                <text
                  class="tick"
                  x={GRID_PAD - 6}
                  y={GRID_PAD + (n + 0.5) * CELL + 4}
                  text-anchor="end"
                >
                  {n}
                </text>
              {/each}
              {#if focus}
                {#each focus as row, layer (layer)}
                  {#each row as strength, head (head)}
                    {@const selected = layer === view.layer && head === view.head}
                    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
                    <rect
                      class="cell"
                      class:is-selected={selected}
                      x={GRID_PAD + head * CELL + 1}
                      y={GRID_PAD + layer * CELL + 1}
                      width={CELL - 2}
                      height={CELL - 2}
                      rx="2"
                      fill={kindMix('attention', 0.08 + 0.92 * strength)}
                      onclick={() => set({ layer, head })}
                    >
                      <title>
                        layer {layer}, head {head}: strongest weight on a word {fmt(strength, 2)}
                      </title>
                    </rect>
                  {/each}
                {/each}
              {/if}
            </svg>
            <p class="grid-note">
              Rows are layers, columns are heads. A bright cell is a head that points firmly at a
              word{source !== null ? ` from “${label(tokens[source]).trim()}”` : ''}; a dark one
              spreads its weight thinly or is parked on ‹start›.
            </p>
          </div>
        </div>
      {/if}
    {/snippet}
    {#snippet caption()}
      {#if view && sentence}
        {#if !manual && preset}
          <p class="note">{preset.note}</p>
        {:else if source !== null && weights && top !== null}
          <p class="note">
            Layer {view.layer}, head {view.head}: “{label(tokens[source])}” puts
            {fmt(weights[top], 2)} of its attention on “{label(tokens[top])}”{top === 0
              ? onStart(source, weights[0])
              : '.'}
          </p>
        {:else}
          <p class="note">
            {sentence.note} Layer {view.layer}, head {view.head}, every token at once: point at or
            tap a token on the left to follow one.
          </p>
        {/if}
      {/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if view && sentence && source !== null && weights && top !== null}
      <Readout label="asks" value={label(tokens[source])} kind="token" />
      <Readout label="looks at" value={label(tokens[top])} kind="token" />
      <Readout label="weight" value={fmt(weights[top], 2)} kind="attention" />
      <Readout label="on ‹start›" value={fmt(weights[0], 2)} kind="attention" />
    {:else}
      <Readout label="asks" value="all tokens" kind="token" />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if info && view}
      <Segmented
        label="Sentence"
        value={view.sentence}
        options={info.sentences.map((s) => ({ value: s.id, label: SHORT_NAMES[s.id] ?? s.id }))}
        onchange={pickSentence}
      />
      <Slider
        label="Layer"
        value={view.layer}
        min={0}
        max={info.model.n_layer - 1}
        step={1}
        format={(v) => String(v)}
        kind="attention"
        width="9rem"
        oninput={(layer) => set({ layer })}
      />
      <Slider
        label="Head"
        value={view.head}
        min={0}
        max={info.model.n_head - 1}
        step={1}
        format={(v) => String(v)}
        kind="attention"
        width="9rem"
        oninput={(head) => set({ head })}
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
  .explorer {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-5) var(--sp-6);
    align-items: flex-start;
  }
  .col-head {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-3);
    white-space: nowrap;
  }

  /* The two token columns and the wires between them. */
  .links {
    flex: 1 1 19rem;
    min-width: 0;
    max-width: 40rem;
    display: grid;
    grid-template-columns: max-content minmax(3rem, 1fr) max-content;
    grid-template-rows: auto calc(var(--rows) * var(--row));
    column-gap: var(--sp-2);
  }
  .from-head {
    grid-column: 1;
    text-align: right;
  }
  .to-head {
    grid-column: 3;
  }
  .from,
  .to {
    list-style: none;
    margin: 0;
    padding: 0;
    grid-row: 2;
  }
  .from {
    grid-column: 1;
  }
  .to {
    grid-column: 3;
  }
  .wires {
    grid-column: 2;
    grid-row: 2;
    min-width: 0;
  }
  .wires svg {
    display: block;
  }
  .from li,
  .to li {
    height: var(--row);
    margin: 0;
    display: flex;
    align-items: center;
    gap: var(--sp-2);
  }
  .from li {
    justify-content: flex-end;
  }
  .chip {
    font: inherit;
    line-height: 1;
    padding: 0.28em 0.5em;
    border-radius: var(--r-chip);
    border: 1px solid transparent;
    background: color-mix(in oklab, var(--c-token) 14%, transparent);
    color: var(--text);
    white-space: pre;
    cursor: pointer;
  }
  .chip.is-plain {
    cursor: default;
    min-width: 7.2em;
  }
  .chip.is-start {
    background: transparent;
    color: var(--text-3);
    border-color: var(--line);
  }
  button.chip:hover,
  button.chip.is-on {
    border-color: var(--c-token);
    background: color-mix(in oklab, var(--c-token) 30%, transparent);
  }
  button.chip:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .to li.is-top .chip {
    border-color: var(--c-attention);
  }
  .bar {
    flex: none;
    width: 5.5rem;
    height: 8px;
  }
  .bar::after {
    content: '';
    display: block;
    width: calc(var(--w) * 100%);
    height: 100%;
    border-radius: 0 2px 2px 0;
    background: var(--c-attention);
  }
  .is-off {
    visibility: hidden;
  }
  .num {
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
    font-size: var(--fs-00);
  }
  .num.is-faint {
    color: var(--text-3);
  }

  /* The grid of heads. */
  .heads {
    flex: 0 1 16rem;
    min-width: 0;
  }
  .heads svg {
    display: block;
    max-width: 100%;
    height: auto;
  }
  .tick {
    font-size: var(--fs-00);
    fill: var(--text-3);
  }
  .cell {
    cursor: pointer;
    stroke: transparent;
    stroke-width: 2;
  }
  .cell:hover {
    stroke: var(--text-2);
  }
  .cell.is-selected {
    stroke: var(--text);
  }
  .grid-note {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-00);
    line-height: 1.5;
    font-family: var(--font-body);
    color: var(--text-2);
    max-width: 16rem;
  }
  .note {
    margin: 0;
    min-height: 3.2em;
  }

  @media (max-width: 30rem) {
    .chip.is-plain {
      min-width: 6.2em;
    }
    .bar {
      width: 2rem;
    }
  }
  /* Filmed at 1280x720: enlarge the picture so that the tokens stay readable in a 720px GIF. */
  :global(html.is-capture) .explorer {
    zoom: 1.12;
  }
</style>
