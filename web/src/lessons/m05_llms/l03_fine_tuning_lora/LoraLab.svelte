<!--
  The star piece of the lesson: the same pretrained model fine-tuned on the same new task, from
  no numbers trained to all of them.

  The scene walks through seven real runs: no fine-tuning, LoRA at ranks 1, 2, 4, 8 and 16, and
  full fine-tuning. On the left, one weight matrix of the model: the thin matrices B and A and
  the full-size change they stand for. On the right, what each run costs (numbers trained) and
  what it buys (loss on the new task, and the text the model writes).
  Everything comes from lora.json, written by export.py from the results of train.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Segmented, Readout, LineChart, Heatmap, Timeline } from '@kit';
  import type { LineMarker, LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount } from '@core/format';
  import {
    LESSON,
    stopsFor,
    maxAbs,
    type LoraData,
  } from '@lessons/m05_llms/l03_fine_tuning_lora/lora';

  const WHERE_LABELS: Record<string, string> = {
    attention: 'query and value only',
    all: 'every linear layer',
  };
  const STOPS = 7;

  let data = $state<LoraData | null>(null);
  let where = $state('attention');
  let width = $state(0);

  const tl = new Timeline({ duration: STOPS, steps: STOPS });

  onMount(async () => {
    data = await loadData<LoraData>(LESSON, 'lora');
  });

  const stops = $derived(data ? stopsFor(data, where) : []);
  const index = $derived(Math.min(tl.step, STOPS - 1));
  const stop = $derived(stops[index]);
  const run = $derived(stop?.run);
  const d = $derived(data?.config.d_model ?? 64);
  const total = $derived(data?.config.n_params ?? 0);
  const maxRank = $derived(Math.max(...(data?.config.ranks ?? [16])));

  // Cells of 4 px with a 1 px gap where there is room, cells of 3 px without a gap on a phone.
  const cell = $derived(width >= d * 5 + maxRank * 5 + 24 ? 4 : 3);
  const pitch = $derived(cell >= 4 ? cell + 1 : cell);
  const span = (n: number) => `${n * pitch + 6}px`;

  // Whole numbers with separators, the way the text of the lesson quotes them.
  const count = (n: number) => n.toLocaleString('en-US');

  const delta = $derived(run?.delta ?? []);
  // One color scale for the change in every run of both sets, so that a larger change looks larger
  // and nothing changes color when the learner switches sets.
  // It is full at half of the largest entry; otherwise a few outliers leave the rest too faint.
  const reach = $derived(
    data
      ? maxAbs(
          ...Object.values(data.lora).flatMap((runs) => runs.map((r) => r.delta)),
          data.full.delta,
        )
      : 1,
  );

  // A dot is a run that was really trained: full fine-tuning is one dot, not a line.
  const series = $derived.by<LineSeries[]>(() => {
    if (!data) return [];
    const points = (name: string): [number, number][] =>
      data!.lora[name].map((r) => [r.trainable_params, r.loss_new]);
    const other = where === 'attention' ? 'all' : 'attention';
    return [
      { name: `LoRA on ${WHERE_LABELS[where]}`, kind: 'param', points: points(where) },
      { name: `LoRA on ${WHERE_LABELS[other]}`, kind: 'neutral', points: points(other) },
    ];
  });
  const markers = $derived.by<LineMarker[]>(() => {
    if (!data || !run) return [];
    const full = data.full;
    const out: LineMarker[] = [
      {
        x: full.trainable_params,
        y: full.loss_new,
        label: 'full',
        kind: stop.kind === 'full' ? 'param' : 'neutral',
      },
    ];
    if (stop.kind === 'lora')
      out.push({
        x: run.trainable_params,
        y: run.loss_new,
        label: `rank ${run.rank}`,
        kind: 'param',
      });
    return out;
  });

  const shownSample = $derived(run ? run.sample.slice(0, 150) : '');

  function reset() {
    where = 'attention';
    tl.reset();
  }
</script>

<Piece
  id="lora-ranks"
  title="How many numbers do you have to train?"
  data="real"
  prompt="Step from rank 1 to rank 16. Then switch to “every linear layer” and compare what rank 1 reaches there."
  source="lessons/m05_llms/l03_fine_tuning_lora/train.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={data !== null} speeds>
    {#snippet children()}
      <div class="panels">
        <section class="panel" bind:clientWidth={width} aria-label="One weight matrix of the model">
          <header>
            <h4>
              The change to one {d} × {d} matrix (the value projection of the first block)
            </h4>
          </header>
          {#if data && run}
            <div class="product" style:--b-width={span(maxRank)}>
              <div class="corner">
                {#if stop.kind !== 'full'}
                  <span>A →</span>
                  <span>B ↓</span>
                {/if}
              </div>
              <div class="a" class:slot={stop.kind === 'base'} style:width={span(d)}>
                {#if run.A}
                  <Heatmap
                    label={`A, ${run.rank} rows of ${d} trained numbers`}
                    values={run.A}
                    diverging
                    cellSize={cell}
                    minCellSize={cell}
                    legend={false}
                    align="start"
                    showValues={false}
                  />
                {/if}
              </div>
              <div class="b" class:slot={stop.kind === 'base'}>
                {#if run.B}
                  <div style:width={span(run.rank ?? 0)}>
                    <Heatmap
                      label={`B, ${d} rows of ${run.rank} trained numbers`}
                      values={run.B}
                      diverging
                      cellSize={cell}
                      minCellSize={cell}
                      legend={false}
                      align="start"
                      showValues={false}
                    />
                  </div>
                {/if}
              </div>
              <div class="delta" style:width={span(d)}>
                {#if stop.kind === 'base'}
                  <p class="empty">no change yet: all {count(d * d)} entries are 0</p>
                {:else}
                  <Heatmap
                    label={stop.kind === 'full'
                      ? 'The change full fine-tuning made to this matrix'
                      : `The change to the matrix, B times A times a fixed scale, at rank ${run.rank ?? 0}`}
                    values={delta}
                    diverging
                    domain={[-reach / 2, reach / 2]}
                    cellSize={cell}
                    minCellSize={cell}
                    legend={false}
                    align="start"
                    showValues={false}
                  />
                {/if}
              </div>
            </div>
            <p class="count">
              {#if stop.kind === 'lora'}
                B is {d} × {run.rank} and A is {run.rank} × {d}: {count((run.rank ?? 0) * 2 * d)} trained
                numbers stand for a change to all {count(d * d)}.
              {:else if stop.kind === 'full'}
                All {count(d * d)} numbers of this matrix moved, on average by less than with LoRA. The
                color scale is the same at every stop.
              {:else}
                The {count(d * d)} pretrained numbers of this matrix, untouched. A and B will go in the
                dashed strips.
              {/if}
              Blue is negative, red positive.
            </p>
          {:else}
            <p class="loading">Loading…</p>
          {/if}
        </section>

        <section class="panel" aria-label="What each run costs and what it reaches">
          <header>
            <h4>
              Loss on the new task against numbers trained. Without fine-tuning it is
              {fmt(data?.base.loss_new ?? 0, 2)}, far above this chart.
            </h4>
          </header>
          {#if data && run}
            <LineChart
              label="Loss on held-out text in capitals for each LoRA run, against the number of trained parameters, with full fine-tuning as a single dot"
              {series}
              xLabel="numbers trained"
              logX
              showPoints
              height={190}
              xFormat={(v) => fmtCount(v)}
              yFormat={(v) => fmt(v, 2)}
              {markers}
              xDomain={[800, 700000]}
              yDomain={[1.6, 2.5]}
              legend="legend"
            />
            <p class="sample" aria-label="Text the model writes after the prompt ROMEO:">
              <span class="who">{data.config.prompt.trim()}</span>
              <span class="text">{shownSample}…</span>
            </p>
          {/if}
        </section>
      </div>
    {/snippet}

    {#snippet caption()}
      <span class="cap">
        {#if !data || !run}
          Loading…
        {:else if stop.kind === 'base'}
          No fine-tuning. The pretrained model has hardly seen words in capitals: its loss on them
          is
          {fmt(run.loss_new, 2)}, worse than guessing every character uniformly.
        {:else if stop.kind === 'lora'}
          LoRA at rank {run.rank}, on {WHERE_LABELS[where]}. The pretrained numbers are frozen and
          {count(run.trainable_params)} new ones are trained, {fmt(run.trainable_percent, 2)}% of
          the model. Loss on the new task: {fmt(run.loss_new, 2)}.
        {:else}
          Full fine-tuning. All {count(total)} parameters moved. Best loss on the new task, but the old
          one went from {fmt(data.base.loss_old, 2)} to {fmt(run.loss_old, 2)}, for good.
        {/if}
      </span>
    {/snippet}

    {#snippet position()}
      {#if stop}
        {stop.kind === 'base'
          ? 'no fine-tuning'
          : stop.kind === 'full'
            ? 'full fine-tuning'
            : `rank ${run?.rank}`}
      {/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if data && run}
      <Readout label="numbers trained" value={count(run.trainable_params)} kind="param" />
      <Readout label="loss, new task" value={fmt(run.loss_new, 2)} kind="grad" />
      <Readout label="loss, old task" value={fmt(run.loss_old, 2)} />
      <Readout
        label="old task, adapter removed"
        value={run.loss_old_without_adapter === undefined
          ? 'no adapter'
          : fmt(run.loss_old_without_adapter, 2)}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Matrices that get an adapter"
      bind:value={where}
      options={Object.keys(WHERE_LABELS).map((value) => ({ value, label: WHERE_LABELS[value] }))}
    />
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
    gap: var(--sp-4) var(--sp-6);
  }
  .panel {
    min-width: 0;
  }
  header {
    margin-bottom: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  h4 {
    margin: 0;
    font: inherit;
    letter-spacing: 0;
    color: var(--text-2);
    font-variation-settings: normal;
  }
  /* B on the left, A on top, their product where the row and the column meet. */
  .product {
    display: grid;
    grid-template-columns: var(--b-width) auto;
    grid-template-rows: var(--b-width) auto;
    gap: var(--sp-1);
    justify-content: start;
  }
  .corner {
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    align-items: flex-end;
    gap: 2px;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.2;
    color: var(--text-2);
  }
  .corner span {
    white-space: nowrap;
  }
  .a {
    align-self: end;
  }
  .slot {
    border: 1px dashed var(--line-strong);
  }
  .a.slot {
    align-self: stretch;
  }
  .delta {
    position: relative;
  }
  .empty {
    margin: 0;
    aspect-ratio: 1;
    border: 1px solid var(--line-strong);
    display: grid;
    place-items: center;
    text-align: center;
    padding: var(--sp-4);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .b {
    display: flex;
    justify-content: flex-end;
  }
  .count {
    margin: var(--sp-2) 0 0;
    min-height: 3em;
    line-height: 1.5;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .sample {
    margin: var(--sp-3) 0 0;
    min-height: 6.5em;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.45;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  .text {
    display: block;
  }
  .who {
    display: block;
    color: var(--text-2);
  }
  .cap {
    display: block;
  }
  .loading {
    margin: 0;
    min-height: 16rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
  /* On a phone the texts wrap differently in each run: keep the play button where it is. */
  @media (max-width: 40rem) {
    .sample {
      min-height: 13.1em;
    }
    .cap {
      min-height: 5.8em;
    }
    .count {
      min-height: 4.2em;
    }
  }
</style>
