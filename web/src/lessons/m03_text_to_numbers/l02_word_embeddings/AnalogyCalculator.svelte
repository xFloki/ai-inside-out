<!--
  AnalogyCalculator: "a is to b as c is to ?" on the real GloVe vectors, computed in the
  browser (vectors.ts): take b - a + c and list the words closest to that point.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, BarList, Button, Toggle, Readout } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmt } from '@core/format';
  import { analogyQuery, best, cosineToAll, prepare, type Embeddings } from './vectors';
  import { LESSON, type GloveMapFile } from './data';

  const PRESETS: [string, string, string][] = [
    ['man', 'woman', 'king'],
    ['france', 'paris', 'japan'],
    ['walk', 'walked', 'go'],
    ['big', 'bigger', 'small'],
    ['car', 'cars', 'child'],
    ['france', 'french', 'germany'],
  ];

  let table = $state<Embeddings | null>(null);
  let failed = $state('');
  let a = $state(PRESETS[0][0]);
  let b = $state(PRESETS[0][1]);
  let c = $state(PRESETS[0][2]);
  let leaveOut = $state(true);

  onMount(() => {
    Promise.all([loadData<GloveMapFile>(LESSON, 'glove_map'), loadTensors(LESSON, 'glove_vectors')])
      .then(([map, tensors]) => {
        const { data, shape } = tensors.vectors;
        table = prepare(map.words, data as Int8Array, shape[1]);
      })
      .catch((error: Error) => (failed = error.message));
  });

  const clean = (word: string) => word.trim().toLowerCase();
  const unknown = $derived(
    table ? [a, b, c].map(clean).filter((word) => !(table as Embeddings).row.has(word)) : [],
  );
  const answers = $derived.by(() => {
    if (!table || unknown.length > 0) return [];
    const [ia, ib, ic] = [a, b, c].map((word) => table!.row.get(clean(word)) as number);
    const scores = cosineToAll(table, analogyQuery(table, ia, ib, ic));
    return best(table, scores, 6, leaveOut ? new Set([ia, ib, ic]) : new Set());
  });

  function load(preset: [string, string, string]) {
    [a, b, c] = preset;
  }
  function reset() {
    load(PRESETS[0]);
    leaveOut = true;
  }
</script>

<Piece
  id="analogy-calculator"
  title="Arithmetic on words"
  data="real"
  prompt="Run man, woman, king. Then switch off “Leave out the input words” and see what wins."
  source="lessons/m03_text_to_numbers/l02_word_embeddings/word2vec.py"
  onreset={reset}
>
  <div class="equation">
    <label><span>a</span><input bind:value={a} autocapitalize="off" spellcheck="false" /></label>
    <span class="op">is to</span>
    <label><span>b</span><input bind:value={b} autocapitalize="off" spellcheck="false" /></label>
    <span class="op">as</span>
    <label><span>c</span><input bind:value={c} autocapitalize="off" spellcheck="false" /></label>
    <span class="op">is to ?</span>
  </div>
  <p class="formula">
    words closest to <code>{clean(b) || 'b'} − {clean(a) || 'a'} + {clean(c) || 'c'}</code>
  </p>

  {#if failed}
    <p class="status">{failed}</p>
  {:else if !table}
    <p class="status">Loading the vectors (3 MB)…</p>
  {:else if unknown.length > 0}
    <p class="status">
      Not among the 10,000 words: {unknown.map((word) => `"${word}"`).join(', ')}.
    </p>
  {:else}
    <BarList
      items={answers.map((s, i) => ({
        label: s.word,
        value: Math.max(0, s.cosine),
        kind: i === 0 ? ('vector' as const) : ('neutral' as const),
      }))}
      max={1}
      format={(v) => fmt(v, 2)}
      labelWidth="7rem"
      label="The six words closest to the point b minus a plus c, by cosine similarity"
    />
  {/if}

  {#snippet readout()}
    {#if answers.length > 0}
      <Readout label="answer" value={answers[0].word} kind="vector" large />
      <Readout label="cosine to b − a + c" value={fmt(answers[0].cosine, 2)} />
      <Readout label="runner-up" value={`${answers[1].word} ${fmt(answers[1].cosine, 2)}`} />
    {/if}
  {/snippet}

  {#snippet controls()}
    <div class="controls">
      <div class="presets">
        <span class="presets-label">Try</span>
        {#each PRESETS as preset (preset.join())}
          <Button variant="quiet" onclick={() => load(preset)}>
            {preset[0]} → {preset[1]}, {preset[2]} → ?
          </Button>
        {/each}
      </div>
      <Toggle
        label="Leave out the input words"
        checked={leaveOut}
        onchange={(on) => (leaveOut = on)}
      />
    </div>
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
  .equation {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    gap: var(--sp-2) var(--sp-3);
    font-family: var(--font-mono);
  }
  label {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  input {
    width: 8.5rem;
    height: 2.25rem;
    padding: 0 var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    color: var(--text);
    font: inherit;
    font-size: var(--fs-1);
  }
  input:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .op {
    padding-bottom: 0.55rem;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  @media (max-width: 30rem) {
    .equation {
      display: grid;
      grid-template-columns: 1fr;
      align-items: start;
    }
    .op {
      padding-bottom: 0;
    }
    input {
      width: 100%;
    }
  }
  .formula {
    margin: var(--sp-3) 0 var(--sp-4);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .formula code {
    color: var(--c-vector);
    font-size: var(--fs-0);
    background: none;
  }
  .controls {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    width: 100%;
  }
  .presets {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2);
  }
  .presets-label {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
</style>
