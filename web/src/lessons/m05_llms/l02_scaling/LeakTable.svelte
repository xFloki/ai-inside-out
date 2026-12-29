<!--
  The contamination experiment: one exam of 200 passages, four training runs. In three of them,
  the first 100 passages were pasted into the training text (once, four times, or four times in
  lowercase). The bars compare the score on the leaked half with the score on the other half; the
  readouts say how many leaked passages a check for copied text finds.
  Everything is read from contamination.json, written by lessons/m05_llms/l02_scaling/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, BarList, Segmented } from '@kit';
  import type { BarItem } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, leakGain, type Contamination } from '@lessons/m05_llms/l02_scaling/scaling';

  let data = $state<Contamination | null>(null);
  let index = $state(0);

  onMount(async () => {
    data = await loadData<Contamination>(LESSON, 'contamination');
  });

  const run = $derived(data?.runs[index]);
  const items = $derived<BarItem[]>(
    run
      ? [
          {
            label: 'half that leaks',
            value: run.leaked_score,
            kind: 'prob',
            note: 'the 100 passages pasted into the training text (none in the clean run)',
          },
          { label: 'other half', value: run.other_score, kind: 'neutral' },
        ]
      : [],
  );
</script>

<Piece
  id="leak-table"
  title="An exam that leaked into the training text"
  data="real"
  prompt="Compare “clean” with “leaked four times”, then look at what the copy check finds in the lowercased run."
  source="lessons/m05_llms/l02_scaling/contamination.py"
  width="text"
  onreset={() => (index = 0)}
>
  {#if data && run}
    <BarList
      label={`Share of next characters guessed right, run "${run.name}": half that leaks ${fmtPct(run.leaked_score, 1)}, other half ${fmtPct(run.other_score, 1)}`}
      {items}
      max={0.65}
      labelWidth="9rem"
    />
  {:else}
    <p class="loading">Loading four training runs…</p>
  {/if}

  {#snippet readout()}
    {#if data && run}
      <Readout
        label="half that leaks, against the clean run"
        value={`${leakGain(run, data.runs[0]) >= 0 ? '+' : ''}${leakGain(run, data.runs[0]).toFixed(1)} points`}
        kind="prob"
      />
      <Readout
        label="copy check finds"
        value={`${run.flagged_leaked} of ${data.leaked}`}
        hint={`runs of ${data.ngram} characters`}
      />
      <Readout label="whole exam" value={fmtPct(run.score, 1)} />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Training text"
      options={(data?.runs ?? []).map((r, i) => ({ value: i, label: r.name }))}
      bind:value={index}
    />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 200px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
