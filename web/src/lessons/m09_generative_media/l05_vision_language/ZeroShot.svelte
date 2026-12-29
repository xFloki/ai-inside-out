<!--
  Zero-shot classification with the real CLIP. The learner picks a photo and any labels, and can
  put a paper sticker on the photo. The vectors were computed in Python; the comparison (a dot
  product per label and a softmax) runs here.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Goal, Piece, Readout, Segmented } from '@kit';
  import { loadData, loadTensors, type Tensor } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import PhotoPicker from './PhotoPicker.svelte';
  import { classify, row } from './clip';
  import { LESSON, type Clip, type Photos } from './data';

  const START = ['a cat', 'a tiger', 'a pet', 'breakfast'];
  const WIDTH = 512;

  let photos = $state.raw<Photos | null>(null);
  let clip = $state.raw<Clip | null>(null);
  let vectors = $state.raw<Record<string, Tensor> | null>(null);
  let name = $state('cat');
  let sticker = $state('');
  let chosen = $state<string[]>([...START]);
  let view = $state<'prob' | 'cosine'>('prob');

  onMount(async () => {
    [photos, clip, vectors] = await Promise.all([
      loadData<Photos>(LESSON, 'photos'),
      loadData<Clip>(LESSON, 'clip'),
      loadTensors(LESSON, 'clip_vectors'),
    ]);
  });

  const labels = $derived(clip ? Object.values(clip.groups).flat() : []);
  const index = $derived(
    photos?.images.findIndex((p) => p.name === name && p.sticker === sticker) ?? -1,
  );
  const matches = $derived.by(() => {
    if (!clip || !vectors || index < 0) return [];
    const images = vectors.images!.data as Float32Array;
    const texts = vectors.texts!.data as Float32Array;
    return classify(
      row(images, index, WIDTH),
      labels.flatMap((label, i) =>
        chosen.includes(label) ? [{ label, vector: row(texts, i, WIDTH) }] : [],
      ),
      clip.scale,
    );
  });
  const best = $derived(matches[0]);

  function toggle(label: string) {
    if (!chosen.includes(label)) chosen = [...chosen, label];
    else if (chosen.length > 2) chosen = chosen.filter((l) => l !== label);
  }
</script>

<Piece
  id="zero-shot"
  title="Make up your own categories"
  data="real"
  prompt="Add “a cat judging you”. Then add “a rocket” and put the rocket sticker on the cat."
  source="lessons/m09_generative_media/l05_vision_language/with_libraries.py"
  grid={false}
  onreset={() => {
    name = 'cat';
    sticker = '';
    chosen = [...START];
    view = 'prob';
  }}
>
  <div class="layout">
    {#if photos && index >= 0}
      <img
        class="photo"
        src={photos.images[index]?.src}
        alt="{name}{sticker ? ` with a paper sticker that says ${sticker}` : ''}"
      />
    {:else}
      <div class="photo loading">Loading…</div>
    {/if}
    <div class="bars">
      <h4>{view === 'prob' ? 'Probability of each label' : 'Cosine similarity with each label'}</h4>
      <BarList
        label={view === 'prob' ? 'Probability of each label' : 'Cosine similarity of each label'}
        items={matches.map((m) => ({ label: m.label, value: m[view] }))}
        kind={view === 'prob' ? 'prob' : 'attention'}
        max={view === 'prob' ? 1 : 0.4}
        format={view === 'prob' ? (v) => (v < 0.005 ? '<1%' : fmtPct(v, 0)) : (v) => fmt(v, 3)}
        labelWidth="min(13rem, 48%)"
      />
    </div>
  </div>

  {#snippet readout()}
    <Readout label="CLIP says" value={best ? best.label : '…'} kind="prob" large />
    <Goal
      id="m09-l05-pizza-temple"
      label="Convince CLIP that the temple is `a pizza`."
      met={name === 'temple' && sticker === 'pizza' && best?.label === 'a pizza'}
      success="The temple is still there, behind one paper label. CLIP learned from pictures with captions, so written words count as evidence."
    />
  {/snippet}

  {#snippet controls()}
    {#if photos}
      <PhotoPicker
        names={photos.names}
        srcs={photos.images.filter((p) => p.sticker === '').map((p) => p.src)}
        bind:value={name}
      />
    {/if}
    <Segmented
      label="Paper sticker"
      bind:value={sticker}
      options={[
        { value: '', label: 'none' },
        { value: 'pizza', label: 'pizza' },
        { value: 'rocket', label: 'rocket' },
      ]}
    />
    <Segmented
      label="Show"
      bind:value={view}
      options={[
        { value: 'prob', label: 'probability' },
        { value: 'cosine', label: 'cosine' },
      ]}
    />
    <div class="labels">
      {#each Object.entries(clip?.groups ?? {}) as [group, members] (group)}
        <fieldset>
          <legend>{group}</legend>
          {#each members as label (label)}
            <button
              type="button"
              aria-pressed={chosen.includes(label)}
              disabled={chosen.length === 2 && chosen.includes(label)}
              onclick={() => toggle(label)}
            >
              {label}
            </button>
          {/each}
        </fieldset>
      {/each}
    </div>
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: 224px minmax(0, 1fr);
    gap: var(--sp-6);
    align-items: start;
  }
  @media (max-width: 640px) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-4);
    }
  }
  .photo {
    display: block;
    width: 224px;
    aspect-ratio: 1;
    border-radius: var(--r-chip);
    margin-inline: auto;
  }
  .loading {
    display: grid;
    place-items: center;
    color: var(--inst-ink-3);
  }
  .bars {
    min-width: 0;
    min-height: 14rem;
  }
  h4 {
    margin: 0 0 var(--sp-3);
    font-family: inherit;
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--inst-ink-2);
  }
  .labels {
    display: grid;
    gap: var(--sp-3);
    flex: 1 1 100%;
  }
  fieldset {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1);
    margin: 0;
    padding: 0;
    border: 0;
    min-width: 0;
  }
  legend {
    padding: 0;
    margin-bottom: var(--sp-1);
    font-size: var(--fs-0);
    color: var(--inst-ink-2);
  }
  button {
    min-height: 2rem;
    padding: var(--sp-1) var(--sp-2);
    border: 1px solid var(--inst-edge);
    border-radius: var(--r-chip);
    background: none;
    color: var(--inst-ink-2);
    font: inherit;
    font-size: var(--fs-0);
    cursor: pointer;
  }
  button[aria-pressed='true'] {
    border-color: var(--c-token);
    background: color-mix(in oklab, var(--c-token) 18%, var(--surface));
    color: var(--inst-ink);
  }
  button:disabled {
    cursor: not-allowed;
  }
  button:focus-visible {
    outline: 2px solid var(--inst-ink);
    outline-offset: 2px;
  }
</style>
