<!--
  Wider beams against sampling: the same prompt continued for 60 characters by beam
  search with 1, 2, 4 and 8 beams and by three sampled runs, each scored by the
  log-probability the model gives to the whole continuation. From beam.json.

    <BeamWidths client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Piece, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, type BeamData } from './types';

  let data = $state<BeamData | null>(null);
  let failure = $state<string | null>(null);
  let selected = $state<number | null>(0);

  const rows = $derived(data?.comparison ?? []);
  const name = (row: BeamData['comparison'][number], i: number) =>
    row.kind === 'beam'
      ? row.width === 1
        ? '1 beam (greedy)'
        : `${row.width} beams`
      : `sampled, run ${(row.seed ?? i) + 1}`;
  // A bar is the geometric mean of the probability per character: exp(log p / length). Longer is more likely.
  const items = $derived(
    rows.map((row, i) => ({
      label: name(row, i),
      value: Math.exp(row.log_prob / (data?.length ?? 1)),
    })),
  );
  const row = $derived(rows[selected ?? 0]);

  onMount(() => {
    loadData<BeamData>(LESSON, 'beam')
      .then((loaded) => (data = loaded))
      .catch((error) => (failure = String(error)));
  });
</script>

<Piece
  id="beam-widths"
  title="More probable is not better"
  data="real"
  prompt="Select each row and read its text. Which one would you rather have written: the most probable, or a sampled one?"
  source="lessons/m04_transformer/l06_generation/export.py"
  width="text"
  onreset={() => (selected = 0)}
>
  {#if failure}
    <p class="status">Could not load the comparison: {failure}</p>
  {:else if !data || !row}
    <p class="status">Loading the comparison…</p>
  {:else}
    <div class="widths">
      <p class="legend">
        The probability the model gives to a typical character of the text: the geometric mean, so
        that a higher bar is a more probable text. The sampled runs use temperature {rows.find(
          (r) => r.kind === 'sample',
        )?.temperature ?? 0.8}.
      </p>
      <BarList
        {items}
        kind="prob"
        max={1}
        format={(v) => fmtPct(v, 0)}
        bind:selected
        labelWidth="8.5rem"
        label="Geometric mean of the probability per character of each continuation"
      />
      <div class="sample" aria-live="polite">
        <span class="prompt">{data.prompt}</span>{row.text}
      </div>
    </div>
  {/if}

  {#snippet readout()}
    {#if data && row}
      <Readout
        label="log-probability"
        value={fmt(row.log_prob, 1)}
        hint={`${data.length} characters`}
      />
      <Readout
        label="per character"
        value={fmtPct(Math.exp(row.log_prob / data.length), 0)}
        kind="prob"
      />
      <Readout label="repeated text" value={fmtPct(row.repeat_rate, 0)} />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) var(--sp-4);
    text-align: center;
    color: var(--text-2);
  }
  .widths {
    display: grid;
    gap: var(--sp-4);
    min-width: 0;
  }
  .legend {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .sample {
    min-height: 10rem;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 0.8125rem;
    line-height: 1.5;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .prompt {
    color: var(--c-token);
  }
</style>
