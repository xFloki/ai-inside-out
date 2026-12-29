<!--
  Think longer or vote more? Accuracy against the number of tokens the model
  writes per question, for each thinking budget, as 1 to 25 sampled chains vote.

  Data: budget.json from lessons/m05_llms/l05_reasoning/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Readout, LineChart, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, tokensWritten, type BudgetData } from './budget';

  let budget = $state<BudgetData | null>(null);
  let chosen = $state(2);

  onMount(async () => {
    budget = await loadData<BudgetData>(LESSON, 'budget');
  });

  // Budgets 5 and 11 are already at 99% or more with one chain: nothing left for a vote to fix.
  const shown = $derived((budget?.budgets ?? []).filter((b) => b.thinking_tokens <= 3));
  const options = $derived(
    shown.map((b) => ({ value: b.thinking_tokens, label: `${b.thinking_tokens}` })),
  );
  const series = $derived<LineSeries[]>(
    budget
      ? shown
          .map((b) => ({
            name: `${b.thinking_tokens} thinking`,
            kind: b.thinking_tokens === chosen ? ('prob' as const) : ('neutral' as const),
            dashed: b.thinking_tokens !== chosen,
            points: budget!.voters.map(
              (n, i) => [tokensWritten(b.thinking_tokens, n), b.votes[i]] as [number, number],
            ),
          }))
          .sort((a, b) => Number(a.kind === 'prob') - Number(b.kind === 'prob'))
      : [],
  );
  const row = $derived(shown.find((b) => b.thinking_tokens === chosen));
  const last = $derived(budget ? budget.voters.length - 1 : 0);
</script>

<Piece
  id="vote-or-think"
  title="Think longer, or vote more?"
  data="real"
  prompt="Pick 2 thinking tokens and follow the line to 25 voters. Then compare with one chain of 3."
  source="lessons/m05_llms/l05_reasoning/export.py"
  width="text"
  grid={false}
  onreset={() => (chosen = 2)}
>
  {#if budget}
    <LineChart
      label="Accuracy against tokens written per question, as more sampled chains vote, for four thinking budgets"
      {series}
      xLabel="tokens written per question (log scale)"
      yLabel="accuracy"
      logX
      xDomain={[0.85, 120]}
      yDomain={[0, 1.06]}
      yFormat={(v) => fmtPct(v, 0)}
      height={280}
      showPoints
      legend="direct"
    />
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet readout()}
    {#if budget && row}
      <Readout
        label="1 sampled chain"
        hint={`${tokensWritten(chosen, 1)} tokens`}
        value={fmtPct(row.votes[0], 1)}
        kind="prob"
      />
      <Readout
        label={`${budget.voters[last]} chains vote`}
        hint={`${tokensWritten(chosen, budget.voters[last])} tokens`}
        value={fmtPct(row.votes[last], 1)}
        kind="prob"
      />
      <Readout
        label="1 greedy chain"
        hint={`${tokensWritten(chosen, 1)} tokens, not plotted`}
        value={fmtPct(row.greedy['3'], 1)}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented label="Thinking tokens per chain" bind:value={chosen} {options} />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 280px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
