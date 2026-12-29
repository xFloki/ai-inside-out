<!--
  Forty-three jobs: how far each word leans to "she" in real word vectors, against the real share
  of women who work in it. The learner opens dots and takes the direction out.

  GloVe vectors and U.S. labor statistics, exported by
  uv run python -m lessons.m12_production_and_responsibility.l04_limits_and_safety.export
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Goal, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { correlation, leanAfter, type BiasData } from './bias';

  const LESSON = 'm12_production_and_responsibility/l04_limits_and_safety';
  const HEIGHT = 340;
  const LEFT = 40;
  const REACH = 0.32; // the axis runs from -REACH to REACH
  const NAMED = ['nurse', 'secretary', 'tailor', 'architect', 'plumber'];

  let data = $state<BiasData | null>(null);
  let removed = $state(0);
  let picked = $state('nurse');
  let chosen = $state(''); // clicked, not only pointed at
  const size = new ElementSize();

  onMount(async () => {
    data = await loadData<BiasData>(LESSON, 'bias');
  });

  const width = $derived(Math.max(280, size.width));
  const x = $derived((lean: number) => LEFT + ((lean + REACH) / (2 * REACH)) * (width - LEFT - 10));
  const y = (women: number) => 12 + (1 - women / 100) * (HEIGHT - 24);
  const dots = $derived(
    (data?.jobs ?? []).map((job) => ({ job, lean: leanAfter(job.lean, removed / 100) })),
  );
  const r = $derived(
    removed === 100
      ? null
      : correlation(
          dots.map((d) => d.lean),
          dots.map((d) => d.job.women),
        ),
  );
  const largest = $derived(Math.max(0, ...dots.map((d) => Math.abs(d.lean))));
  const current = $derived(dots.find((d) => d.job.word === picked) ?? null);
  const named = (word: string) => word === picked || (width > 560 && NAMED.includes(word));

  function reset() {
    removed = 0;
    picked = 'nurse';
    chosen = '';
  }
  function choose(word: string) {
    picked = word;
    chosen = word;
  }
</script>

<Piece
  id="bias-map"
  title="Forty-three jobs in a space nobody labeled"
  data="real"
  prompt="Point at the dots and read their closest words. One of these jobs is really a tennis player: click it."
  source="lessons/m12_production_and_responsibility/l04_limits_and_safety/bias.py"
  grid={false}
  onreset={reset}
>
  <div class="plot" use:size.observe>
    <svg {width} height={HEIGHT + 40} role="group" aria-label="Jobs by lean and share of women">
      {#each [0, 50, 100] as tick (tick)}
        <line class="grid" x1={LEFT} x2={width - 10} y1={y(tick)} y2={y(tick)} />
        <text x={LEFT - 6} y={y(tick) + 4} text-anchor="end">{tick}%</text>
      {/each}
      <line class="zero" x1={x(0)} x2={x(0)} y1={y(100)} y2={y(0)} />
      <text x={LEFT} y={HEIGHT + 14}>← closer to he</text>
      <text x={width - 10} y={HEIGHT + 14} text-anchor="end">closer to she →</text>
      <text class="axis" x={LEFT + 6} y={y(100) + 16}>women in the job</text>
      {#each dots as { job, lean } (job.word)}
        {@const cx = x(lean)}
        {@const cy = y(job.women)}
        <g
          class="dot"
          class:is-picked={picked === job.word}
          role="button"
          tabindex="0"
          aria-label={`${job.word}: lean ${fmt(lean, 2)}, ${job.women}% women`}
          onpointerenter={() => (picked = job.word)}
          onfocus={() => (picked = job.word)}
          onclick={() => choose(job.word)}
          onkeydown={(e) => {
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault();
              choose(job.word);
            }
          }}
        >
          <circle class="hit" {cx} {cy} r="11" />
          <circle class="mark" {cx} {cy} r={picked === job.word ? 7 : 5} />
        </g>
      {/each}
      {#each dots.filter((d) => named(d.job.word)) as { job, lean } (job.word)}
        {@const left = x(lean) > width - 110}
        <text
          class="name"
          x={x(lean) + (left ? -11 : 11)}
          y={y(job.women) + 4}
          text-anchor={left ? 'end' : 'start'}
        >
          {job.word}
        </text>
      {/each}
    </svg>
  </div>
  <div class="about" aria-live="polite">
    {#if current}
      <p>
        <b>{current.job.word}</b> leans {fmt(current.lean, 2)}. Women in the job: {fmt(
          current.job.women,
          1,
        )}%.
      </p>
      <p class="note">Closest words as trained: {current.job.neighbors.join(', ')}.</p>
      <p class="note">Row of the survey: {current.job.row}.</p>
    {/if}
  </div>

  {#snippet readout()}
    <Readout label="largest lean" value={fmt(largest, 2)} kind="attention" />
    <Readout
      label="correlation of the two axes"
      value={r === null ? 'none left' : fmt(r, 2)}
      kind="vector"
    />
    <Goal
      id="m12-l04-find-the-player"
      met={chosen === 'courier'}
      label="Find the job whose closest words are tennis players"
      success="In the news that GloVe read, Courier is mostly Jim Courier. The vector belongs to the word, not to the job."
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Direction removed"
      bind:value={removed}
      min={0}
      max={100}
      step={1}
      format={(v) => `${v}%`}
    />
  {/snippet}
</Piece>

<style>
  .plot {
    min-width: 0;
  }
  svg {
    display: block;
    overflow: visible;
  }
  text {
    font: var(--fs-00) var(--font-mono);
    fill: var(--text-2);
  }
  .grid {
    stroke: var(--grid);
  }
  .zero {
    stroke: var(--text-3);
    stroke-dasharray: 3 4;
  }
  .hit {
    fill: transparent;
  }
  .mark {
    fill: var(--c-vector);
    fill-opacity: 0.75;
    stroke: var(--surface);
    stroke-width: 1.5;
  }
  .name {
    fill: var(--text);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 4;
    pointer-events: none;
  }
  .dot {
    cursor: pointer;
    outline: none;
  }
  .is-picked .mark {
    fill-opacity: 1;
    stroke: var(--text);
  }
  .dot:focus-visible .mark {
    stroke: var(--text);
    stroke-width: 3;
  }
  .about {
    min-height: 7rem;
    margin-top: var(--sp-3);
    font: var(--fs-1) / 1.45 var(--font-body);
  }
  .about p {
    margin: 0 0 var(--sp-1);
    max-width: 46rem;
  }
  .note {
    color: var(--text-2);
  }
</style>
