<!--
  CaptionMatch: one space for text and images. CLIP turned 26 captions and 16 drawn shapes
  into vectors of 512 numbers; pick a caption and see which picture lies closest. All
  similarities were computed by multimodal.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Button } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, type MultimodalFile } from './data';

  const START = 'the sun';

  let file = $state<MultimodalFile | null>(null);
  let failed = $state('');
  let caption = $state(START);

  onMount(() => {
    loadData<MultimodalFile>(LESSON, 'multimodal')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const row = $derived(file ? Math.max(0, file.captions.indexOf(caption)) : 0);
  const similarity = $derived(file?.similarity[row] ?? []);
  const share = $derived(file?.probability[row] ?? []);
  const best = $derived(similarity.indexOf(Math.max(...similarity)));
  const isExact = $derived(file !== null && row < file.exact_captions);

  /** The fill of a drawn image. It is part of the picture that CLIP saw, not a chart color. */
  const fill = (rgb: readonly number[]) =>
    `#${rgb.map((c) => c.toString(16).padStart(2, '0')).join('')}`;
  const name = (i: number) => (file ? `${file.images[i].color} ${file.images[i].shape}` : '');

  function next() {
    if (!file) return;
    caption = file.captions[(row + 1) % file.captions.length];
  }
</script>

<Piece
  id="caption-match"
  title="One space for words and pictures"
  data="real"
  prompt="Pick “a Christmas tree”, then “a red square”. Where does the model get it right, and where not?"
  source="lessons/m03_text_to_numbers/l04_embeddings_in_practice/multimodal.py"
  onreset={() => (caption = START)}
  width="text"
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading…</p>
  {:else}
    <p class="caption"><span>caption</span>{caption}</p>
    <ul class="shapes">
      {#each file.images as image, i (i)}
        <li class:is-best={i === best}>
          <svg viewBox="0 0 1 1" role="img" aria-label={name(i)}>
            <rect width="1" height="1" fill={fill([255, 255, 255])} />
            {#if image.shape === 'circle'}
              <circle cx="0.5" cy="0.5" r="0.3" fill={fill(image.rgb)} />
            {:else}
              <polygon
                points={file.shape_points[image.shape].map((p) => p.join(',')).join(' ')}
                fill={fill(image.rgb)}
              />
            {/if}
          </svg>
          <span class="bar"><i style:width={`${share[i] * 100}%`}></i></span>
          <span class="score">{fmt(similarity[i], 2)}</span>
        </li>
      {/each}
    </ul>
    <p class="hint">
      Number: cosine similarity of caption and picture. Bar: the same numbers after CLIP's softmax,
      so the 16 bars add up to 100%.
    </p>
  {/if}

  {#snippet readout()}
    {#if file}
      <Readout label="closest picture" value={name(best)} kind="vector" large />
      <Readout label="share after softmax" value={fmtPct(share[best], 0)} kind="prob" />
      {#if isExact}
        <Readout
          label="matches the caption"
          value={name(best) === caption.slice(2) ? 'yes' : 'no'}
        />
      {/if}
      <Readout
        label="exact captions right"
        value={`${file.exact_correct} of ${file.exact_captions}`}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if file}
      <label class="pick">
        <span>Caption</span>
        <select bind:value={caption}>
          <optgroup label="What the pictures do not say">
            {#each file.captions.slice(file.exact_captions) as c (c)}<option>{c}</option>{/each}
          </optgroup>
          <optgroup label="Exact descriptions">
            {#each file.captions.slice(0, file.exact_captions) as c (c)}<option>{c}</option>{/each}
          </optgroup>
        </select>
      </label>
      <Button variant="quiet" onclick={next}>Next caption</Button>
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
  .caption {
    margin: 0 0 var(--sp-4);
    font-size: var(--fs-3);
    color: var(--text);
  }
  .caption span {
    display: block;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .shapes {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(4.2rem, 1fr));
    gap: var(--sp-3);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  @media (min-width: 40rem) {
    .shapes {
      grid-template-columns: repeat(8, 1fr);
    }
  }
  .shapes li {
    margin: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    padding: var(--sp-1);
    border: 2px solid transparent;
    border-radius: var(--r-ctl);
  }
  .shapes li.is-best {
    border-color: var(--c-vector);
  }
  svg {
    display: block;
    width: 100%;
    border-radius: var(--r-chip);
  }
  .bar {
    height: 4px;
    background: var(--line);
  }
  .bar i {
    display: block;
    height: 100%;
    background: var(--c-prob);
  }
  .score {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    text-align: center;
    color: var(--text-2);
  }
  .is-best .score {
    color: var(--text);
  }
  .hint {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .pick {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    flex: 1 1 14rem;
    min-width: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  select {
    width: 100%;
    height: 2.25rem;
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
</style>
