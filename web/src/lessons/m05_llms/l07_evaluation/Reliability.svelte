<!--
  Reliability diagram: for each band of confidence, how often the model was
  right. A calibrated model's bars end on the diagonal ticks.

  Data: results.json from lessons/m05_llms/l07_evaluation/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Readout, Legend, ElementSize } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, type Results } from './evals';

  let results = $state.raw<Results | null>(null);
  let model = $state('gpt2');

  onMount(async () => {
    results = await loadData<Results>(LESSON, 'results');
  });

  const summary = $derived(results?.summary[model]);
  const box = new ElementSize(600, 280);
  const H = 280;
  const PAD = { left: 44, right: 8, top: 14, bottom: 44 };
  const plotW = $derived(box.width - PAD.left - PAD.right);
  const x = (p: number) => PAD.left + p * plotW;
  const y = (p: number) => PAD.top + (1 - p) * (H - PAD.top - PAD.bottom);
</script>

<Piece
  id="reliability"
  title="Does it know when it does not know?"
  data="real"
  prompt="Compare each bar with its dashed line. Above it, the model was right more often than it claimed; below it, less."
  source="lessons/m05_llms/l07_evaluation/export.py"
  width="text"
  grid={false}
  onreset={() => (model = 'gpt2')}
>
  {#if summary}
    <div use:box.observe>
      <svg
        width={box.width}
        height={H}
        role="img"
        aria-label={`Accuracy by confidence. ${summary.bins
          .filter((b) => b.count)
          .map(
            (b) =>
              `${b.count} answers with confidence ${fmtPct(b.low, 0)} to ${fmtPct(b.high, 0)}: ${fmtPct(b.accuracy!, 0)} right`,
          )
          .join('. ')}.`}
      >
        {#each [0, 0.5, 1] as t (t)}
          <line class="grid" x1={x(0)} x2={x(1)} y1={y(t)} y2={y(t)} />
          <text class="tick" x={PAD.left - 6} y={y(t) + 4} text-anchor="end">{fmtPct(t, 0)}</text>
        {/each}
        {#each summary.bins as b (b.low)}
          <text class="tick" x={x((b.low + b.high) / 2)} y={H - 26} text-anchor="middle">
            {Math.round(b.low * 100)}–{Math.round(b.high * 100)}%
          </text>
          {#if b.count && b.accuracy !== null && b.confidence !== null}
            <rect
              class="bar"
              x={x(b.low) + 6}
              width={x(b.high) - x(b.low) - 12}
              y={y(b.accuracy)}
              height={Math.max(1, y(0) - y(b.accuracy))}
              rx="3"
            />
            <line
              class="claimed"
              x1={x(b.low) + 1}
              x2={x(b.high) - 1}
              y1={y(b.confidence)}
              y2={y(b.confidence)}
            />
            <text class="count" x={x((b.low + b.high) / 2)} y={y(0) - 8} text-anchor="middle">
              {b.count}
            </text>
          {:else}
            <text class="tick" x={x((b.low + b.high) / 2)} y={y(0) - 8} text-anchor="middle">
              0
            </text>
          {/if}
        {/each}
        <text class="tick" x={x(0.5)} y={H - 6} text-anchor="middle">confidence in the answer</text>
      </svg>
    </div>
    <Legend
      items={[
        { kind: 'prob', label: 'how often it was right', mark: 'box' },
        { kind: 'neutral', label: 'how sure it was, on average', mark: 'dash' },
      ]}
    />
    <p class="note">The number in each bar counts the answers in that band.</p>
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet readout()}
    {#if summary}
      <Readout label="calibration error" hint="0 is perfect" value={fmt(summary.ece, 3)} large />
      <Readout label="accuracy" value={fmtPct(summary.accuracy, 1)} kind="prob" />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Model"
      bind:value={model}
      options={(results?.models ?? []).map((m) => ({ value: m.key, label: m.label }))}
    />
  {/snippet}
</Piece>

<style>
  svg {
    display: block;
  }
  text {
    font-family: var(--font-mono);
    font-size: 11px;
    font-variant-numeric: tabular-nums;
  }
  .tick {
    fill: var(--text-3);
  }
  .count {
    font-size: 12px;
    fill: var(--text);
  }
  .grid {
    stroke: var(--grid-strong);
  }
  .bar {
    fill: color-mix(in oklab, var(--c-prob) 40%, var(--surface));
  }
  .claimed {
    stroke: var(--text);
    stroke-width: 2;
    stroke-dasharray: 5 4;
  }
  .note {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .loading {
    margin: 0;
    min-height: 280px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
