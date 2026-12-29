<!--
  EmbeddingMap: 10,000 real GloVe word vectors, flattened to two dimensions with t-SNE.
  Pick a word and its 8 nearest neighbors light up. The neighbors and their similarities
  are measured in the original 300 dimensions (export.py), not on the map.
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { Piece, Scatter, BarList, Button, Readout, Legend } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON, type GloveMapFile } from './data';

  const K = 8;
  const START = 'king';
  const SUGGESTIONS = ['paris', 'mouse', 'apple', 'guitar', 'january', 'happy'];

  let map = $state<GloveMapFile | null>(null);
  let neighbors = $state<Int16Array | null>(null);
  let similarity = $state<Int8Array | null>(null);
  let failed = $state('');
  let selected = $state<number | null>(null);
  let typed = $state('');
  let missing = $state('');
  let side = $state<HTMLElement>();

  const rows = $derived(new Map(map?.words.map((word, i) => [word, i]) ?? []));

  onMount(() => {
    Promise.all([
      loadData<GloveMapFile>(LESSON, 'glove_map'),
      loadTensors(LESSON, 'glove_neighbors'),
      loadTensors(LESSON, 'glove_neighbor_similarity'),
    ])
      .then(([mapFile, index, sims]) => {
        map = mapFile;
        neighbors = index.index.data as Int16Array;
        similarity = sims.similarity.data as Int8Array;
        selected = mapFile.words.indexOf(START);
      })
      .catch((error: Error) => (failed = error.message));
  });

  const points = $derived(
    map ? map.xy.map(([x, y], i) => ({ x, y, label: (map as GloveMapFile).words[i] })) : [],
  );
  const near = $derived.by(() => {
    if (selected === null || !map || !neighbors || !similarity) return [];
    const out: { index: number; word: string; cosine: number }[] = [];
    for (let j = 0; j < K; j++) {
      const index = neighbors[selected * K + j];
      out.push({ index, word: map.words[index], cosine: similarity[selected * K + j] / 100 });
    }
    return out;
  });
  const highlight = $derived(selected === null ? [] : [selected, ...near.map((n) => n.index)]);
  const links = $derived(
    selected === null ? [] : near.map((n) => [selected as number, n.index] as const),
  );
  const word = $derived(selected !== null && map ? map.words[selected] : '');

  function pick(text: string) {
    const clean = text.trim().toLowerCase();
    if (clean === '') return;
    const index = rows.get(clean);
    if (index === undefined) {
      missing = clean;
      return;
    }
    missing = '';
    typed = '';
    selected = index;
  }

  /** Jump to a neighbor. Its row leaves the list, so the keyboard focus moves to the new first row. */
  async function jump(index: number) {
    selected = index;
    await tick();
    if (document.activeElement !== document.body) return;
    side?.querySelector('button')?.focus({ preventScroll: true });
  }

  function reset() {
    typed = '';
    missing = '';
    selected = rows.get(START) ?? null;
  }
</script>

<Piece
  id="embedding-map"
  title="A map of 10,000 words"
  data="real"
  prompt="Search for paris, then for mouse. Which neighbors did you expect, and which surprise you?"
  source="lessons/m03_text_to_numbers/l02_word_embeddings/export.py"
  onreset={reset}
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !map}
    <p class="status">Loading 10,000 words…</p>
  {:else}
    <div class="layout">
      <div class="map">
        <Scatter
          {points}
          kind="vector"
          axes={false}
          zoomable
          height={440}
          labels="highlight"
          {highlight}
          {links}
          bind:selected
          label="Ten thousand GloVe word vectors placed by t-SNE. The selected word and its nearest neighbors are emphasized."
        />
        <Legend
          items={[
            { kind: 'vector', label: 'a word', mark: 'dot' },
            { kind: 'attention', label: 'link to one of its 8 nearest neighbors', mark: 'line' },
          ]}
        />
        <p class="hint caveat">
          Positions come from t-SNE, a method that keeps close words close when it flattens 300
          dimensions into 2. Its axes mean nothing, and long distances on the map are not reliable.
        </p>
      </div>
      <figure class="side" bind:this={side}>
        {#if selected !== null}
          <figcaption>
            closest to <strong>{word}</strong> in 300 dimensions (cosine similarity)
          </figcaption>
          <BarList
            items={near.map((n) => ({ label: n.word, value: n.cosine }))}
            max={1}
            kind="vector"
            format={(v) => fmt(v, 2)}
            labelWidth="6.5rem"
            onselect={(i) => i !== null && jump(near[i].index)}
            label={`The eight words most similar to ${word}`}
          />
          <p class="hint">Click a neighbor to jump to it.</p>
        {:else}
          <figcaption>Click a dot or search for a word.</figcaption>
        {/if}
      </figure>
    </div>
  {/if}

  {#snippet readout()}
    <Readout label="words on the map" value="10,000" />
    <Readout label="dimensions per word" value="300" hint="drawn in 2" />
    {#if near.length > 0}
      <Readout
        label={`nearest to ${word}`}
        value={`${near[0].word} ${fmt(near[0].cosine, 2)}`}
        kind="vector"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <form
      class="search"
      onsubmit={(event) => {
        event.preventDefault();
        pick(typed);
      }}
    >
      <label>
        <span>Find a word</span>
        <input
          type="text"
          bind:value={typed}
          placeholder="type a word, press Enter"
          autocomplete="off"
          autocapitalize="off"
          spellcheck="false"
        />
      </label>
      <Button type="submit">Find</Button>
      <div class="suggestions">
        {#each SUGGESTIONS as suggestion (suggestion)}
          <Button variant="quiet" type="button" onclick={() => pick(suggestion)}>
            {suggestion}
          </Button>
        {/each}
      </div>
      {#if missing}
        <p class="missing" role="status">
          "{missing}" is not among these 10,000 words. Try a common English word in lower case.
        </p>
      {/if}
    </form>
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .layout {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-4) var(--sp-5);
    align-items: flex-start;
  }
  .map {
    flex: 3 1 26rem;
    min-width: 0;
  }
  .side {
    flex: 1 1 15rem;
    margin: 0;
    min-width: 0;
    font-family: var(--font-mono);
  }
  figcaption {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  figcaption strong {
    color: var(--text);
  }
  .hint {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .caveat {
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .search {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    gap: var(--sp-2) var(--sp-3);
    width: 100%;
  }
  label {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  input {
    width: 14rem;
    max-width: 100%;
    height: 2.25rem;
    padding: 0 var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    color: var(--text);
    font: inherit;
    font-size: var(--fs-0);
  }
  input:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .suggestions {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
  }
  .missing {
    flex-basis: 100%;
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
</style>
