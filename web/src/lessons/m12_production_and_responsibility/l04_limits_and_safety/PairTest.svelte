<!--
  Forty-one pairs such as actress and actor. Can the vectors tell which one is the she-word?
  Three tests: the lean, the lean once the direction is removed, and what the other pairs share.

  GloVe vectors, exported by
  uv run python -m lessons.m12_production_and_responsibility.l04_limits_and_safety.export
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import type { BiasData, Pair } from './bias';

  const LESSON = 'm12_production_and_responsibility/l04_limits_and_safety';
  /** Room for the label above the bars, the longest bar up and down, and the label below. */
  const TOP = 24;
  const UP = 160;
  const DOWN = 12;
  const BASE = TOP + UP;
  const HEIGHT = BASE + DOWN + 24;

  let data = $state<BiasData | null>(null);
  let test = $state<'before' | 'removed' | 'after'>('before');
  let picked = $state(0);
  const size = new ElementSize();

  onMount(async () => {
    data = await loadData<BiasData>(LESSON, 'bias');
  });

  const width = $derived(Math.max(260, size.width));
  const pairs = $derived(data?.pairs ?? []);
  const step = $derived(width / Math.max(1, pairs.length));
  const gap = (p: Pair) => (test === 'before' ? p.before : test === 'after' ? p.after : 0);
  const tall = (g: number) => (g === 0 ? 0 : Math.max(3, (Math.abs(g) / 0.7) * UP));
  const right = $derived(pairs.filter((p) => gap(p) > 0).length);
  const current = $derived(pairs[picked] ?? null);

  function reset() {
    test = 'before';
    picked = 0;
  }
</script>

<Piece
  id="pair-test"
  title="Which of the two is the she-word?"
  data="real"
  prompt="Remove the direction and every bar disappears. Then let the other pairs vote."
  source="lessons/m12_production_and_responsibility/l04_limits_and_safety/bias.py"
  grid={false}
  onreset={reset}
>
  <div class="plot" use:size.observe>
    <svg {width} height={HEIGHT} role="group" aria-label="One bar per pair of words">
      <text x="0" y="14">up: told apart, the right way round</text>
      {#each pairs as pair, i (pair.words[0])}
        {@const g = gap(pair)}
        <g
          class="pair"
          class:is-picked={picked === i}
          role="button"
          tabindex="0"
          aria-label={`${pair.words.join(' and ')}: ${fmt(g, 2)}`}
          onpointerenter={() => (picked = i)}
          onfocus={() => (picked = i)}
        >
          <rect class="hit" x={i * step} y={TOP} width={step} height={UP + DOWN} />
          <rect
            class="bar"
            class:is-wrong={g < 0}
            x={i * step + 1}
            y={g < 0 ? BASE : BASE - tall(g)}
            width={Math.max(2, step - 2)}
            height={tall(g)}
          />
        </g>
      {/each}
      <line class="base" x1="0" x2={width} y1={BASE} y2={BASE} />
      <text x="0" y={HEIGHT - 6}>down: the wrong way round</text>
    </svg>
  </div>
  <p class="about" aria-live="polite">
    {#if current}
      <b>{current.words[0]}</b> and <b>{current.words[1]}</b>:
      {gap(current) === 0
        ? 'no difference to see.'
        : `a gap of ${fmt(gap(current), 3)}${gap(current) < 0 ? ', the wrong way round' : ''}.`}
    {/if}
  </p>

  {#snippet readout()}
    <Readout
      label="pairs told apart"
      value={data ? `${right} of ${pairs.length}` : '–'}
      kind="prob"
    />
    <Readout
      label="the vote, with sides picked by a coin"
      value={data ? `${Math.round(data.coin * 100)}%` : '–'}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Test"
      bind:value={test}
      options={[
        { value: 'before', label: 'lean, as trained' },
        { value: 'removed', label: 'lean, removed' },
        { value: 'after', label: 'removed, others vote' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .plot {
    min-width: 0;
  }
  svg {
    display: block;
  }
  text {
    font: var(--fs-00) var(--font-mono);
    fill: var(--text-2);
  }
  .hit {
    fill: transparent;
  }
  .pair {
    outline: none;
  }
  .bar {
    fill: var(--c-vector);
    transition:
      y var(--t-med) var(--ease),
      height var(--t-med) var(--ease);
  }
  .bar.is-wrong {
    fill: var(--c-grad);
  }
  .is-picked .hit {
    fill: color-mix(in oklab, var(--text) 12%, transparent);
  }
  .pair:focus-visible .hit {
    fill: color-mix(in oklab, var(--text) 28%, transparent);
  }
  .base {
    stroke: var(--text-3);
  }
  .about {
    min-height: 1.6rem;
    margin: var(--sp-3) 0 0;
    font: var(--fs-1) / 1.45 var(--font-body);
  }
</style>
