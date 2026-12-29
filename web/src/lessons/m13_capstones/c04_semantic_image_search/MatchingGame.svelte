<!--
  The game CLIP is trained on, played on a batch of six pairs: each photo must pick its caption out
  of six. The scale turns similarities that differ by a few hundredths into a clear answer.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented, kindMix } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { dataUrl } from '@core/paths';
  import { LESSON, clipLoss, dot, row, softmax, type IndexData } from './search';

  let batch = $state.raw<IndexData['batch']>([]);
  let table = $state.raw<number[][]>([]);
  let view = $state<'similarity' | 'choice'>('similarity');
  let scale = $state<'1' | '10' | '100'>('100');

  onMount(async () => {
    const [info, vectors] = await Promise.all([
      loadData<IndexData>(LESSON, 'index'),
      loadTensors(LESSON, 'vectors'),
    ]);
    const photos = vectors.photos.data as Float32Array;
    const texts = vectors.texts.data as Float32Array;
    batch = info.batch;
    table = batch.map(({ photo }) =>
      batch.map(({ caption }) =>
        dot(row(photos, info.photos.indexOf(photo)), row(texts, info.sentences.indexOf(caption))),
      ),
    );
  });

  const cells = $derived(
    view === 'similarity' ? table : table.map((r) => softmax(r.map((v) => v * Number(scale)))),
  );
  // Similarities all lie between 0.1 and 0.3, so the ink runs over that range.
  const ink = (v: number) => (view === 'similarity' ? Math.max(0, (v - 0.1) / 0.2) : v);
</script>

<Piece
  id="matching-game"
  title="Six photos, six captions"
  data="real"
  prompt="Look at the similarities, then switch to the choice each photo makes. Lower the scale and watch it lose its nerve."
  source="lessons/m13_capstones/c04_semantic_image_search/contrastive.py"
  width="text"
  grid={false}
  onreset={() => {
    view = 'similarity';
    scale = '100';
  }}
>
  <div class="table" role="table" aria-label="Photos in rows, captions in columns">
    <div role="row" class="line">
      <span role="cell"></span>
      {#each batch as { caption }, j (caption)}
        <span role="columnheader" class="caption"><b>{j + 1}</b></span>
      {/each}
    </div>
    {#each batch as { photo }, i (photo)}
      <div role="row" class="line">
        <span role="rowheader">
          <img
            src={dataUrl(LESSON, `photos/${photo}.jpg`)}
            alt={`photo ${i + 1}`}
            width="480"
            height="360"
          />
        </span>
        {#each cells[i] ?? [] as value, j (j)}
          <span
            role="cell"
            class="cell"
            class:is-pair={i === j}
            style:background={kindMix(
              view === 'similarity' ? 'attention' : 'prob',
              ink(value) * (view === 'similarity' ? 0.6 : 0.45),
            )}
          >
            {view === 'similarity' ? fmt(value, 2) : fmtPct(value, 0)}
          </span>
        {/each}
      </div>
    {/each}
  </div>
  <ol class="captions">
    {#each batch as { caption } (caption)}<li>{caption}</li>{/each}
  </ol>

  {#snippet readout()}
    <Readout
      label="loss of this batch"
      value={table.length ? fmt(clipLoss(table, Number(scale)), 3) : '–'}
      kind="grad"
      large
    />
    <Readout label="a blind guess among 6" value={fmt(Math.log(6), 3)} />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Show"
      bind:value={view}
      options={[
        { value: 'similarity', label: 'Similarity' },
        { value: 'choice', label: 'The choice of each photo' },
      ]}
    />
    <Segmented label="Scale" bind:value={scale} options={['1', '10', '100']} />
  {/snippet}
</Piece>

<style>
  .table {
    display: grid;
    gap: 3px;
    min-height: 16rem;
  }
  .line {
    display: grid;
    grid-template-columns: 1.4fr repeat(6, minmax(0, 1fr));
    gap: 3px;
  }
  .line img {
    display: block;
    width: 100%;
    height: 3.4rem;
    object-fit: cover;
    border-radius: var(--r-chip);
  }
  .caption {
    text-align: center;
    color: var(--text-2);
  }
  .cell {
    display: grid;
    place-items: center;
    border: 2px solid transparent;
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  .cell.is-pair {
    border-color: var(--text);
  }
  .captions {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
    gap: 0 var(--sp-5);
    margin: var(--sp-4) 0 0;
    padding-left: 1.6em;
    color: var(--text-2);
    font-size: var(--fs-1);
  }
</style>
