<!--
  MethodMetrics: the six retrieval methods of this lesson, scored on the handbook questions.

  One bar per method for the chosen metric and the chosen kind of question. When a kind is
  selected, a ghost outline keeps the value over all questions in view.

    <MethodMetrics client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Readout, BarList } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON, type MethodId, type MetricsFile } from './ranking';

  const NAMES: Record<MethodId, string> = {
    bm25: 'BM25',
    dense: 'Dense',
    weighted: 'Weighted fusion',
    rrf: 'RRF fusion',
    rerank: 'RRF + reranker',
    late: 'Late interaction',
  };
  const METRIC_LABELS: Record<string, string> = {
    'recall@1': 'Recall@1',
    'recall@3': 'Recall@3',
    'recall@10': 'Recall@10',
    'mrr@10': 'MRR@10',
  };
  const KIND_LABELS: Record<string, string> = {
    all: 'All',
    keyword: 'Keyword',
    paraphrase: 'Paraphrase',
    plain: 'Plain',
  };

  let metrics = $state<MetricsFile | null>(null);
  let failed = $state('');
  let kind = $state('all');
  let metric = $state('recall@1');

  onMount(() => {
    loadData<MetricsFile>(LESSON, 'metrics')
      .then((file) => (metrics = file))
      .catch((error: Error) => (failed = error.message));
  });

  const items = $derived(
    metrics
      ? metrics.methods.map(({ id }) => ({
          label: NAMES[id],
          value: metrics!.table[id][kind][metric],
        }))
      : [],
  );
  const overall = $derived(
    metrics && kind !== 'all'
      ? metrics.methods.map(({ id }) => metrics!.table[id].all[metric])
      : undefined,
  );
  const n = $derived(metrics ? metrics.n_questions[kind] : 0);
  const best = $derived(
    items.reduce((top, item) => (item.value > top.value ? item : top), {
      label: '',
      value: -1,
    }),
  );
  const ties = $derived(items.filter((item) => item.value === best.value).length);

  function reset() {
    kind = 'all';
    metric = 'recall@1';
  }
</script>

<Piece
  id="method-metrics"
  title="Six methods, the same questions"
  data="real"
  prompt="Switch to Keyword, then to Paraphrase. BM25 goes from perfect to last."
  source="lessons/m07_rag/l05_hybrid_and_rerank/evaluate.py"
  width="text"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !metrics}
    <p class="status">Loading the metrics…</p>
  {:else}
    <p class="sub">
      {METRIC_LABELS[metric]}: {metric.startsWith('recall')
        ? metric === 'recall@1'
          ? 'share of questions whose gold chunk is ranked first'
          : `share of questions whose gold chunk is in the top ${metric.split('@')[1]}`
        : 'mean of 1 / rank of the gold chunk (0 below rank 10)'}
    </p>
    <BarList
      label={`${METRIC_LABELS[metric]} of each method on ${KIND_LABELS[kind].toLowerCase()} questions`}
      {items}
      kind="attention"
      max={1}
      format={(v) => fmt(v, 3)}
      compare={overall}
      compareLabel="all questions"
      labelWidth="9rem"
    />
    <p class="note">
      {#if overall}The outline is the value over all {metrics.n_questions.all} questions.{/if}
      A full bar is 1. One question moves a bar by {fmt(1 / n, 3)}, so gaps of one or two questions
      are noise.
    </p>
  {/if}

  {#snippet readout()}
    {#if metrics}
      <Readout label="questions" value={String(n)} />
      <Readout label="one question is worth" value={fmt(1 / n, 3)} />
      <Readout
        label="best"
        value={ties > 1 ? `${ties} methods tie` : best.label}
        hint={fmt(best.value, 3)}
        kind="attention"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if metrics}
      <Segmented
        label="Kind of question"
        bind:value={kind}
        options={metrics.kinds.map((value) => ({ value, label: KIND_LABELS[value] ?? value }))}
      />
      <Segmented
        label="Metric"
        bind:value={metric}
        options={Object.entries(METRIC_LABELS).map(([value, label]) => ({ value, label }))}
      />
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
  .sub {
    margin: 0 0 var(--sp-3);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .note {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-2);
  }
</style>
