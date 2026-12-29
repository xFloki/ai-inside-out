<!--
  Four small models on the lesson's 200 questions: score and 95% interval, for
  any number of questions drawn from the benchmark and for one task or all.

  Data: results.json from lessons/m05_llms/l07_evaluation/export.py. Scores and
  intervals of the drawn exam are computed here, from the exported answers.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Segmented,
    Slider,
    Button,
    Readout,
    Legend,
    ElementSize,
    Goal,
    Tooltip,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, bootstrapInterval, correctAnswers, drawExam, mean, type Results } from './evals';

  let results = $state.raw<Results | null>(null);
  let size = $state(200);
  let task = $state('all');
  let seed = $state(0);

  onMount(async () => {
    results = await loadData<Results>(LESSON, 'results');
  });

  function reset() {
    size = 200;
    task = 'all';
    seed = 0;
  }

  const correct = $derived(
    results
      ? Object.fromEntries(results.models.map((m) => [m.key, correctAnswers(results!, m.key)]))
      : {},
  );
  const pool = $derived(
    results
      ? results.questions.flatMap((q, i) => (task === 'all' || q.task === task ? [i] : []))
      : [],
  );
  const n = $derived(Math.min(size, pool.length));
  const exam = $derived(drawExam(pool, n, seed));
  const rows = $derived(
    (results?.models ?? []).map((m) => {
      const answers = exam.map((i) => correct[m.key][i]);
      const [low, high] = bootstrapInterval(answers, seed);
      return { ...m, score: mean(answers), low, high };
    }),
  );
  const top = $derived(Math.max(...rows.map((r) => r.score)));
  const leaders = $derived(rows.filter((r) => r.score === top));
  const flat = $derived(rows.filter((r) => r.low === r.high));
  let hovered = $state<number | null>(null);
  const gpt2 = $derived(rows.find((r) => r.key === 'gpt2'));
  const smol = $derived(rows.find((r) => r.key === 'smollm2-135m'));
  const chance = $derived(
    task === 'all' ? results?.chance : results?.tasks.find((t) => t.key === task)?.chance,
  );

  const box = new ElementSize(700, 240);
  const LABEL = $derived(box.width < 460 ? 96 : 128);
  const VALUE = 52;
  const ROW = 44;
  const TOP = 24;
  const height = ROW * 4 + TOP + 8;
  const x = (p: number) => LABEL + p * (box.width - LABEL - VALUE - 8);
</script>

<Piece
  id="eval-explorer"
  title="Four models, one exam"
  data="real"
  prompt="Shorten the exam to 20 questions and press “Another exam” a few times. Watch the ranking."
  source="lessons/m05_llms/l07_evaluation/export.py"
  grid={false}
  onreset={reset}
>
  {#if results && chance !== undefined}
    <div class="chart" use:box.observe>
      <svg
        width={box.width}
        {height}
        role="img"
        aria-label={`Accuracy on ${n} questions. ${rows.map((r) => `${r.label}: ${fmtPct(r.score, 0)}, interval ${fmtPct(r.low, 0)} to ${fmtPct(r.high, 0)}`).join('. ')}.`}
      >
        {#each [0, 0.25, 0.5, 0.75, 1] as t (t)}
          <line class="grid" x1={x(t)} x2={x(t)} y1={TOP} y2={height - 4} />
          <text class="tick" x={x(t)} y={14} text-anchor="middle">{fmtPct(t, 0)}</text>
        {/each}
        <line class="chance" x1={x(chance)} x2={x(chance)} y1={TOP} y2={height - 4} />
        {#each rows as r, i (r.key)}
          {@const y = TOP + ROW * (i + 0.5)}
          <text class="name" x={0} y={y + 4}>{r.label}</text>
          <rect
            class="interval"
            x={x(r.low)}
            y={y - 7}
            width={Math.max(2, x(r.high) - x(r.low))}
            height="14"
            rx="4"
          />
          <circle class="score" cx={x(r.score)} cy={y} r={box.width < 460 ? 4 : 6} />
          <text class="value" x={box.width} y={y + 4} text-anchor="end">{fmtPct(r.score, 1)}</text>
          <rect
            class="hit"
            role="presentation"
            x={0}
            y={y - ROW / 2}
            width={box.width}
            height={ROW}
            onpointerenter={() => (hovered = i)}
            onpointerleave={() => (hovered = null)}
          />
        {/each}
      </svg>
      <Tooltip
        x={hovered === null ? 0 : x(rows[hovered].score)}
        y={hovered === null ? 0 : TOP + ROW * (hovered + 0.5)}
        visible={hovered !== null}
        bound={box.width}
      >
        {#if hovered !== null}
          <strong>{rows[hovered].label}</strong>
          {fmtPct(rows[hovered].score, 1)}, interval {fmtPct(rows[hovered].low, 1)} to {fmtPct(
            rows[hovered].high,
            1,
          )}
        {/if}
      </Tooltip>
    </div>
    <p class="note" aria-live="polite">
      {#if flat.length}
        No band for {flat.map((r) => r.label).join(', ')}: every answer was right, and resampling
        only right answers cannot show the uncertainty that is left.
      {/if}
    </p>
    <Legend
      items={[
        { kind: 'prob', label: 'score on this exam', mark: 'dot' },
        { kind: 'prob', label: 'band: 95% interval', mark: 'box' },
        { kind: 'neutral', label: `blind guessing, ${fmtPct(chance, 0)}`, mark: 'dash' },
      ]}
    />
  {:else}
    <p class="loading">Loading the results…</p>
  {/if}

  {#snippet readout()}
    {#if rows.length && gpt2 && smol}
      <Readout label="questions" value={`${n}`} large />
      <Readout
        label="highest score"
        value={leaders.length > 1 ? `tie of ${leaders.length}` : leaders[0].label}
      />
      <Readout
        label="interval width"
        hint="GPT-2"
        value={`${Math.round((gpt2.high - gpt2.low) * 100)} points`}
        kind="prob"
      />
      <Goal
        id="m05-l07-smollm2-wins"
        label="Find an exam on all tasks that SmolLM2 135M wins against GPT-2."
        met={task === 'all' && smol.score > gpt2.score}
        success="Same models, same answers, other questions: on a short exam the ranking of two close models often flips."
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Questions in the exam"
      bind:value={size}
      min={10}
      max={200}
      step={10}
      format={() => `${n}`}
    />
    <Segmented
      label="Task"
      bind:value={task}
      options={[
        { value: 'all', label: 'all' },
        ...(results?.tasks ?? []).map((t) => ({ value: t.key, label: t.label.toLowerCase() })),
      ]}
    />
    <Button variant="quiet" disabled={n >= pool.length} onclick={() => (seed += 1)}>
      Another exam
    </Button>
  {/snippet}
</Piece>

<style>
  .chart {
    position: relative;
  }
  .hit {
    fill: transparent;
  }
  .note {
    min-height: 1.5em;
    margin: 0 0 var(--sp-2);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  svg {
    display: block;
  }
  text {
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
  }
  .tick {
    font-size: 11px;
    fill: var(--text-3);
  }
  .name {
    font-size: 12px;
    fill: var(--text-2);
  }
  .value {
    font-size: 13px;
    fill: var(--text);
  }
  .grid {
    stroke: var(--grid-strong);
  }
  .chance {
    stroke: var(--c-neutral);
    stroke-width: 2;
    stroke-dasharray: 4 4;
  }
  .interval {
    fill: color-mix(in oklab, var(--c-prob) 32%, transparent);
  }
  .score {
    fill: var(--c-prob);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .loading {
    margin: 0;
    min-height: 210px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
