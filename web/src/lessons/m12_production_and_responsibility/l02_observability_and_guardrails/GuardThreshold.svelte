<!--
  Forty recorded answers, placed by how much of each one the help pages support. The learner moves
  the guard's threshold and sees which answers it holds back, the wrong ones and the right ones.

  The answers and their scores come from traces.json:
  uv run python -m lessons.m12_production_and_responsibility.l02_observability_and_guardrails.export
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Goal, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { stack, tryThreshold, type Answer, type TraceData } from './traces';

  const LESSON = 'm12_production_and_responsibility/l02_observability_and_guardrails';
  const PAD = 14;
  const SIZE = 16;

  let data = $state<TraceData | null>(null);
  let threshold = $state(0);
  let picked = $state<Answer | null>(null);
  const size = new ElementSize();

  onMount(async () => {
    data = await loadData<TraceData>(LESSON, 'traces');
  });

  const width = $derived(Math.max(260, size.width));
  const x = $derived((support: number) => PAD + support * (width - 2 * PAD));
  const rows = $derived(
    [
      { label: 'wrong answers', right: false },
      { label: 'right answers', right: true },
    ].map((row) => {
      const dots = stack(
        (data?.answers ?? []).filter((a) => a.right === row.right),
        (a) => x(a.support),
        SIZE,
      );
      const levels = 1 + Math.max(3, ...dots.map((d) => d.level));
      return { ...row, dots, height: levels * SIZE + 26 };
    }),
  );
  const plotHeight = $derived(rows[0].height + rows[1].height);
  const counts = $derived(tryThreshold(data?.answers ?? [], threshold));
  const blocked = (a: Answer) => a.support < threshold;

  function reset() {
    threshold = 0;
    picked = null;
  }
</script>

<Piece
  id="guard-threshold"
  title="Where to set the guard"
  data="real"
  prompt="Raise the threshold until the soundtrack answer is held back. Then see what it costs."
  source="lessons/m12_production_and_responsibility/l02_observability_and_guardrails/guards.py"
  grid={false}
  onreset={reset}
>
  <div class="plot" use:size.observe>
    <svg {width} height={plotHeight + 34} role="group" aria-label="Forty answers by support">
      <rect class="zone" x="0" y="0" width={threshold > 0 ? x(threshold) : 0} height={plotHeight} />
      {#each rows as row, r (row.label)}
        {@const base = r === 0 ? row.height : plotHeight}
        <line class="base" x1="0" x2={width} y1={base} y2={base} />
        <text class="row" x="0" y={base - row.height + 16}>{row.label}</text>
        {#each row.dots as dot (dot.item.question)}
          {@const cx = dot.x}
          {@const cy = base - SIZE / 2 - 2 - dot.level * SIZE}
          <g
            class="dot"
            class:is-right={row.right}
            class:is-blocked={blocked(dot.item)}
            class:is-picked={picked === dot.item}
            role="button"
            tabindex="0"
            aria-label={`${dot.item.question} Support ${fmt(dot.item.support, 2)}, ${blocked(dot.item) ? 'blocked' : 'sent'}`}
            onpointerenter={() => (picked = dot.item)}
            onfocus={() => (picked = dot.item)}
          >
            <circle class="hit" {cx} {cy} r={SIZE / 2} />
            <circle class="mark" {cx} {cy} r={SIZE / 2 - 2} />
            {#if blocked(dot.item)}
              <path class="cross" d={`M${cx - 3} ${cy - 3}l6 6m0-6l-6 6`} />
            {/if}
          </g>
        {/each}
      {/each}
      {#if threshold > 0}
        <line class="limit" x1={x(threshold)} x2={x(threshold)} y1="0" y2={plotHeight} />
      {/if}
      {#each [0, 0.25, 0.5, 0.75, 1] as tick (tick)}
        <text
          class="tick"
          x={x(tick)}
          y={plotHeight + 16}
          text-anchor={tick === 0 ? 'start' : tick === 1 ? 'end' : 'middle'}
        >
          {fmt(tick, 2)}
        </text>
      {/each}
      <text class="tick" x={width / 2} y={plotHeight + 32} text-anchor="middle">
        share of the answer that the pages support
      </text>
    </svg>
  </div>
  <div class="answer" aria-live="polite">
    {#if picked}
      <p class="q">{picked.question}</p>
      <p>
        {picked.answer}
        <span class="note">
          {picked.right ? 'Right.' : `Wrong. ${picked.truth}`} Support {fmt(picked.support, 2)},
          {blocked(picked) ? 'held back' : 'sent to the player'}.
        </span>
      </p>
    {:else}
      <p class="note">Point at a dot, or tab to it, to read the question and the answer.</p>
    {/if}
  </div>

  {#snippet readout()}
    <Readout
      label="wrong, held back"
      value={`${counts.wrong_blocked} of ${counts.wrong_blocked + counts.wrong_sent}`}
      kind="grad"
    />
    <Readout
      label="right, held back"
      value={`${counts.right_blocked} of ${counts.right_blocked + counts.right_sent}`}
      kind="prob"
    />
    <Readout label="wrong, sent" value={String(counts.wrong_sent)} />
    <Goal
      id="m12-l02-set-the-guard"
      met={counts.wrong_blocked >= 13 && counts.right_blocked <= 3}
      label="Hold back at least 13 wrong answers and at most 3 right ones"
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Threshold"
      bind:value={threshold}
      min={0}
      max={1}
      step={0.01}
      format={(v) => fmt(v, 2)}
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
    fill: var(--text-3);
  }
  .row {
    fill: var(--text-2);
  }
  .base {
    stroke: var(--line);
  }
  .zone {
    fill: color-mix(in oklab, var(--text) 7%, transparent);
  }
  .limit {
    stroke: var(--text);
    stroke-width: 2;
  }
  .hit {
    fill: transparent;
  }
  .mark {
    fill: var(--c-grad);
    stroke: var(--c-grad);
    stroke-width: 1.5;
  }
  .is-right .mark {
    fill: var(--c-prob);
    stroke: var(--c-prob);
  }
  .is-blocked .mark {
    fill: var(--surface);
  }
  .cross {
    stroke: var(--text-2);
    stroke-width: 1.5;
    fill: none;
  }
  .dot {
    cursor: pointer;
    outline: none;
  }
  .is-picked .hit {
    fill: color-mix(in oklab, var(--text) 45%, transparent);
  }
  .dot:focus-visible .hit {
    fill: var(--text);
  }
  .answer {
    min-height: 6.6rem;
    margin-top: var(--sp-3);
    font: var(--fs-1) / 1.45 var(--font-body);
  }
  .answer p {
    margin: 0 0 var(--sp-1);
    max-width: 46rem;
  }
  .q {
    font-weight: 600;
  }
  .note {
    color: var(--text-2);
  }
</style>
