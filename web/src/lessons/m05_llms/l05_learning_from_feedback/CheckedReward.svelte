<!--
  Reinforcement learning with a reward that a program checks, on the arithmetic toy prompt.

  Three recorded runs of REINFORCE from dpo.json (verifiable.runs): reward only, reward with a KL
  penalty toward the starting policy, and a start where the right answer is almost never sampled.
  The learner picks a run and scrubs through its 300 steps.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Slider, Readout, LineChart, BarList } from '@kit';
  import type { LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON } from '@lessons/m05_llms/l05_learning_from_feedback/dpo';

  interface Run {
    id: 'plain' | 'with_kl' | 'rare';
    kl_coef: number;
    probs: number[][];
    batch_reward: number[];
    target_probs?: number[];
  }
  interface Verifiable {
    prompt: string;
    answers: string[];
    correct: number[];
    steps: number;
    batch: number;
    runs: Run[];
  }

  const LABELS: Record<Run['id'], string> = {
    plain: 'Reward only',
    with_kl: 'With a KL penalty',
    rare: 'Rare right answer',
  };

  const OUTCOMES: Record<Run['id'], string> = {
    plain: 'Every rewarded answer makes “42” more likely, so the next batch holds more of them.',
    with_kl: 'The pull toward the starting model stops the climb near 80%.',
    rare: '“42” is never sampled, every reward is 0, and there is nothing to learn from.',
  };

  let data = $state<Verifiable | null>(null);
  let chosen = $state<Run['id']>('plain');
  let step = $state(200);

  onMount(async () => {
    const all = await loadData<{ verifiable: Verifiable }>(LESSON, 'dpo');
    data = all.verifiable;
    step = all.verifiable.steps;
  });

  const run = $derived(data?.runs.find((r) => r.id === chosen));
  const right = $derived(data ? data.correct.indexOf(1) : 0);
  const now = $derived(run?.probs[Math.min(step, run.probs.length - 1)] ?? []);
  const options = $derived((data?.runs ?? []).map((r) => ({ value: r.id, label: LABELS[r.id] })));
  const series = $derived<LineSeries[]>(
    run
      ? [
          ...(run.target_probs
            ? [
                {
                  name: 'balance point',
                  kind: 'neutral' as const,
                  dashed: true,
                  points: [
                    [0, run.target_probs[right]],
                    [run.probs.length - 1, run.target_probs[right]],
                  ] as [number, number][],
                },
              ]
            : []),
          {
            name: 'probability of the right answer',
            kind: 'prob' as const,
            points: run.probs.map((p, i) => [i, p[right]] as [number, number]),
          },
        ]
      : [],
  );
  // How many of the sampled answers so far the checker accepted.
  const rewarded = $derived(
    run && data
      ? Math.round(run.batch_reward.slice(0, step).reduce((sum, r) => sum + r, 0) * data.batch)
      : 0,
  );
</script>

<Piece
  id="checked-reward"
  title="A reward that a program checks"
  data="illustrative"
  prompt="Pick “Rare right answer”, where “42” starts at 0.0004%. How many of the 9,600 tries get the reward?"
  source="lessons/m05_llms/l05_learning_from_feedback/rewards.py"
  width="text"
  grid={false}
  onreset={() => {
    chosen = 'plain';
    step = data?.steps ?? 200;
  }}
>
  {#if data && run}
    <p class="task">
      Prompt: <b>{data.prompt}</b> The checker gives reward 1 to “{data.answers[right]}” and 0 to
      everything else.
    </p>
    <LineChart
      label={`Probability of the right answer over ${data.steps} steps of policy-gradient training`}
      {series}
      xLabel="training step"
      yLabel="probability"
      yDomain={[0, 1]}
      yFormat={(v) => fmtPct(v, 0)}
      height={220}
      cursor={step}
      oncursor={(x, dragging) => {
        if (dragging && x !== null) step = Math.round(x);
      }}
      legend="legend"
    />
    <p class="outcome">{OUTCOMES[chosen]}</p>
    <p class="key">Bar: probability at step {step}. Outline: at step 0.</p>
    <BarList
      label={`The policy's probability for each answer at step ${step}`}
      items={data.answers.map((answer, i) => ({
        label: answer,
        value: now[i],
        kind: i === right ? 'prob' : 'neutral',
        note: i === right ? 'the checker accepts this one' : undefined,
      }))}
      max={1}
      format={(v) => fmtPct(v, v < 0.001 ? 4 : 1)}
      compare={run.probs[0]}
      compareLabel="at step 0"
      labelWidth="9rem"
    />
  {:else}
    <p class="loading">Loading the runs…</p>
  {/if}

  {#snippet readout()}
    {#if data && run}
      <Readout label="step" value={String(step)} />
      <Readout
        label={`p(“${data.answers[right]}”)`}
        value={fmtPct(now[right], now[right] < 0.001 ? 4 : 1)}
        kind="prob"
      />
      <Readout label="answers tried" value={(step * data.batch).toLocaleString('en-US')} />
      <Readout label="rewarded" value={rewarded.toLocaleString('en-US')} />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented label="Run" bind:value={chosen} {options} />
    <Slider
      label="Training step"
      bind:value={step}
      min={0}
      max={data?.steps ?? 200}
      step={1}
      format={(v) => String(v)}
      width="14rem"
    />
  {/snippet}
</Piece>

<style>
  .task {
    margin: 0 0 var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text-2);
  }
  .task b {
    font-family: var(--font-mono);
    font-weight: 600;
    color: var(--text);
  }
  .outcome {
    margin: var(--sp-3) 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .key {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .loading {
    margin: 0;
    min-height: 20rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
