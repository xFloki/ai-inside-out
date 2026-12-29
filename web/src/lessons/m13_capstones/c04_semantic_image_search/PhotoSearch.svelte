<!--
  Search a folder of 60 photos with a sentence or with one of its photos. The vectors of photos and
  sentences come from CLIP in Python; the search itself (dot products and a sort) runs here.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Readout, Segmented, Select } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmt } from '@core/format';
  import { dataUrl } from '@core/paths';
  import { LESSON, rank, row, type Hit, type IndexData } from './search';

  const FIRST = 'trees in fog';
  type Mode = 'names' | 'clip' | 'corrected';

  let info = $state.raw<IndexData | null>(null);
  let photos = $state.raw<Float32Array>(new Float32Array());
  let texts = $state.raw<Float32Array>(new Float32Array());
  let sentence = $state(FIRST);
  let like = $state<string | null>(null);
  let mode = $state<Mode>('clip');

  onMount(async () => {
    const [data, vectors] = await Promise.all([
      loadData<IndexData>(LESSON, 'index'),
      loadTensors(LESSON, 'vectors'),
    ]);
    photos = vectors.photos.data as Float32Array;
    texts = vectors.texts.data as Float32Array;
    info = data;
  });

  const hits = $derived.by((): Hit[] => {
    if (!info) return [];
    if (like !== null) return rank(photos, row(photos, info.photos.indexOf(like))).slice(1);
    if (mode === 'names') {
      return info.by_name[sentence].map((name) => ({
        index: info!.photos.indexOf(name),
        score: 0,
      }));
    }
    const query = row(texts, info.sentences.indexOf(sentence));
    return rank(photos, query, mode === 'corrected' ? info.usual : undefined);
  });
  const shown = $derived(hits.slice(0, 8));
  // The bars start at zero. Corrected scores can be negative, and then there is no bar.
  const best = $derived(hits[0]?.score ?? 0);
  const share = (score: number) => (best > 0 && score > 0 ? (100 * score) / best : 0);
  const byName = $derived(mode === 'names' && like === null);

  function choose() {
    like = null;
  }
  function surprise() {
    if (!info) return;
    like = null;
    // Steps through all sentences in an order that jumps around, without random numbers.
    const at = info.sentences.indexOf(sentence);
    sentence = info.sentences[(at + 23) % info.sentences.length];
  }
  function reset() {
    sentence = FIRST;
    like = null;
    mode = 'clip';
  }
</script>

<Piece
  id="photo-search"
  title="Search 60 photos by what is in them"
  data="real"
  prompt="Search for “a church” by file name, then with CLIP. Then click any photo to find others like it."
  source="lessons/m13_capstones/c04_semantic_image_search/search.py"
  grid={false}
  onreset={reset}
>
  {#if info}
    {#if like !== null}
      <p class="query">
        Photos most like
        <img src={dataUrl(LESSON, `photos/${like}.jpg`)} alt={like} width="96" height="72" />
        <Button variant="quiet" onclick={() => (like = null)}>Back to the sentence</Button>
        <small>Photo to photo, without correction.</small>
      </p>
    {:else}
      <p class="query">“{sentence}”</p>
    {/if}
    <div class="grid" aria-live="polite">
      {#each shown as hit, i (hit.index)}
        {@const name = info.photos[hit.index]}
        <button type="button" class="photo" class:is-first={i === 0} onclick={() => (like = name)}>
          <img src={dataUrl(LESSON, `photos/${name}.jpg`)} alt="" width="480" height="360" />
          <span class="name">{name}.jpg</span>
          {#if !byName}
            <span class="score">
              <span class="bar" style:width={`${share(hit.score)}%`}></span>{fmt(hit.score, 3)}
            </span>
          {/if}
        </button>
      {:else}
        <p class="none">No file name contains any of these words.</p>
      {/each}
    </div>
  {:else}
    <p class="none">Loading…</p>
  {/if}

  {#snippet readout()}
    <Readout
      label="photos found"
      value={byName ? `${hits.length} of 60` : `all ${hits.length}, sorted`}
      hint={byName ? '' : 'only the best are shown'}
    />
    {#if shown[0] && !byName}
      <Readout label="best score" value={fmt(shown[0].score, 3)} kind="attention" />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if info}
      <Select label="Search for" bind:value={sentence} options={info.sentences} onchange={choose} />
    {/if}
    <Button onclick={surprise} disabled={!info}>Another search</Button>
    <Segmented
      label="How"
      bind:value={mode}
      disabled={like !== null}
      options={[
        { value: 'names', label: 'File names' },
        { value: 'clip', label: 'CLIP' },
        { value: 'corrected', label: 'CLIP, corrected' },
      ]}
      onchange={choose}
    />
  {/snippet}
</Piece>

<style>
  .query {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-3);
    margin: 0 0 var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-2);
  }
  .query img {
    border-radius: var(--r-chip);
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: var(--sp-3);
    align-content: start;
    min-height: 30rem;
  }
  .photo {
    display: block;
    padding: 0;
    border: 0;
    background: none;
    color: var(--text-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    text-align: left;
    cursor: pointer;
  }
  .photo img {
    display: block;
    width: 100%;
    height: auto;
    border-radius: var(--r-ctl);
  }
  .photo:hover img,
  .photo.is-first img {
    outline: 2px solid var(--c-attention);
  }
  .name {
    display: block;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    padding-top: 0.3em;
  }
  .score {
    display: block;
    color: var(--text);
  }
  .bar {
    display: block;
    height: 4px;
    margin: 2px 0;
    background: var(--c-attention);
  }
  .none {
    grid-column: 1 / -1;
    margin: var(--sp-4) 0;
    color: var(--text-2);
  }
  @media (max-width: 46rem) {
    .grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
      min-height: 21rem;
    }
    /* Four photos, so that the controls and their effect fit on one screen. */
    .photo:nth-child(n + 5) {
      display: none;
    }
  }
</style>
