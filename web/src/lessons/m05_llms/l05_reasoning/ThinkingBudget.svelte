<!--
  The shell game played by the small GPT trained in this lesson. The learner
  sets how many positions the model may write down before it answers (its
  thinking budget) and whether one chain answers or nine sampled chains vote,
  and sees what the model wrote on a real problem next to the ball's true path.

  Data: budget.json and examples.json from lessons/m05_llms/l05_reasoning/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Button, Readout, Legend, LineChart, ElementSize } from '@kit';
  import type { LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import {
    LESSON,
    checkpoints,
    majorityVote,
    tally,
    tokensWritten,
    type BudgetData,
    type ExamplesData,
  } from './budget';

  const VOTERS = 9;

  let budget = $state<BudgetData | null>(null);
  let examples = $state<ExamplesData | null>(null);
  let thinking = $state(0);
  let who = $state<'one' | 'vote'>('one');
  const voting = $derived(who === 'vote');
  // Problem 3 is the first one the model gets wrong at budgets 0, 1 and 2 and right from 3 on.
  const FIRST_PROBLEM = 2;
  let problem = $state(FIRST_PROBLEM);

  onMount(async () => {
    [budget, examples] = await Promise.all([
      loadData<BudgetData>(LESSON, 'budget'),
      loadData<ExamplesData>(LESSON, 'examples'),
    ]);
  });

  function reset() {
    thinking = 0;
    who = 'one';
    problem = FIRST_PROBLEM;
  }

  const row = $derived(budget?.budgets.find((b) => b.thinking_tokens === thinking));
  const example = $derived(examples?.examples[problem]);
  const chains = $derived(example?.chains[String(thinking)]);
  const marks = $derived(row && budget ? checkpoints(row.stride, budget.n_swaps) : []);
  const truth = $derived(example ? example.positions[example.positions.length - 1] : 0);
  const sampledAnswers = $derived(chains ? chains.sampled.map((c) => c[c.length - 1]) : []);
  const answer = $derived(
    chains ? (voting ? majorityVote(sampledAnswers) : chains.greedy[chains.greedy.length - 1]) : 0,
  );
  const counts = $derived(budget ? tally(sampledAnswers, budget.n_cups) : []);
  const voteColumn = $derived(budget?.voters.indexOf(VOTERS) ?? 0);
  const accuracy = $derived(row && budget ? (voting ? row.votes[voteColumn] : row.greedy['3']) : 0);

  // ── The picture: one lane per cup, one column per swap ──
  const box = new ElementSize(560, 250);
  const PAD = { top: 26, right: 34, bottom: 8, left: 52 };
  const LANE = 34;
  const nCups = $derived(budget?.n_cups ?? 5);
  const nSwaps = $derived(budget?.n_swaps ?? 12);
  const height = $derived(PAD.top + LANE * nCups + PAD.bottom);
  const colW = $derived((box.width - PAD.left - PAD.right) / nSwaps);
  const cx = (k: number) => PAD.left + k * colW; // after k swaps
  const cy = (cup: number) => PAD.top + LANE * (cup - 0.5);
  const path = $derived(
    example
      ? [example.start, ...example.positions].map((cup, k) => `${cx(k)},${cy(cup)}`).join(' ')
      : '',
  );

  const options = $derived(
    (budget?.budgets ?? []).map((b) => ({
      value: b.thinking_tokens,
      label: `${b.thinking_tokens}`,
    })),
  );
  const series = $derived<LineSeries[]>(
    budget
      ? [...budget.depths]
          .sort((a, b) => a - b)
          .map((depth) => ({
            name: `${depth} block${depth > 1 ? 's' : ''}${voting && depth === 3 ? ', voting' : ''}`,
            kind: depth === 3 ? ('prob' as const) : ('neutral' as const),
            dashed: depth !== 3,
            points: budget!.budgets.map(
              (b, i) =>
                [i, voting && depth === 3 ? b.votes[voteColumn] : b.greedy[String(depth)]] as [
                  number,
                  number,
                ],
            ),
          }))
      : [],
  );
  const budgetIndex = $derived(
    budget?.budgets.findIndex((b) => b.thinking_tokens === thinking) ?? 0,
  );
</script>

<Piece
  id="thinking-budget"
  title="The shell game, with a thinking budget"
  data="real"
  prompt="The model answers with no thinking and guesses. Set thinking tokens to 3, then to 11."
  source="lessons/m05_llms/l05_reasoning/export.py"
  grid={false}
  onreset={reset}
>
  {#if budget && example && chains && row}
    <div class="panels">
      <section class="panel" aria-label="One problem and what the model wrote">
        <header>
          <h4>Problem {problem + 1}: follow the ball</h4>
          <p class="note">ball starts under cup {example.start}</p>
        </header>
        <div use:box.observe>
          <svg
            width={box.width}
            {height}
            role="img"
            aria-label={`Five cups and ${nSwaps} swaps. The ball starts under cup ${example.start} and ends under cup ${truth}. The model answers cup ${answer}.`}
          >
            {#each Array.from({ length: nCups }, (_, i) => i + 1) as cup (cup)}
              <line class="lane" x1={cx(0)} x2={cx(nSwaps)} y1={cy(cup)} y2={cy(cup)} />
              <text class="tick" x={PAD.left - 12} y={cy(cup) + 4} text-anchor="end">
                cup {cup}
              </text>
            {/each}
            {#each example.swaps as [i, j], k (k)}
              <text class="tick" x={cx(k + 0.5)} y={14} text-anchor="middle">{k + 1}</text>
              <line class="swap" x1={cx(k + 0.5)} x2={cx(k + 0.5)} y1={cy(i)} y2={cy(j)} />
              <circle class="swap-end" cx={cx(k + 0.5)} cy={cy(i)} r="3" />
              <circle class="swap-end" cx={cx(k + 0.5)} cy={cy(j)} r="3" />
            {/each}
            <polyline class="truth" points={path} />
            <circle class="ball" cx={cx(0)} cy={cy(example.start)} r="6" />
            <circle class="ball" cx={cx(nSwaps)} cy={cy(truth)} r="6" />

            {#if voting}
              {#each counts as count, cup (cup)}
                {#if cup > 0 && count > 0}
                  <circle
                    class="vote"
                    class:is-wrong={cup !== truth}
                    cx={cx(nSwaps) + 14}
                    cy={cy(cup)}
                    r="4"
                  />
                  <text class="votes" x={cx(nSwaps) + 22} y={cy(cup) + 4}>{count}</text>
                {/if}
              {/each}
            {:else}
              {#each chains.greedy as cup, t (t)}
                {@const right = cup === example.positions[marks[t] - 1]}
                {@const last = t === chains.greedy.length - 1}
                <g class="written" class:is-wrong={!right} class:is-answer={last}>
                  <circle cx={cx(marks[t])} cy={cy(cup)} r={last ? 11 : 9} />
                  {#if !right}
                    <path
                      d={`M${cx(marks[t]) - 4},${cy(cup) - 4} l8,8 m0,-8 l-8,8`}
                      aria-hidden="true"
                    />
                  {/if}
                </g>
              {/each}
            {/if}
          </svg>
        </div>
        <p class="verdict" aria-live="polite">
          {#if voting}
            {VOTERS} sampled chains vote: cup {answer} wins with {counts[answer]} of {VOTERS}.
          {:else if thinking === 0}
            The model wrote one token, its answer: cup {answer}.
          {:else}
            The model wrote {thinking} position{thinking > 1 ? 's' : ''}, then its answer: cup {answer}.
          {/if}
          {answer === truth ? 'Correct.' : `Wrong: the ball is under cup ${truth}.`}
        </p>
        <Legend
          items={[
            { kind: 'token', label: "the ball's real path", mark: 'line' },
            {
              kind: 'prob',
              label: voting ? 'votes for the right cup' : 'written by the model, right',
              mark: 'dot',
            },
            {
              kind: 'grad',
              label: voting ? 'votes for a wrong cup' : 'written by the model, wrong (×)',
              mark: 'dot',
            },
          ]}
        />
      </section>

      <section class="panel" aria-label="Accuracy for every thinking budget">
        <header>
          <h4>Accuracy on {budget.n_problems.toLocaleString('en-US')} new problems</h4>
          <p class="note">
            {voting
              ? `3 blocks: ${VOTERS} chains vote; others: one greedy chain`
              : 'one greedy chain, by model depth'}
          </p>
        </header>
        <LineChart
          label="Accuracy against the number of thinking tokens, for models with 1, 2 and 3 blocks"
          {series}
          xLabel="thinking tokens"
          yLabel="accuracy"
          yDomain={[0, 1.06]}
          xDomain={[-0.12, budget.budgets.length - 0.88]}
          xTicks={budget.budgets.map((_, i) => i)}
          xFormat={(i) => `${budget?.budgets[Math.round(i)]?.thinking_tokens ?? ''}`}
          yFormat={(v) => fmtPct(v, 0)}
          height={250}
          showPoints
          cursor={budgetIndex}
          markers={[
            { x: 0, y: budget.chance, label: 'guess 20%', kind: 'neutral' },
            {
              x: 2,
              y: voting ? budget.budgets[2].votes[voteColumn] : budget.budgets[2].greedy['3'],
              label: '3 blocks',
              kind: 'prob',
            },
            { x: 3, y: budget.budgets[3].greedy['2'], label: '2 blocks', kind: 'neutral' },
            { x: 3, y: budget.budgets[3].greedy['1'], label: '1 block', kind: 'neutral' },
          ]}
          legend="none"
        />
      </section>
    </div>
  {:else}
    <p class="loading">Loading the model's answers…</p>
  {/if}

  {#snippet readout()}
    {#if budget && row}
      <Readout
        label="accuracy"
        hint={voting ? `${VOTERS} sampled chains vote` : 'one greedy chain, 3 blocks'}
        value={fmtPct(accuracy, 1)}
        kind="prob"
        large
      />
      <Readout
        label="tokens written per question"
        value={`${tokensWritten(thinking, voting ? VOTERS : 1)}`}
      />
      <Readout label="swaps per written token" value={`${row.stride}`} />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented label="Thinking tokens before the answer" bind:value={thinking} {options} />
    <Segmented
      label="Who answers"
      bind:value={who}
      options={[
        { value: 'one', label: 'one greedy chain' },
        { value: 'vote', label: `${VOTERS} chains vote` },
      ]}
    />
    <Button
      variant="quiet"
      onclick={() => (problem = (problem + 1) % (examples?.examples.length ?? 1))}
    >
      Next problem
    </Button>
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
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: baseline;
    gap: 0 var(--sp-3);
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
  .note {
    margin: 0;
    color: var(--text-3);
  }
  svg {
    display: block;
  }
  .lane {
    stroke: var(--grid-strong);
  }
  .tick {
    font-family: var(--font-mono);
    font-size: 11px;
    fill: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .swap {
    stroke: var(--text-3);
    stroke-width: 1.5;
  }
  .swap-end {
    fill: var(--text-3);
  }
  .truth {
    fill: none;
    stroke: var(--c-token);
    stroke-width: 2.5;
    stroke-linejoin: round;
    stroke-linecap: round;
  }
  .ball {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .written circle {
    fill: color-mix(in oklab, var(--c-prob) 22%, transparent);
    stroke: var(--c-prob);
    stroke-width: 2;
  }
  .written.is-answer circle {
    stroke-width: 3;
  }
  .written.is-wrong circle {
    fill: color-mix(in oklab, var(--c-grad) 22%, transparent);
    stroke: var(--c-grad);
  }
  .written path {
    fill: none;
    stroke: var(--c-grad);
    stroke-width: 2;
    stroke-linecap: round;
  }
  .votes {
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    fill: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .vote {
    fill: var(--c-prob);
  }
  .vote.is-wrong {
    fill: var(--c-grad);
  }
  .verdict {
    margin: var(--sp-2) 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .loading {
    margin: 0;
    min-height: 280px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
