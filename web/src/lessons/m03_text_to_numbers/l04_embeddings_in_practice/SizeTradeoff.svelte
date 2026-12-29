<!--
  SizeTradeoff: how small can a stored vector get before search gets worse? Every point is a
  measured setting (model, dimensions, precision) from benchmark.py: recall@10 over 2,000
  SQuAD questions against bytes per vector. Eight example questions show what a lost point
  of recall means: the right paragraph drops out of the top 10.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount } from '@core/format';
  import { fmtBytes } from './quantize';
  import {
    LESSON,
    type ExamplesFile,
    type ModelResult,
    type Precision,
    type Setting,
    type TradeoffFile,
  } from './data';
  import RecallChart, { type RecallLine } from './RecallChart.svelte';

  const PRECISIONS: { value: Precision; label: string }[] = [
    { value: 'float32', label: 'float32' },
    { value: 'int8', label: 'int8' },
    { value: 'binary', label: 'binary' },
    { value: 'binary_rescored', label: 'binary + rescore' },
  ];
  const SHORT: Record<string, string> = {
    minilm: 'MiniLM',
    mxbai_xsmall: 'mxbai-xsmall',
    arctic_m: 'arctic-m',
  };
  const START = { model: 'minilm', dim: 384, precision: 'float32' as Precision, docs: 1e8 };

  let file = $state<TradeoffFile | null>(null);
  let examples = $state<ExamplesFile | null>(null);
  let failed = $state('');
  let modelId = $state(START.model);
  let dim = $state(START.dim);
  let precision = $state<Precision>(START.precision);
  let docs = $state(START.docs);
  let lines = $state<'precision' | 'model'>('precision');

  onMount(() => {
    Promise.all([
      loadData<TradeoffFile>(LESSON, 'tradeoff'),
      loadData<ExamplesFile>(LESSON, 'examples'),
    ])
      .then(([tradeoff, ex]) => {
        file = tradeoff;
        examples = ex;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const model = $derived(file?.models.find((m) => m.id === modelId) ?? null);
  const dims = $derived(
    model ? [...new Set(model.settings.map((s) => s.dim))].sort((a, b) => a - b) : [],
  );
  const dimIndex = $derived(Math.max(0, dims.indexOf(dim)));
  const setting = $derived(
    model?.settings.find((s) => s.dim === dim && s.precision === precision) ?? null,
  );
  const full = $derived(
    model?.settings.find((s) => s.dim === model.full_dim && s.precision === 'float32') ?? null,
  );
  const ranks = $derived(examples?.ranks[`${modelId}/${dim}/${precision}`] ?? []);

  const chartLines = $derived.by<RecallLine[]>(() => {
    if (!file || !model) return [];
    const settingsOf = (m: ModelResult, p: Precision) =>
      m.settings.filter((s) => s.precision === p).sort((a, b) => a.bytes - b.bytes);
    if (lines === 'precision') {
      const m = model;
      return PRECISIONS.map((p) => ({
        id: p.value,
        name: p.label,
        selected: p.value === precision,
        settings: settingsOf(m, p.value),
      }));
    }
    return file.models.map((m) => ({
      id: m.id,
      name: SHORT[m.id] ?? m.label,
      selected: m.id === modelId,
      settings: settingsOf(m, precision),
    }));
  });

  function pickPoint(lineId: string, s: Setting) {
    if (lines === 'model') modelId = lineId;
    precision = s.precision;
    dim = s.dim;
  }
  function pickModel(id: string) {
    const next = file?.models.find((m) => m.id === id);
    if (!next) return;
    // Keep the size if the new model has it. "Full size" stays full size.
    const wasFull = model !== null && dim === model.full_dim;
    const has = next.settings.some((s) => s.dim === dim);
    if (wasFull || !has) dim = next.full_dim;
    modelId = id;
  }
  function reset() {
    modelId = START.model;
    dim = START.dim;
    precision = START.precision;
    docs = START.docs;
    lines = 'precision';
  }
</script>

<Piece
  id="size-tradeoff"
  title="How small can a vector get?"
  data="real"
  prompt="Find the smallest vector that still reaches a recall of 0.90. Would you cut dimensions, bits, or both?"
  source="lessons/m03_text_to_numbers/l04_embeddings_in_practice/benchmark.py"
  onreset={reset}
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file || !setting || !examples}
    <p class="status">Loading the benchmark…</p>
  {:else}
    <div class="layout">
      <div class="chart">
        <RecallChart
          lines={chartLines}
          current={setting}
          label={`Recall at 10 against bytes per vector. Chosen: ${model?.label}, ${dim} dimensions, ${precision}, recall ${fmt(setting.recall_at_10, 3)}`}
          onpick={pickPoint}
        />
        <p class="hint">
          Recall@10 is the share of questions whose paragraph is among the ten best results, here
          out of 2,067 paragraphs. Each dot is a measured setting: click one to choose it. Hollow
          dots miss 0.90.
        </p>
      </div>
      <div class="examples">
        <h4>
          Rank of the right paragraph <span>
            examples from the {file.task.questions.toLocaleString('en-US')} questions
            <span class="on-phone">
              One box per question. “> 10” means the paragraph was not among the ten best.
            </span>
          </span>
        </h4>
        <ol>
          {#each examples.questions as q, i (q.question)}
            {@const rank = ranks[i]}
            <li>
              <span class="rank" class:is-lost={rank === 0}>{rank === 0 ? '> 10' : rank}</span>
              <span class="question">{q.question}</span>
            </li>
          {/each}
        </ol>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    {#if setting && full}
      <Readout
        label="recall@10"
        hint="among 2,067 paragraphs"
        value={fmt(setting.recall_at_10, 3)}
        kind="vector"
        large
      />
      <Readout label="bytes per vector" value={setting.bytes.toLocaleString('en-US')} />
      <Readout
        label={`${fmtCount(docs)} vectors`}
        value={fmtBytes(setting.bytes * docs)}
        hint="numbers only"
      />
      <Readout
        label="smaller than full float32"
        value={`${Number((full.bytes / setting.bytes).toFixed(1))}×`}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if file && model}
      <Segmented
        label="Model"
        options={file.models.map((m) => ({ value: m.id, label: SHORT[m.id] ?? m.label }))}
        bind:value={() => modelId, pickModel}
      />
      <Slider
        label="Dimensions kept"
        bind:value={() => dimIndex, (i) => (dim = dims[i])}
        min={0}
        max={dims.length - 1}
        step={1}
        format={(i) => `${dims[i]} of ${model.full_dim}`}
        kind="vector"
      />
      <Segmented label="Precision" options={PRECISIONS} bind:value={precision} />
      <Slider
        label="Vectors stored"
        bind:value={docs}
        min={1e4}
        max={1e9}
        log
        format={(v) => fmtCount(v)}
      />
      <Segmented
        label="Compare"
        options={[
          { value: 'precision', label: 'precisions' },
          { value: 'model', label: 'models' },
        ]}
        bind:value={lines}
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
  .layout {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-4) var(--sp-5);
    align-items: flex-start;
  }
  .chart {
    flex: 3 1 26rem;
    min-width: 0;
  }
  .examples {
    flex: 2 1 17rem;
    min-width: 0;
  }
  .hint {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  h4 span {
    display: block;
    margin-top: var(--sp-1);
    font-size: var(--fs-00);
    font-weight: 400;
    color: var(--text-3);
  }
  h4 .on-phone {
    display: none;
  }
  ol {
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .examples li {
    margin: 0;
    display: grid;
    grid-template-columns: 2.8rem minmax(0, 1fr);
    gap: var(--sp-2);
    align-items: start;
    font-size: var(--fs-0);
    line-height: 1.35;
    color: var(--text-2);
  }
  .rank {
    display: block;
    padding: 0.05rem 0;
    border: 1px solid var(--c-vector);
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    text-align: center;
    color: var(--text);
  }
  .rank.is-lost {
    border: 1px dashed var(--line);
    color: var(--text-3);
  }
  @media (max-width: 40rem) {
    /* On a phone the eight ranks fit in one row, which keeps the chart close to its controls. */
    .examples ol {
      flex-direction: row;
      gap: 3px;
    }
    .examples li {
      display: block;
      flex: 1 1 0;
    }
    .question {
      display: none;
    }
    h4 .on-phone {
      display: block;
    }
  }
</style>
