<!--
  Word2vecTraining: the lesson's own skip-gram model, replayed from 12 saved snapshots.
  71 words from 8 topics are drawn on the two main axes of the final vectors (PCA), so you
  can watch them start as noise, collapse into one direction and then separate by topic.
  Positions between two snapshots are interpolated in a straight line.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    BarList,
    LineChart,
    Readout,
    Timeline,
    isCapturing,
    Legend,
    phase,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { lerp } from '@core/math';
  import { LESSON, exact, type TrainingFile } from './data';

  const PAD = 34;
  const LINE = 14;

  let file = $state<TrainingFile | null>(null);
  let failed = $state('');
  let group = $state('numbers');
  let probe = $state('two');
  let width = $state(480);
  let filming = $state(false);
  /** A film is seen at 720 px wide, so the picture is drawn larger for it. */
  const HEIGHT = $derived(filming ? 400 : 340);
  const tl = new Timeline({ duration: 8.8, steps: 11 });

  onMount(() => {
    filming = isCapturing();
    loadData<TrainingFile>(LESSON, 'training')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  // Where the scene is: between snapshot `k` and `k + 1`, a fraction `f` of the way.
  const k = $derived(tl.step);
  const f = $derived(tl.stepT);
  const nearest = $derived(Math.min(11, Math.round(k + f)));
  const trainingStep = $derived(
    file ? Math.round(lerp(file.snapshot_steps[k], file.snapshot_steps[k + 1], f)) : 0,
  );
  const lossAt = (step: number) => {
    if (!file) return 0;
    const { every, values } = file.loss;
    return values[Math.min(values.length - 1, Math.round(step / every))];
  };

  /** The box that holds every position of every snapshot. */
  const box = $derived.by(() => {
    const all = file?.group_positions.flat() ?? [[0, 0]];
    const xs = all.map(([x]) => x);
    const ys = all.map(([, y]) => y);
    return { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
  });
  const px = (x: number) => PAD + ((x - box.x0) / (box.x1 - box.x0)) * (width - 2 * PAD - 60);
  const py = (y: number) =>
    HEIGHT - PAD - ((y - box.y0) / (box.y1 - box.y0)) * (HEIGHT - 2 * PAD - 50);

  const dots = $derived.by(() => {
    if (!file) return [];
    const from = file.group_positions[k];
    const to = file.group_positions[k + 1];
    const members = new Set(file.groups.find((g) => g.name === group)?.words ?? []);
    return file.group_words.map((word, i) => ({
      word,
      x: px(lerp(from[i][0], to[i][0], f)),
      y: py(lerp(from[i][1], to[i][1], f)),
      on: members.has(word),
    }));
  });
  /** The middle of every other topic, named once the topics have moved apart. */
  const topics = $derived.by(() => {
    if (!file) return [];
    return file.groups
      .filter((g) => g.name !== group)
      .map((g) => {
        const own = dots.slice(g.start, g.start + g.words.length);
        return {
          name: g.name,
          x: own.reduce((n, d) => n + d.x, 0) / own.length,
          y: own.reduce((n, d) => n + d.y, 0) / own.length,
        };
      });
  });
  const topicInk = $derived(phase(k + f, 7, 8.5));

  /**
   * Labels of the highlighted words. Each one takes a free spot close to its dot: right
   * or left of it, some lines up or down, and off the other highlighted dots if it can.
   */
  /** While the highlighted words sit on top of each other, one label stands for all of them. */
  const huddled = $derived.by(() => {
    const own = dots.filter((d) => d.on);
    const xs = own.map((d) => d.x);
    const ys = own.map((d) => d.y);
    const size = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys));
    return own.length > 0 && size < (width < 400 ? 5 : 3.5) * LINE;
  });
  const labels = $derived.by(() => {
    const placed: { word: string; x: number; y: number; w: number; dotX: number; dotY: number }[] =
      [];
    const charWidth = filming ? 10.5 : 7.5;
    const line = filming ? LINE + 6 : LINE;
    const shifts = [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6];
    const highlighted = dots.filter((d) => d.on);
    const named = huddled
      ? [{ ...dots.filter((d) => d.on)[0], word: group }]
      : dots.filter((d) => d.on);
    for (const dot of named.sort((p, q) => p.y - q.y || p.x - q.x)) {
      const w = dot.word.length * charWidth;
      let spot = { x: dot.x + 9, y: dot.y + 4, cost: Infinity };
      for (const shift of shifts) {
        for (const x of [dot.x + 9, dot.x - 9 - w]) {
          const y = dot.y + 4 + shift * line;
          const inside = x > 2 && x + w < width - 2 && y > line && y < HEIGHT - 4;
          const free = placed.every(
            (p) => Math.abs(p.y - y) >= line || x > p.x + p.w + 4 || p.x > x + w + 4,
          );
          if (!inside || !free) continue;
          const covered = highlighted.filter(
            (d) => d.x > x - 5 && d.x < x + w + 5 && d.y > y - line + 1 && d.y < y + 6,
          ).length;
          const cost = Math.abs(shift) * line + covered * 40;
          if (cost < spot.cost) spot = { x, y, cost };
        }
      }
      placed.push({ word: dot.word, x: spot.x, y: spot.y, w, dotX: dot.x, dotY: dot.y });
    }
    return placed;
  });

  /** Topic names keep clear of the word labels and of each other, or wait until they can. */
  const topicLabels = $derived.by(() => {
    const charWidth = filming ? 10.5 : 7.5;
    const line = filming ? LINE + 6 : LINE;
    const taken = labels.map((l) => ({ x: l.x + l.w / 2, y: l.y, w: l.w }));
    const out: { name: string; x: number; y: number }[] = [];
    for (const topic of topics) {
      const w = topic.name.length * charWidth;
      for (const shift of [0, -1, 1, -2, 2, -3, 3]) {
        const y = topic.y - 12 + shift * line;
        const free = taken.every(
          (p) => Math.abs(p.y - y) >= line || Math.abs(p.x - topic.x) >= (p.w + w) / 2 + 6,
        );
        if (free && y > line && y < HEIGHT - 4) {
          out.push({ name: topic.name, x: topic.x, y });
          taken.push({ x: topic.x, y, w });
          break;
        }
      }
    }
    return out;
  });

  const lossPoints = $derived(
    file ? file.loss.values.map((v, i) => [i * file!.loss.every, v] as const) : [],
  );
  const neighbors = $derived(file ? file.probes[probe][nearest] : []);

  const story = $derived.by(() => {
    if (!file) return '';
    const s = k + f;
    if (s < 1.5) {
      return `Training starts from random vectors. The words closest to "${probe}" mean nothing yet, and the loss starts at 4.16, the score of a coin flip on each of 6 guesses.`;
    }
    if (s < 2.5) {
      return 'The loss drops fast, and the vectors begin to swing the same way.';
    }
    if (s < 6.5) {
      return 'Every vector drawn here now points almost the same way and the cloud has shrunk to a dot. Their similarities are close to 1.00: at this stage these words look alike.';
    }
    return `Then the differences grow. Words that keep the same company drift together: follow the highlighted ${group}.`;
  });

  function reset() {
    group = 'numbers';
    probe = 'two';
    tl.reset();
  }
</script>

<Piece
  id="word2vec-training"
  title="Vectors finding their places"
  data="real"
  prompt="Press play. Then highlight months and run it again: where do they end up relative to the numbers?"
  source="lessons/m03_text_to_numbers/l02_word_embeddings/word2vec.py"
  onreset={reset}
  grid={false}
>
  <Scene timeline={tl} ready={file !== null}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !file}
        <p class="status">Loading…</p>
      {:else}
        <div class="layout">
          <figure class="cloud" bind:clientWidth={width}>
            <figcaption>71 words, flattened to the 2 directions of widest spread</figcaption>
            <svg
              {width}
              height={HEIGHT}
              viewBox={`0 0 ${width} ${HEIGHT}`}
              role="img"
              aria-label={`Positions of 71 word vectors after ${trainingStep} training steps. The ${group} are highlighted.`}
            >
              {#each dots as dot (dot.word)}
                {#if !dot.on}
                  <circle class="dot" cx={dot.x} cy={dot.y} r="3.5" />
                {/if}
              {/each}
              {#each topicLabels as topic (topic.name)}
                <text class="topic" x={topic.x} y={topic.y} opacity={topicInk}>
                  {topic.name}
                </text>
              {/each}
              {#each labels as label (label.word)}
                <line
                  class="leader"
                  x1={label.dotX}
                  y1={label.dotY}
                  x2={label.x < label.dotX ? label.x + label.w : label.x}
                  y2={label.y - 4}
                />
              {/each}
              {#each dots as dot (dot.word)}
                {#if dot.on}
                  <circle class="dot is-on" cx={dot.x} cy={dot.y} r="4.5" />
                {/if}
              {/each}
              {#each labels as label (label.word)}
                <text class="word" x={label.x} y={label.y}>{label.word}</text>
              {/each}
            </svg>
            <div class="key">
              <Legend
                items={[
                  { kind: 'vector', label: `highlighted: ${group}`, mark: 'dot' },
                  { kind: 'neutral', label: 'the other words', mark: 'dot' },
                ]}
              />
            </div>
          </figure>

          <div class="side">
            <figure>
              <figcaption>training loss</figcaption>
              <LineChart
                series={[{ name: 'loss', kind: 'grad', points: lossPoints }]}
                xLabel="training step"
                height={170}
                yDomain={[2, 4.5]}
                xFormat={(v) => (v >= 1000 ? `${fmt(v / 1000, 0)}k` : fmt(v, 0))}
                yFormat={(v) => fmt(v, 1)}
                cursor={trainingStep}
                dimAfterCursor
                legend="none"
                label="Training loss of the skip-gram model against the training step"
              />
            </figure>
            <figure>
              <figcaption>closest to <strong>{probe}</strong> at this point</figcaption>
              <BarList
                items={neighbors.map(([word, cosine]) => ({ label: word, value: cosine }))}
                max={1}
                kind="vector"
                format={(v) => fmt(v, v > 0.995 ? 4 : 2)}
                labelWidth="6.5rem"
                label={`The six words closest to ${probe} at this point of training`}
              />
            </figure>
          </div>
        </div>
      {/if}
    {/snippet}
    {#snippet caption()}
      <p class="note">{story}</p>
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if file}
      <Readout
        label="training step"
        value={exact(trainingStep)}
        hint={`of ${exact(file.total_steps)}`}
      />
      <Readout label="loss" value={fmt(lossAt(trainingStep), 2)} kind="grad" large />
      <Readout
        label="model"
        value={`${exact(file.vocab_size)} words × ${file.dim}`}
        kind="vector"
        hint="numbers per word"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if file}
      <div class="controls">
        <Segmented label="Highlight" options={file.groups.map((g) => g.name)} bind:value={group} />
        <Segmented label="Neighbors of" options={Object.keys(file.probes)} bind:value={probe} />
      </div>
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
  .layout {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-4) var(--sp-5);
    align-items: flex-start;
    font-family: var(--font-mono);
  }
  .key {
    margin-top: var(--sp-2);
  }
  figure {
    margin: 0;
    min-width: 0;
  }
  figcaption {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  figcaption strong {
    color: var(--text);
  }
  .cloud {
    flex: 3 1 20rem;
  }
  .cloud svg {
    display: block;
  }
  .side {
    flex: 2 1 16rem;
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
    min-width: 0;
  }
  .cloud svg {
    border: 1px solid var(--grid-strong);
    border-radius: var(--r-chip);
  }
  .leader {
    stroke: var(--c-vector);
    stroke-width: 1;
    opacity: 0.5;
  }
  .dot {
    fill: var(--c-neutral);
    opacity: 0.8;
  }
  .topic {
    fill: var(--text-2);
    font-family: var(--font-mono);
    font-size: 11px;
    text-anchor: middle;
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 3px;
  }
  .dot.is-on {
    fill: var(--c-vector);
    stroke: var(--surface);
    stroke-width: 2;
    opacity: 1;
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
    margin: 0;
    min-height: 4.4em;
  }
  .controls {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    min-width: 0;
  }
  :global(.instrument.is-capture) .word {
    font-size: 17px;
  }
  :global(.instrument.is-capture) .note {
    min-height: 0;
  }
  :global(.instrument.is-capture) .topic {
    font-size: 15px;
  }
  :global(.instrument.is-capture) figcaption {
    font-size: 1rem;
  }
</style>
