<!--
  Error rate against coverage for three scores: every threshold at once. The prompt that lets the
  model decline is one point on the same chart.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import {
    LESSON,
    SCORES,
    coverage,
    errorRate,
    showTop,
    surestFirst,
    type Item,
    type Results,
  } from './pass';

  /** With fewer answers than this, one mistake moves the error rate by over 8 points. */
  const FIRST = 12;
  const KINDS = { similarity: 'vector', token: 'neutral', check: 'prob' } as const;

  let items = $state.raw<Item[]>([]);
  let results = $state.raw<Results | null>(null);
  let shown = $state(44);

  onMount(async () => {
    const [a, b] = await Promise.all([
      loadData<{ items: Item[] }>(LESSON, 'items'),
      loadData<Results>(LESSON, 'results'),
    ]);
    items = a.items;
    results = b;
  });

  const lines = $derived(
    SCORES.map(({ value, label }) => {
      const ranked = surestFirst(items, value);
      const outcomes = ranked.map((_, i) => showTop(ranked, i + 1, items.length));
      return { value, label, outcomes };
    }),
  );
  const series = $derived(
    lines.map(({ value, label, outcomes }) => ({
      name: label,
      kind: KINDS[value],
      dashed: value === 'token',
      points: outcomes.slice(FIRST - 1).map((o): [number, number] => [coverage(o), errorRate(o)]),
    })),
  );
  const markers = $derived(
    results
      ? [
          {
            x: results.ways.may_decline.coverage,
            y: results.ways.may_decline.error_rate,
            label: 'prompt',
          },
        ]
      : [],
  );
</script>

<Piece
  id="error-coverage"
  title="What each score buys"
  data="real"
  prompt="The dot is the prompt that lets the model decline. Move the line there and compare the three scores. Then find where the lowest curve starts to climb."
  source="lessons/m07_rag/l09_knowing_when_not_to_answer/evaluate.py"
  width="text"
  onreset={() => (shown = 44)}
>
  <LineChart
    label="Error rate against coverage for three scores, and one point for the prompt that may decline"
    {series}
    {markers}
    xLabel="questions answered (coverage)"
    yLabel="answers that are wrong"
    xDomain={[0, 0.8]}
    yDomain={[0, 0.3]}
    height={300}
    cursor={items.length ? shown / items.length : null}
    xFormat={(v) => fmtPct(v, 0)}
    yFormat={(v) => fmtPct(v, 0)}
    legend="legend"
  />

  {#snippet readout()}
    {#each lines as { value, label, outcomes } (value)}
      <Readout
        {label}
        value={outcomes.length ? fmtPct(errorRate(outcomes[shown - 1])) : '–'}
        hint={outcomes.length ? `${outcomes[shown - 1].wrong} of ${shown}` : ''}
        kind={KINDS[value]}
      />
    {/each}
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Questions answered"
      bind:value={shown}
      min={FIRST}
      max={91}
      step={1}
      format={(v) => `${v} of 120`}
      kind="param"
    />
  {/snippet}
</Piece>
