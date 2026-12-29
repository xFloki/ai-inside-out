<!--
  OffsetArrows: eight word pairs that share a relation, drawn on the two main axes (PCA)
  of their 16 real GloVe vectors. If a relation is a direction, the arrows are parallel.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, type AnalogiesFile } from './data';

  const HEIGHT = 440;
  const PAD = 40;
  const LINE = 15;
  interface Point {
    x: number;
    y: number;
  }
  const TITLES: Record<string, string> = {
    capital: 'country → capital',
    gender: 'male → female',
  };

  let file = $state<AnalogiesFile | null>(null);
  let failed = $state('');
  let family = $state('capital');
  let width = $state(560);
  /** The pair under the pointer, or tapped. The others are dimmed. */
  let focus = $state<string | null>(null);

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
    // The labels of the leftmost words need a margin of their own.
    const left = PAD + 26;
    const px = (x: number) => left + ((x - x0) / (x1 - x0 || 1)) * (width - left - PAD);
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
      out.push({ a: figure.words[i], b: figure.words[i + 1], from, to, base, head });
    }
    return out;
  });

  /** Does the segment p-q pass through the box around (x, y)? */
  function crosses(p: Point, q: Point, x: number, y: number, w: number, h: number): boolean {
    for (let i = 0; i <= 24; i++) {
      const cx = p.x + ((q.x - p.x) * i) / 24;
      const cy = p.y + ((q.y - p.y) * i) / 24;
      if (Math.abs(cx - x) < w / 2 && Math.abs(cy - y) < h / 2) return true;
    }
    return false;
  }

  /** Do the segment p-q and an arrow cut each other? */
  function meets(p: Point, q: Point, arrow: { from: Point; to: Point }): boolean {
    const side = (a: Point, b: Point, c: Point) =>
      Math.sign((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x));
    const { from, to } = arrow;
    return side(p, q, from) !== side(p, q, to) && side(from, to, p) !== side(from, to, q);
  }

  /**
   * One label per word. Of all spots around its point, each label takes the one with the lowest
   * cost: far from its own point, on an arrow, or closer to another point all cost something.
   * Overlapping another label is ruled out. A label that had to move away gets a leader line.
   */
  const labels = $derived.by(() => {
    const ends = arrows.flatMap((arrow) => [
      { word: arrow.a, pair: arrow.a, at: arrow.from, other: arrow.to },
      { word: arrow.b, pair: arrow.a, at: arrow.to, other: arrow.from },
    ]);
    const placed: { word: string; pair: string; at: Point; x: number; y: number; w: number }[] = [];
    // The most crowded points choose first.
    const crowd = (e: (typeof ends)[number]) =>
      ends.filter((o) => Math.hypot(o.at.x - e.at.x, o.at.y - e.at.y) < 60).length;
    for (const end of ends.toSorted((p, q) => crowd(q) - crowd(p))) {
      const w = end.word.length * 7.4;
      let best = { x: end.at.x, y: end.at.y - LINE, cost: Infinity };
      for (const gap of [0, 5, 10, 20, 32, 46, 62]) {
        for (let a = 0; a < 16; a++) {
          const angle = (a / 16) * 2 * Math.PI;
          const x = end.at.x + Math.cos(angle) * (w / 2 + 9 + gap);
          const y = end.at.y + Math.sin(angle) * (LINE + gap);
          if (x - w / 2 < 2 || x + w / 2 > width - 2 || y < 10 || y > HEIGHT - 10) continue;
          const onLabel = placed.some(
            (p) => Math.abs(p.y - y) < LINE && Math.abs(p.x - x) < (p.w + w) / 2 + 5,
          );
          if (onLabel) continue;
          let cost = gap * 1.2;
          for (const arrow of arrows) {
            if (crosses(arrow.from, arrow.to, x, y, w + 4, 13)) cost += 90;
            // A leader that crosses another arrow points at the wrong one.
            else if (gap > 0 && arrow.a !== end.pair && meets(end.at, { x, y }, arrow)) cost += 45;
          }
          const own = Math.hypot(end.at.x - x, end.at.y - y);
          for (const o of ends) {
            if (o === end) continue;
            const d = Math.hypot(o.at.x - x, o.at.y - y);
            if (Math.abs(o.at.x - x) < w / 2 + 6 && Math.abs(o.at.y - y) < 11) cost += 80;
            else if (d < own) cost += 25;
          }
          if (cost < best.cost) best = { x, y, cost };
        }
      }
      placed.push({ word: end.word, pair: end.pair, at: end.at, x: best.x, y: best.y, w });
    }
    return placed.map((p) => {
      // Where the leader meets the label: the closest point of its box.
      const lx = Math.max(p.x - p.w / 2, Math.min(p.x + p.w / 2, p.at.x));
      const ly = p.y + (p.at.y > p.y ? 7 : p.at.y < p.y ? -6 : 0);
      return { ...p, lx, ly, far: Math.hypot(lx - p.at.x, ly - p.at.y) > 14 };
    });
  });
</script>

<Piece
  id="offset-arrows"
  title="A relation is a direction"
  data="real"
  prompt="Compare the two families. Which arrows are close to parallel, and which arrow is much shorter than the rest?"
  source="lessons/m03_text_to_numbers/l02_word_embeddings/export.py"
  onreset={() => (family = 'capital')}
  width="text"
  grid={false}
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
        {#each labels as label (label.word)}
          {#if label.far}
            <line
              class="leader"
              class:is-dim={focus !== null && focus !== label.pair}
              x1={label.at.x}
              y1={label.at.y}
              x2={label.lx}
              y2={label.ly}
            />
          {/if}
        {/each}
        {#each arrows as arrow (arrow.a)}
          <!-- Pointing at an arrow only adds emphasis. The picture is complete without it. -->
          <!-- svelte-ignore a11y_no_static_element_interactions -->
          <g
            class:is-dim={focus !== null && focus !== arrow.a}
            onpointerenter={() => (focus = arrow.a)}
            onpointerleave={() => (focus = null)}
          >
            <line class="hit" x1={arrow.from.x} y1={arrow.from.y} x2={arrow.to.x} y2={arrow.to.y} />
            <line
              class="shaft"
              x1={arrow.from.x}
              y1={arrow.from.y}
              x2={arrow.base.x}
              y2={arrow.base.y}
            />
            <polygon class="head" points={arrow.head} />
            <circle class="from" cx={arrow.from.x} cy={arrow.from.y} r="3.5" />
          </g>
        {/each}
        {#each labels as label (label.word)}
          <text
            class="word"
            class:is-dim={focus !== null && focus !== label.pair}
            x={label.x}
            y={label.y + 4}
            text-anchor="middle"
          >
            {label.word}
          </text>
        {/each}
      </svg>
    </div>
    <p class="note">
      16 real vectors, flattened to the 2 directions in which they spread most, which keep {fmtPct(
        figure.explained,
        0,
      )} of the spread. The picture flatters the pattern: measured in all 300 dimensions, two of these
      steps have a cosine similarity of {fmt(figure.offset_cosine_mean, 2)} on average, not 1.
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
  .hit {
    stroke: transparent;
    stroke-width: 18;
  }
  .leader {
    stroke: var(--text-3);
    stroke-width: 1;
  }
  .is-dim {
    opacity: 0.25;
  }
  .word {
    pointer-events: none;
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
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
</style>
