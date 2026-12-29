<!--
  The main piece of the lesson: one real pretraining run, scrubbed through its checkpoints.

  Left: the loss on text the model never trained on, with the three landmarks a table-based model
  reaches. Right: what the model writes at the checkpoint under the cursor (same prompt, same
  dice rolls every time) and its probabilities for the character that follows a fixed context.
  Everything is read from training.json, written by lessons/m05_llms/l01_pretraining/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Readout, Legend, LineChart, BarList, Timeline } from '@kit';
  import type { BarItem, LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount, fmtPct, showWhitespace } from '@core/format';
  import {
    LESSON,
    nearestCheckpoint,
    splitKnown,
    stageOf,
    type Training,
  } from '@lessons/m05_llms/l01_pretraining/training';

  const N_CHECKPOINTS = 16;
  const SECONDS_PER_CHECKPOINT = 0.5;

  let data = $state<Training | null>(null);
  const tl = new Timeline({
    duration: N_CHECKPOINTS * SECONDS_PER_CHECKPOINT,
    steps: N_CHECKPOINTS,
  });

  onMount(async () => {
    data = await loadData<Training>(LESSON, 'training');
  });

  const checkpoints = $derived(data?.checkpoints ?? []);
  const index = $derived(Math.min(tl.step, Math.max(0, checkpoints.length - 1)));
  const now = $derived(checkpoints[index]);
  const maxSteps = $derived(data?.config.max_steps ?? 3000);

  const flat = (y: number): [number, number][] => [
    [0, y],
    [maxSteps, y],
  ];
  const zip = (xs: number[], ys: number[]) => xs.map((x, i) => [x, ys[i]] as [number, number]);

  const series = $derived<LineSeries[]>(
    data
      ? [
          {
            name: 'uniform guess',
            kind: 'neutral',
            dashed: true,
            points: flat(data.baselines.uniform),
          },
          {
            name: 'letter frequencies',
            kind: 'neutral',
            dashed: true,
            points: flat(data.baselines.unigram),
          },
          {
            name: 'previous character',
            kind: 'neutral',
            dashed: true,
            points: flat(data.baselines.bigram),
          },
          { name: 'training text', kind: 'neutral', points: zip(data.eval_steps, data.eval_train) },
          { name: 'unseen text', kind: 'grad', points: zip(data.eval_steps, data.eval_val) },
        ]
      : [],
  );

  // Each dashed line carries its own name: three gray dashes in a legend would look the same.
  const baselineLabels = $derived(
    data
      ? [
          { x: maxSteps, y: data.baselines.uniform, label: 'uniform guess' },
          { x: maxSteps, y: data.baselines.unigram, label: 'letter frequencies' },
          { x: maxSteps, y: data.baselines.bigram, label: 'previous character' },
        ]
      : [],
  );

  const sample = $derived(
    now && data
      ? splitKnown(now.sample.slice(data.prompt.length), shift(now.known_spans, data.prompt.length))
      : [],
  );
  function shift(spans: [number, number][], by: number): [number, number][] {
    return spans.filter(([start]) => start >= by).map(([start, end]) => [start - by, end - by]);
  }

  const right = $derived(data ? data.vocab.indexOf(data.context_next) : -1);
  const bars = $derived<BarItem[]>(
    now && data
      ? data.vocab.map((ch, i) => ({
          label: showWhitespace(ch),
          value: now.probs[i],
          kind: i === right ? 'prob' : 'neutral',
          note: i === right ? 'the character that really follows' : undefined,
        }))
      : [],
  );
  const stage = $derived(now && data ? stageOf(now, data.baselines) : 'random');

  function scrub(x: number | null, dragging: boolean) {
    if (!dragging || x === null || checkpoints.length === 0) return;
    tl.goToStep(nearestCheckpoint(checkpoints, x));
  }
</script>

<Piece
  id="pretraining-run"
  title="One pretraining run, from noise to words"
  data="real"
  prompt="Press play, or step with the arrow keys, and watch at which step the model's text starts to contain words."
  source="lessons/m05_llms/l01_pretraining/train.py"
  grid={false}
  onreset={() => tl.reset()}
>
  <Scene timeline={tl} ready={data !== null} speeds>
    {#snippet children()}
      <div class="panels">
        <section class="panel" aria-label="Loss during training">
          <header>
            <h4>Loss, in nats per character</h4>
          </header>
          <Legend
            items={[
              { kind: 'grad', label: 'unseen text', mark: 'line' },
              { kind: 'neutral', label: 'training text', mark: 'line' },
            ]}
          />
          {#if data && now}
            <LineChart
              label={`Loss on training text and on unseen text over ${maxSteps} training steps, with the loss of three simple baselines as dashed lines`}
              {series}
              xLabel="training step"
              yLabel="loss"
              xDomain={[0, maxSteps]}
              yDomain={[1.2, 4.4]}
              height={370}
              cursor={now.step}
              markers={baselineLabels}
              legend="none"
              dimAfterCursor
              oncursor={scrub}
            />
          {:else}
            <p class="loading">Loading the run…</p>
          {/if}
        </section>

        <section class="panel" aria-label="What the model writes and predicts at this step">
          <header>
            <h4>The model continues “{data?.prompt ?? ''}”</h4>
          </header>
          <p class="sample" aria-live="off">
            {#each sample as run, i (i)}{#if run.known}<span class="known">
                  {run.text}
                </span>{:else}{run.text}{/if}{/each}
          </p>
          <header class="second">
            <h4>After “{data?.context ?? ''}”, the next character is…</h4>
          </header>
          {#if bars.length > 0}
            <BarList
              label={`The model's probabilities for the character after ${data?.context}`}
              items={bars}
              max={1}
              sorted
              limit={5}
              labelWidth="6.5rem"
            />
          {/if}
        </section>
      </div>
    {/snippet}

    {#snippet caption()}
      {#if !data || !now}
        Loading the run…
      {:else if stage === 'random'}
        Step 0. The parameters are random, so all {data.config.vocab_size} characters are about equally
        likely and the loss is {fmt(now.val_loss)}, the cost of a uniform guess.
      {:else if stage === 'frequencies'}
        Step {now.step.toLocaleString('en-US')}. The first thing the model learns is which
        characters are common. Spaces and the letters e, t and o show up; words do not.
      {:else if stage === 'pairs'}
        Step {now.step.toLocaleString('en-US')}. The loss is past what letter frequencies alone give
        ({fmt(data.baselines.unigram)}). The model is learning which character tends to follow
        which.
      {:else if stage === 'words'}
        Step {now.step.toLocaleString('en-US')}. The loss is below {fmt(data.baselines.bigram)}, the
        best a table of character pairs can do, so the model must be using more than one character
        of context.
        {fmtPct(now.word_rate, 0)} of what it writes are real words.
      {:else}
        Step {now.step.toLocaleString('en-US')}. {fmtPct(now.word_rate, 0)} of the words are real. Line
        breaks, and often speaker names, fall where a play puts them. Nobody told the model what a word
        is.
      {/if}
    {/snippet}

    {#snippet position()}
      step {now ? now.step.toLocaleString('en-US') : 0}
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if data && now}
      <Readout
        label="characters read"
        value={fmtCount(now.step * data.config.tokens_per_step)}
        kind="token"
      />
      <Readout label="loss on unseen text" value={fmt(now.val_loss)} kind="grad" />
      <Readout label="real words, 40 samples" value={fmtPct(now.word_rate, 0)} />
      <Readout
        label={`p(“${data.context_next}”)`}
        value={fmtPct(now.probs[right], now.probs[right] > 0.995 ? 1 : 0)}
        kind="prob"
      />
      <Legend items={[{ kind: 'prob', label: 'real word', mark: 'line' }]} />
    {/if}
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
  header.second {
    margin-top: var(--sp-4);
  }
  h4 {
    margin: 0;
    font: inherit;
    letter-spacing: 0;
    color: var(--text-2);
    font-variation-settings: normal;
  }
  .sample {
    margin: 0;
    height: 11.5rem;
    overflow: hidden;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.45;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    color: var(--text-2);
  }
  .known {
    color: var(--text);
    text-decoration: underline;
    text-decoration-color: var(--c-prob);
    text-decoration-thickness: 2px;
    text-underline-offset: 3px;
  }
  .loading {
    margin: 0;
    min-height: 320px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
  @media (max-width: 40rem) {
    .sample {
      height: 15.5rem;
    }
  }
</style>
