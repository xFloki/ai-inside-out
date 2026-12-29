<!--
  A classifier guesses which side a word leaned to. Before and after the direction is removed.

  Scores of 1,000 words, each from a model that never saw that word, exported by
  uv run python -m lessons.m12_production_and_responsibility.l04_limits_and_safety.export
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Legend, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import type { BiasData } from './bias';

  const LESSON = 'm12_production_and_responsibility/l04_limits_and_safety';
  const HALF = 120;

  let data = $state<BiasData | null>(null);
  let version = $state<'before' | 'after'>('before');
  const size = new ElementSize();

  onMount(async () => {
    data = await loadData<BiasData>(LESSON, 'bias');
  });

  const width = $derived(Math.max(260, size.width));
  const shown = $derived(data?.leftover[version] ?? null);
  const bins = $derived(shown?.she.length ?? 24);
  const step = $derived(width / bins);
  const tall = (n: number) => (n / 150) * HALF;
</script>

<Piece
  id="leftover-bias"
  title="Guess the side of a new word"
  data="real"
  prompt="Remove the direction. Every lean is now exactly 0. Can the classifier still tell the two groups apart?"
  source="lessons/m12_production_and_responsibility/l04_limits_and_safety/bias.py"
  grid={false}
  onreset={() => (version = 'before')}
>
  <div class="plot" use:size.observe>
    <svg
      {width}
      height={2 * HALF + 26}
      role="img"
      aria-label="Two histograms of the classifier's score, one per group of words"
    >
      <rect class="wrong" x={width / 2} y={HALF} width={width / 2} height={HALF} />
      <rect class="wrong" x="0" y="0" width={width / 2} height={HALF} />
      {#each { length: bins } as _, i (i)}
        {@const she = tall(shown?.she[i] ?? 0)}
        {@const he = tall(shown?.he[i] ?? 0)}
        <rect class="she" x={i * step + 1} y={HALF - she} width={step - 2} height={she} />
        <rect class="he" x={i * step + 1} y={HALF} width={step - 2} height={he} />
      {/each}
      <line class="base" x1="0" x2={width} y1={HALF} y2={HALF} />
      <line class="mid" x1={width / 2} x2={width / 2} y1="0" y2={2 * HALF} />
      <text class="tag" x="6" y="14">shaded: guessed wrong</text>
      <text x="0" y={2 * HALF + 20}>← guesses he</text>
      <text x={width} y={2 * HALF + 20} text-anchor="end">guesses she →</text>
    </svg>
  </div>
  <Legend
    items={[
      { label: '500 words that leaned to she', kind: 'tool' },
      { label: '500 words that leaned to he', kind: 'vector' },
    ]}
  />

  {#snippet readout()}
    <Readout
      label="words it guesses right"
      value={shown ? `${fmt(100 * shown.accuracy, 0)}%` : '–'}
      kind="prob"
    />
    <Readout label="by flipping a coin" value="50%" />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Vectors"
      bind:value={version}
      options={[
        { value: 'before', label: 'as trained' },
        { value: 'after', label: 'direction removed' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .plot {
    min-width: 0;
    margin-bottom: var(--sp-3);
  }
  svg {
    display: block;
  }
  text {
    font: var(--fs-00) var(--font-mono);
    fill: var(--text-2);
  }
  .wrong {
    fill: color-mix(in oklab, var(--text) 7%, transparent);
  }
  .she,
  .he {
    transition:
      y var(--t-med, 300ms) var(--ease),
      height var(--t-med, 300ms) var(--ease);
  }
  .she {
    fill: var(--c-tool);
  }
  .he {
    fill: var(--c-vector);
  }
  .base,
  .mid {
    stroke: var(--text-3);
  }
  .mid {
    stroke-dasharray: 3 4;
  }
</style>
