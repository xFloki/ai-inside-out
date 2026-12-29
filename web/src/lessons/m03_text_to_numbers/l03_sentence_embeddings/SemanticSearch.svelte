<!--
  SemanticSearch: the same question answered two ways over 144 sentences. "By meaning"
  compares sentence vectors from all-MiniLM-L6-v2 (computed by export.py; the dot products
  run here, in search.ts). "By shared words" counts the words two texts have in common.
  The map places the sentences with t-SNE; any dot can become the query.
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { Piece, Scatter, Readout, Legend, Button } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmt } from '@core/format';
  import { keywordScores, semanticScores, top } from './search';
  import { LESSON, type CorpusFile, type Hit, type QueriesFile } from './data';

  const K = 5;

  let corpus = $state<CorpusFile | null>(null);
  let prepared = $state<QueriesFile['queries']>([]);
  let corpusVectors = $state<Float32Array | null>(null);
  let queryVectors = $state<Float32Array | null>(null);
  let failed = $state('');
  /** A prepared query (0 and up) or, when `sentence` is set, a corpus sentence used as the query. */
  let preset = $state(0);
  let sentence = $state<number | null>(null);
  let columns = $state<HTMLElement>();

  onMount(() => {
    Promise.all([
      loadData<CorpusFile>(LESSON, 'corpus'),
      loadData<QueriesFile>(LESSON, 'queries'),
      loadTensors(LESSON, 'corpus_vectors'),
      loadTensors(LESSON, 'query_vectors'),
    ])
      .then(([corpusFile, queriesFile, corpusTensors, queryTensors]) => {
        corpus = corpusFile;
        prepared = queriesFile.queries;
        corpusVectors = corpusTensors.vectors.data as Float32Array;
        queryVectors = queryTensors.vectors.data as Float32Array;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const texts = $derived(corpus?.sentences.map((s) => s.text) ?? []);
  const query = $derived.by(() => {
    if (!corpus || !corpusVectors || !queryVectors || prepared.length === 0) return null;
    const dim = corpus.dim;
    if (sentence !== null) {
      const s = corpus.sentences[sentence];
      return {
        text: s.text,
        note: `A sentence of the collection (topic: ${corpus.topics[s.topic]}), used as the query. It is left out of its own results.`,
        xy: s.xy,
        vector: corpusVectors.subarray(sentence * dim, (sentence + 1) * dim),
        skip: sentence,
      };
    }
    const q = prepared[preset];
    return {
      text: q.text,
      note: q.note,
      xy: q.xy,
      vector: queryVectors.subarray(preset * dim, (preset + 1) * dim),
      skip: -1,
    };
  });
  const byMeaning = $derived<Hit[]>(
    query && corpus && corpusVectors
      ? top(semanticScores(query.vector, corpusVectors, corpus.dim), K, query.skip)
      : [],
  );
  const byWords = $derived<Hit[]>(
    query ? top(keywordScores(query.text, texts), K, query.skip, 0) : [],
  );

  // The map: every sentence, plus one extra point for the query.
  const queryPoint = $derived(texts.length);
  const points = $derived.by(() => {
    if (!corpus || !query) return [];
    return [
      ...corpus.sentences.map((s) => ({
        x: s.xy[0],
        y: s.xy[1],
        label: `${s.text} (${(corpus as CorpusFile).topics[s.topic]})`,
      })),
      {
        x: query.xy[0],
        y: query.xy[1],
        label: `Query: ${query.text}`,
        kind: 'token' as const,
        r: 7,
      },
    ];
  });
  const highlight = $derived([queryPoint, ...byMeaning.map((hit) => hit.index)]);
  const links = $derived(byMeaning.map((hit) => [queryPoint, hit.index] as const));

  /** Search with a result. Its row leaves the list, so the keyboard focus moves to the new first row. */
  async function useResult(index: number, list: Element | null) {
    useSentence(index);
    await tick();
    if (document.activeElement !== document.body) return;
    const row = list?.querySelector('button') ?? columns?.querySelector('button');
    row?.focus({ preventScroll: true });
  }
  function useSentence(index: number | null) {
    if (index === null || index >= texts.length) return;
    sentence = index;
  }
  function usePreset(index: number) {
    sentence = null;
    preset = index;
  }
  function reset() {
    usePreset(0);
  }
</script>

{#snippet results(hits: Hit[], kind: 'vector' | 'token', digits: number)}
  <ol
    class="hits"
    class:words={kind === 'token'}
    style:--mark={kind === 'vector' ? 'var(--c-vector)' : 'var(--c-token)'}
  >
    {#each hits as hit (hit.index)}
      {@const s = (corpus as CorpusFile).sentences[hit.index]}
      <li>
        <button
          type="button"
          onclick={(event) => useResult(hit.index, event.currentTarget.closest('ol'))}
          title="Search with this sentence"
        >
          <span class="score">{fmt(hit.score, digits)}</span>
          <span class="text">{s.text}</span>
          <span class="topic">{(corpus as CorpusFile).topics[s.topic]}</span>
        </button>
      </li>
    {/each}
  </ol>
{/snippet}

<Piece
  id="semantic-search"
  title="Search by meaning, search by words"
  data="real"
  prompt="Step through the prepared questions. Which ones does word search miss, and where does meaning search go wrong?"
  source="lessons/m03_text_to_numbers/l03_sentence_embeddings/embed.py"
  onreset={reset}
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !corpus || !query}
    <p class="status">Loading 144 sentences…</p>
  {:else}
    <div class="controls">
      <label class="pick">
        <span>Prepared queries</span>
        <select
          value={sentence === null ? preset : ''}
          onchange={(event) => usePreset(Number(event.currentTarget.value))}
        >
          {#if sentence !== null}
            <option value="" disabled>a sentence of the collection</option>
          {/if}
          {#each prepared as q, i (q.text)}
            <option value={i}>{i + 1}. {q.text}</option>
          {/each}
        </select>
      </label>
      <Button
        variant="quiet"
        onclick={() => usePreset(sentence === null ? (preset + 1) % prepared.length : 0)}
      >
        Next query
      </Button>
    </div>
    <div class="query">
      <span class="query-label">query</span>
      <p class="query-text">{query.text}</p>
      <p class="query-note">{query.note}</p>
    </div>
    <div class="layout">
      <div class="columns" bind:this={columns}>
        <section>
          <h4>By meaning <span>cosine similarity of sentence vectors</span></h4>
          {@render results(byMeaning, 'vector', 2)}
        </section>
        <section>
          <h4>By shared words <span>share of words in common</span></h4>
          {#if byWords.length > 0}
            {@render results(byWords, 'token', 2)}
          {:else}
            <p class="none">No sentence shares a single content word with the query.</p>
          {/if}
        </section>
      </div>
      <div class="map">
        <Scatter
          {points}
          kind="vector"
          axes={false}
          height={300}
          labels="hover"
          {highlight}
          {links}
          onselect={useSentence}
          label="The 144 sentences placed by t-SNE, with the query and its five nearest sentences emphasized."
        />
        <Legend
          items={[
            {
              kind: 'vector',
              label: 'a sentence (bright: a match)',
              mark: 'dot',
            },
            { kind: 'token', label: 'the query', mark: 'dot' },
            { kind: 'attention', label: 'from the query to its matches', mark: 'line' },
          ]}
        />
        <p class="hint">
          Each dot is one sentence, placed by t-SNE from its 384 numbers. Click a dot or a result to
          search with that sentence.
        </p>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    {#if corpus && byMeaning.length > 0}
      <Readout
        label="best match by meaning"
        value={fmt(byMeaning[0].score, 2)}
        kind="vector"
        large
      />
      <Readout
        label="best match by words"
        value={byWords.length > 0 ? fmt(byWords[0].score, 2) : 'none'}
        kind="token"
      />
      <Readout label="sentences searched" value={String(corpus.sentences.length)} />
      <Readout label="numbers per sentence" value={String(corpus.dim)} />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .query {
    margin-bottom: var(--sp-4);
    padding-left: var(--sp-3);
    border-left: 2px solid var(--c-token);
  }
  .query-label {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .query-text {
    margin: 0;
    font-size: var(--fs-3);
    line-height: 1.3;
    color: var(--text);
  }
  .query-note {
    margin: var(--sp-1) 0 0;
    font-size: var(--fs-1);
    color: var(--text-2);
    min-height: 2.9em;
  }
  .layout {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-4) var(--sp-5);
    align-items: flex-start;
  }
  .columns {
    flex: 3 1 26rem;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 15rem), 1fr));
    gap: var(--sp-4);
    min-width: 0;
  }
  .map {
    flex: 2 1 18rem;
    min-width: 0;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  h4 span {
    display: block;
    margin-top: var(--sp-1);
    font-size: var(--fs-00);
    font-weight: 400;
    color: var(--text-3);
  }
  .hits {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .hits li {
    margin: 0;
  }
  .hits button {
    display: grid;
    grid-template-columns: 2.6rem minmax(0, 1fr);
    gap: 0 var(--sp-2);
    width: 100%;
    padding: var(--sp-2);
    border: 0;
    border-left: 2px solid var(--mark);
    border-radius: 0 var(--r-chip) var(--r-chip) 0;
    background: var(--surface-sunk);
    color: var(--text);
    font: inherit;
    text-align: left;
    cursor: pointer;
  }
  .hits button:hover {
    background: var(--surface-raised);
  }
  .hits button:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .score {
    grid-row: span 2;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  .text {
    font-size: var(--fs-1);
    line-height: 1.35;
  }
  .topic {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .none,
  .hint {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .controls {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    gap: var(--sp-3);
    margin-bottom: var(--sp-4);
  }
  .pick {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    flex: 1 1 16rem;
    min-width: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  select {
    width: 100%;
    height: 2rem;
    padding: 0 var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    color: var(--text);
    font: inherit;
    font-size: var(--fs-0);
  }
  select:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  @media (max-width: 40rem) {
    /* Three results by words on a phone. By meaning, all five: the map lights five dots. */
    .hits.words li:nth-child(n + 4) {
      display: none;
    }
  }
</style>
