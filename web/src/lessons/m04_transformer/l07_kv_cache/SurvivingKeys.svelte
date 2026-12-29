<!--
  SurvivingKeys: the model has read one text; you edit it. Every cell is one letter in one block of
  the trained GPT. It lights up when the key and the value stored there are still right.

  The model runs in the browser. `survive.test.ts` compares the grid with Python (edits.json).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Goal, Legend, Piece, Readout, Segmented, TextField } from '@kit';
  import { loadData } from '@core/data';
  import { GPT, loadWeights, showChar, type GPTConfig } from '@lessons/m04_transformer/_shared/gpt';
  import { blockInputs, reusable, surviving } from './survive';

  const GPT_LESSON = 'm04_transformer/l05_build_a_gpt';
  const BEFORE = 'To be, or not to be';
  const MAX = 24;
  const EDITS = [
    { value: 'To be, or not to be,', label: 'add one' },
    { value: 'To me, or not to be', label: 'change one' },
    { value: 'o be, or not to be', label: 'drop the first' },
  ];

  let gpt = $state.raw<GPT | null>(null);
  let failed = $state(false);
  let text = $state(EDITS[0].value);

  onMount(async () => {
    try {
      const info = await loadData<{
        config: GPTConfig;
        vocab: string[];
        checkpoints: { name: string }[];
      }>(GPT_LESSON, 'model');
      const name = info.checkpoints[info.checkpoints.length - 1].name;
      gpt = new GPT(info.config, info.vocab, await loadWeights(GPT_LESSON, name));
    } catch {
      failed = true;
    }
  });

  const before = $derived(gpt?.encode(BEFORE) ?? []);
  const after = $derived(gpt?.encode(text).slice(0, MAX) ?? []);
  const old = $derived(gpt ? blockInputs(gpt, before) : []);
  const same = $derived(gpt ? surviving(old, blockInputs(gpt, after)) : []);
  const kept = $derived(reusable(before, after));
  const letters = $derived(gpt ? Array.from(gpt.decode(after), showChar) : []);
  const oldLetters = Array.from(BEFORE, showChar);
  const columns = $derived(Math.max(oldLetters.length, letters.length, 1));
</script>

<Piece
  id="surviving-keys"
  title="What is still true after an edit?"
  data="real"
  prompt="Try the three edits. Then change the text yourself: which letters must be read again?"
  source="lessons/m04_transformer/l07_kv_cache/kv_cache.py"
  onreset={() => (text = EDITS[0].value)}
  grid={false}
>
  {#if gpt}
    <div class="table" style:--n={columns}>
      <span class="name">before</span>
      {#each { length: columns } as _, t (t)}
        <span class="letter is-old">{oldLetters[t] ?? ''}</span>
      {/each}
      <span class="name">now</span>
      {#each { length: columns } as _, t (t)}
        <span class="letter" class:is-cut={t === kept && t < letters.length}>
          {letters[t] ?? ''}
        </span>
      {/each}
      {#each same as row, block (block)}
        <span class="name">block {block + 1}</span>
        {#each { length: columns } as _, t (t)}
          <span
            class="cell"
            class:is-none={t >= row.length}
            class:is-same={row[t]}
            class:is-new={t >= before.length}
            class:is-cut={t === kept && t < letters.length}
          ></span>
        {/each}
      {/each}
    </div>
    <p class="sr-only" aria-live="polite">
      {#each same as row, block (block)}
        Block {block + 1}: {row.filter(Boolean).length} of {row.length} letters keep their key and value.
      {/each}
    </p>
    <Legend
      items={[
        { kind: 'vector', label: 'key and value as before' },
        { kind: 'neutral', label: 'different now' },
        { kind: 'token', label: 'a new letter' },
      ]}
    />
  {:else}
    <p class="loading">
      {failed ? 'The model did not load. Reload the page to try again.' : 'Loading the model…'}
    </p>
  {/if}

  {#snippet readout()}
    <Readout label="kept" value={gpt ? `${kept}` : '–'} hint="letters" kind="vector" />
    <Readout
      label="to read"
      value={gpt ? `${after.length - kept}` : '–'}
      hint="letters, from the line on"
    />
    <Goal
      id="read-five-again"
      label="Edit the text so that exactly 5 letters have to be read."
      met={gpt !== null && after.length - kept === 5}
      success="Everything from the first difference to the end is read again, whether you changed it or not."
    />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Edit" options={EDITS} bind:value={text} />
    <TextField label="The text now" bind:value={text} maxlength={MAX} width="18rem" />
  {/snippet}
</Piece>

<style>
  .table {
    display: grid;
    grid-template-columns: 3.6rem repeat(var(--n), minmax(0, 1.9rem));
    gap: 3px 2px;
    align-items: center;
    margin-bottom: var(--sp-4);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .name {
    color: var(--text-2);
    white-space: nowrap;
  }
  .letter {
    text-align: center;
    color: var(--text);
    font-size: var(--fs-0);
    line-height: 1.6;
  }
  .letter.is-old {
    color: var(--text-2);
  }
  .cell {
    height: 1.4rem;
    border-radius: 3px;
    outline: 1px dashed var(--c-neutral);
    outline-offset: -1px;
    background: color-mix(in srgb, var(--c-neutral) 35%, transparent);
  }
  .cell.is-same {
    outline: 0;
    background: var(--c-vector);
  }
  .cell.is-new {
    outline: 0;
    background: var(--c-token);
  }
  .cell.is-none {
    visibility: hidden;
  }
  .is-cut {
    position: relative;
  }
  .is-cut::before {
    content: '';
    position: absolute;
    inset: -3px auto -3px -2px;
    width: 2px;
    background: var(--text);
  }
  .loading {
    margin: 0;
    min-height: 12rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
  @media (max-width: 40rem) {
    .table {
      grid-template-columns: 3.5rem repeat(var(--n), minmax(0, 1fr));
      gap: 2px 1px;
    }
    .letter {
      font-size: var(--fs-00);
    }
  }
</style>
