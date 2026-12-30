<!--
  Inside the file: the 56.8 billion numbers of Qwen4-35B-A3B, grouped by what they do.

  Data: qwen4.json from lessons/m04_transformer/l09_read_a_model/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, BarList, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, QWEN4_NOTES, type Qwen4File } from './lines';

  let file = $state.raw<Qwen4File | null>(null);
  let failed = $state('');
  let picked = $state(1);

  onMount(() => {
    loadData<Qwen4File>(LESSON, 'qwen4')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const group = $derived(file?.groups[picked]);
  const note = $derived(group ? QWEN4_NOTES[group.id] : null);
  const billions = (v: number) => `${(v / 1e9).toFixed(v < 1e10 ? 2 : 1)} B`;
</script>

<Piece
  id="inside-the-file"
  title="What fills the file of a “35B” model"
  data="real"
  prompt="Click the bars from the top. Which one explains why the file is so much larger than the name says?"
  source="lessons/m04_transformer/l09_read_a_model/weight_file.py"
  grid={false}
  onreset={() => (picked = 1)}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file || !group || !note}
    <p class="status">Loading the table of contents…</p>
  {:else}
    <div class="panels">
      <BarList
        label="Numbers in the weight file of Qwen4-35B-A3B by what they do"
        items={file.groups.map((g) => ({ label: g.label, value: g.numbers }))}
        kind="param"
        format={billions}
        labelWidth="11rem"
        selected={picked}
        onselect={(index) => (picked = index ?? picked)}
      />
      <div class="about" aria-live="polite">
        <h4>{group.label}</h4>
        <p>{note.text}</p>
        {#if note.lines.length}
          <p class="lines">
            {#each note.lines as line (line)}
              <span>{line}: {file.config[line].toLocaleString('en-US')}</span>
            {/each}
          </p>
        {/if}
        <p class="tensor">
          Largest matrix: {group.largest.shape
            .map((s) => s.toLocaleString('en-US'))
            .join(' × ')}{group.largest.count > 1 ? `, ${group.largest.count} times` : ''}
        </p>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    <Readout
      label="numbers in the file"
      value={file ? billions(file.total) : '–'}
      kind="param"
      large
    />
    <Readout
      label="this group"
      value={file && group ? billions(group.numbers) : '–'}
      hint={file && group ? fmtPct(group.numbers / file.total, 0) : undefined}
      kind="param"
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .panels {
    display: grid;
    gap: var(--sp-4);
  }
  .about {
    min-height: 9.5rem;
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  .about p {
    margin: 0 0 var(--sp-2);
    max-width: 44rem;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--text);
  }
  .about .lines {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .lines span {
    padding: 0.1em 0.5em;
    border: 1px solid var(--c-param);
    border-radius: var(--r-chip);
  }
  .about .tensor {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
</style>
