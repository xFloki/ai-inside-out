<!--
  File size against perplexity for the four ways to share a scale: the same
  measurements as the lab, all settings at once.

  Data: drift.json from lessons/m05_llms/l06_efficient_inference/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Readout, LineChart, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount } from '@core/format';
  import { LESSON, type Drift, type Scheme } from './quant';

  const NAMES: Record<Scheme, string> = {
    tensor: 'one scale',
    row: 'row',
    block: 'block',
    mixed: 'block, 8-bit embeddings',
  };
  const SCHEMES: Scheme[] = ['tensor', 'row', 'block', 'mixed'];
  /** Perplexity of a model that finds all 50,257 tokens equally likely. */
  const VOCABULARY = 50257;

  let drift = $state.raw<Drift | null>(null);
  let chosen = $state<Scheme>('block');

  onMount(async () => {
    drift = await loadData<Drift>(LESSON, 'drift');
  });

  const series = $derived<LineSeries[]>(
    drift
      ? SCHEMES.map((s) => ({
          name: NAMES[s],
          kind: s === chosen ? ('param' as const) : ('neutral' as const),
          dashed: s !== chosen,
          points: drift!.settings[s]
            .filter((p) => p.bits <= 8)
            .map((p) => [p.bits, Math.min(p.perplexity, VOCABULARY)] as [number, number])
            .sort((a, b) => a[0] - b[0]),
        })).sort((a, b) => Number(a.kind === 'param') - Number(b.kind === 'param'))
      : [],
  );
  const kindOf = (s: Scheme) => (s === chosen ? ('param' as const) : ('neutral' as const));
  const at = (s: Scheme, bits: number) =>
    drift!.settings[s].find((p) => p.bits === bits)!.perplexity;
  /** The smallest file that keeps perplexity within 20% of the original. */
  const best = $derived(
    drift
      ? drift.settings[chosen]
          .filter((p) => p.perplexity <= 1.2 * drift!.original.perplexity)
          .reduce((a, b) => (b.size_mb < a.size_mb ? b : a))
      : null,
  );
</script>

<Piece
  id="bits-and-damage"
  title="Where each scheme breaks"
  data="real"
  prompt="Compare “block” with “block, 8-bit embeddings”. Only two tables are treated differently."
  source="lessons/m05_llms/l06_efficient_inference/export.py"
  width="text"
  grid={false}
  onreset={() => (chosen = 'block')}
>
  {#if drift}
    <LineChart
      label="Perplexity of GPT-2 against bits per weight, for four ways to share a scale"
      {series}
      xLabel="bits per weight"
      yLabel="perplexity (log scale, cut at 50,257)"
      logY
      xTicks={[2, 3, 4, 5, 6, 8]}
      xDomain={[1.9, 8.1]}
      yDomain={[20, 60000]}
      yFormat={(v) => fmtCount(v)}
      height={300}
      showPoints
      legend="none"
      markers={[
        { x: 6, y: at('tensor', 6), label: 'one scale', kind: kindOf('tensor') },
        { x: 5, y: at('row', 5), label: 'row', kind: kindOf('row') },
        { x: 4, y: at('block', 4), label: 'block', kind: kindOf('block') },
        { x: 3, y: at('mixed', 3), label: 'block, 8-bit embeddings', kind: kindOf('mixed') },
      ]}
    />
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet readout()}
    {#if drift && best}
      <Readout
        label="fewest bits within 20% of the original"
        value={`${best.bits} bits`}
        kind="param"
        large
      />
      <Readout label="file" value={`${fmt(best.size_mb, 0)} MB`} />
      <Readout label="perplexity" value={fmt(best.perplexity, 1)} />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Scale shared by"
      bind:value={chosen}
      options={SCHEMES.map((s) => ({ value: s, label: NAMES[s] }))}
    />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 300px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
