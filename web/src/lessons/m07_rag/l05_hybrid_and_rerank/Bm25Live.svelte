<!--
  Bm25Live: BM25 running in the browser on a query the learner types.

  The index (IDF per term, postings with term frequencies, chunk lengths) was exported by
  export.py; the scoring is the TypeScript port in ranking.ts, tested against the Python scores.
  The sliders change k1 and b, so the two knobs of the formula can be felt.

    <Bm25Live client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Button, Readout, BarList, kindMix } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import {
    LESSON,
    bm25Search,
    longLabel,
    snippet,
    type Bm25Hit,
    type Bm25Index,
    type Chunk,
    type ChunksFile,
  } from './ranking';

  const DEFAULT_QUERY = 'When does the generator start?';
  const EXAMPLES = ['E-417', 'Who prepares the food?', 'starts', 'the'];
  const SHOWN = 5;

  let index = $state<Bm25Index | null>(null);
  let chunks = $state<Chunk[]>([]);
  let failed = $state('');
  let query = $state(DEFAULT_QUERY);
  let k1 = $state(1.2);
  let b = $state(0.75);

  onMount(() => {
    Promise.all([loadData<Bm25Index>(LESSON, 'bm25_index'), loadData<ChunksFile>(LESSON, 'chunks')])
      .then(([i, c]) => {
        index = i;
        chunks = c.chunks;
        k1 = i.k1;
        b = i.b;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const result = $derived(index ? bm25Search(index, query, k1, b) : null);
  const shown = $derived(result ? result.hits.slice(0, SHOWN) : []);
  const strongest = $derived(Math.max(0.001, ...shown.flatMap((hit) => hit.contributions)));
  const idfItems = $derived(
    result && index
      ? result.terms.map((term) => ({
          label: `${term.term} (in ${term.df})`,
          value: term.idf,
          note: term.df === 0 ? 'in no chunk' : `in ${term.df} of ${index!.n_docs} chunks`,
        }))
      : [],
  );
  const maxIdf = $derived(index ? Math.log(1 + (index.n_docs - 0.5) / 1.5) : 1);

  /** The terms worth marking in a snippet: not "the", which adds almost nothing. */
  const weightsOf = (hit: Bm25Hit) => {
    const enough = 0.1 * Math.max(...hit.contributions);
    return new Map(
      (result?.terms ?? []).flatMap((term, j): [string, number][] =>
        hit.contributions[j] >= enough ? [[term.term, hit.contributions[j]]] : [],
      ),
    );
  };

  function reset() {
    query = DEFAULT_QUERY;
    k1 = index?.k1 ?? 1.2;
    b = index?.b ?? 0.75;
  }
</script>

<Piece
  id="bm25-live"
  title="BM25, live on the handbook"
  data="real"
  prompt="Type a fault code such as E-417, then a question in your own words. Then set `b` to 0 and watch long chunks climb."
  source="lessons/m07_rag/l05_hybrid_and_rerank/bm25.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !index || !result}
    <p class="status">Loading the index…</p>
  {:else}
    <div class="ask">
      <label class="field">
        <span class="field-label">Query</span>
        <input type="text" bind:value={query} spellcheck="false" autocomplete="off" />
      </label>
      <div class="examples">
        {#each EXAMPLES as example (example)}
          <Button variant="quiet" onclick={() => (query = example)}>{example}</Button>
        {/each}
      </div>
    </div>

    <div class="grid">
      <div class="terms">
        <p class="sub">How rare each query term is (IDF)</p>
        {#if idfItems.length > 0}
          <BarList
            label="Inverse document frequency of each query term"
            items={idfItems}
            kind="token"
            max={maxIdf}
            format={(v) => fmt(v, 2)}
            labelWidth="10rem"
          />
          <p class="hint">
            “in 16” means that 16 of the {index.n_docs} chunks contain the term. A term in no chunk scores
            0.
          </p>
        {:else}
          <p class="hint">Type a query: letters and digits become terms.</p>
        {/if}
      </div>

      <div class="hits">
        <p class="sub">
          Top {Math.min(SHOWN, result.hits.length)} of {result.hits.length} chunks that share a term
        </p>
        {#if shown.length === 0}
          <p class="hint">
            No chunk contains any of these terms, so BM25 returns nothing at all. A dense retriever
            would still return its nearest chunks.
          </p>
        {/if}
        <ol class="list">
          {#each shown as hit, i (hit.chunk)}
            <li>
              <p class="hit-head">
                <span class="rank">{i + 1}</span>
                <span class="name">{longLabel(chunks[hit.chunk])}</span>
                <span class="len">{index.doc_len[hit.chunk]} tokens</span>
                <span class="score">{fmt(hit.score, 2)}</span>
              </p>
              <p class="parts">
                {#each result.terms as term, j (term.term)}
                  {#if hit.contributions[j] > 0}
                    <span
                      class="part"
                      style:background={kindMix(
                        'token',
                        0.1 + (0.25 * hit.contributions[j]) / strongest,
                      )}
                    >
                      {term.term}
                      <span class="plus">+{fmt(hit.contributions[j], 2)}</span>
                    </span>
                  {/if}
                {/each}
              </p>
              <p class="snippet">
                {#each snippet(chunks[hit.chunk].text, weightsOf(hit)) as part, n (n)}{#if part.hit}<mark>
                      {part.text}
                    </mark>{:else}{part.text}{/if}{/each}
              </p>
            </li>
          {/each}
        </ol>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    {#if index && result}
      <Readout label="query terms" value={String(result.terms.length)} kind="token" />
      <Readout label="chunks matched" value={`${result.hits.length} of ${index.n_docs}`} />
      <Readout
        label="top score"
        value={result.hits.length > 0 ? fmt(result.hits[0].score, 2) : 'none'}
      />
      <Readout label="mean chunk length" value={`${fmt(index.avgdl, 1)} tokens`} />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Slider
      label="`k1`, repeats saturate"
      bind:value={k1}
      min={0}
      max={3}
      step={0.1}
      format={(v) => fmt(v, 1)}
      kind="param"
      width="12rem"
    />
    <Slider
      label="`b`, length penalty"
      bind:value={b}
      min={0}
      max={1}
      step={0.05}
      format={(v) => fmt(v, 2)}
      kind="param"
      width="12rem"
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
  .ask {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    gap: var(--sp-3);
    margin-bottom: var(--sp-4);
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    flex: 1 1 18rem;
    min-width: 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .field input {
    width: 100%;
    height: 2.25rem;
    padding: 0 var(--sp-3);
    font: inherit;
    font-size: var(--fs-1);
    color: var(--text);
    background: var(--surface-raised);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
  }
  .field input:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .examples {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
  }
  .grid {
    display: grid;
    grid-template-columns: minmax(0, 5fr) minmax(0, 8fr);
    gap: var(--sp-5);
  }
  .sub {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .hint {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-2);
  }
  .list {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .list li {
    margin: 0;
    padding: var(--sp-2) 0;
    border-top: 1px solid var(--grid-strong);
  }
  .hit-head {
    display: flex;
    align-items: baseline;
    gap: var(--sp-2);
    margin: 0;
    font-size: var(--fs-0);
  }
  .rank {
    flex: none;
    color: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .name {
    flex: 1 1 auto;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-weight: 600;
    color: var(--text);
  }
  .len {
    flex: none;
    font-size: var(--fs-00);
    color: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .score {
    flex: none;
    min-width: 3em;
    text-align: right;
    color: var(--text);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  .parts {
    display: flex;
    flex-wrap: wrap;
    gap: 2px var(--sp-1);
    margin: var(--sp-1) 0;
  }
  .part {
    padding: 0.15em 0.45em;
    border-radius: var(--r-chip);
    font-size: var(--fs-00);
    color: var(--text);
    white-space: nowrap;
  }
  .plus {
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .snippet mark {
    color: var(--text);
    background: color-mix(in oklab, var(--c-token) 30%, transparent);
    border-radius: 2px;
  }
  .snippet {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-2);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  @media (max-width: 44rem) {
    .grid {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
