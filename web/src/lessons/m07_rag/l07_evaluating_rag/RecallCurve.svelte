<!--
  RecallCurve: recall@k of the two retrievers for k = 1 to 10. It shows that a larger k can
  only help, and how far below MiniLM the word-match baseline stays.

    <RecallCurve client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, type EvalData } from './evaluation';

  let data = $state<EvalData | null>(null);
  let failed = $state('');

  onMount(() => {
    loadData<EvalData>(LESSON, 'eval')
      .then((loaded) => (data = loaded))
      .catch((error: Error) => (failed = error.message));
  });

  const points = (recall: number[]) => recall.map((y, i) => [i + 1, y] as const);
  const curves = $derived(
    data
      ? [
          {
            name: 'MiniLM',
            kind: 'attention' as const,
            points: points(data.curves.dense.recall),
          },
          {
            name: 'word match',
            kind: 'neutral' as const,
            dashed: true,
            points: points(data.curves.lexical.recall),
          },
        ]
      : [],
  );
</script>

<Piece
  id="recall-curve"
  title="Recall@k as the prompt gets more room"
  data="real"
  width="text"
  prompt="Find the `k` where another chunk stops helping MiniLM much."
  source="lessons/m07_rag/l07_evaluating_rag/metrics.py"
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !data}
    <p class="status">Loading…</p>
  {:else}
    <LineChart
      label="Recall at k for the MiniLM retriever and the word-match retriever"
      series={curves}
      xLabel="k, chunks in the prompt"
      yDomain={[0, 1]}
      xDomain={[0.8, data.k_max]}
      height={200}
      showPoints
      xFormat={(v) => fmt(v, 0)}
      yFormat={(v) => fmtPct(v, 0)}
    />
  {/if}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
</style>
