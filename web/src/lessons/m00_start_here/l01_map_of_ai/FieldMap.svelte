<!--
  The four nested fields as boxes inside boxes. Selecting a ring folds the rings
  around it away (a zoom) and explains it; selecting a landmark says what it is and
  where the course teaches it. The content comes from field.py through field.json.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Piece, kindVar } from '@kit';
  import { loadData } from '@core/data';
  import { moduleHref } from '@core/paths';
  import {
    LESSON,
    RING_KIND,
    moduleNumber,
    moduleOf,
    ringPath,
    type Field,
    type Landmark,
    type Ring,
    type RingId,
  } from './field';

  type Focus = { type: 'ring'; id: RingId } | { type: 'landmark'; id: string } | null;

  let field = $state<Field | null>(null);
  let focus = $state<Focus>(null);

  onMount(async () => {
    field = await loadData<Field>(LESSON, 'field');
  });

  const box = new ElementSize(900, 500);
  const compact = $derived(box.width < 700);

  const rings = $derived(field?.rings ?? []);
  const landmark = $derived<Landmark | null>(
    focus?.type === 'landmark' ? (field?.landmarks.find((l) => l.id === focus!.id) ?? null) : null,
  );
  const focusRingId = $derived<RingId | null>(
    focus?.type === 'ring' ? focus.id : (landmark?.ring ?? null),
  );
  const focusRing = $derived<Ring | null>(rings.find((r) => r.id === focusRingId) ?? null);
  const focusDepth = $derived(focusRingId ? rings.findIndex((r) => r.id === focusRingId) : -1);
  const path = $derived(
    focusRingId
      ? ringPath(rings, focusRingId).map((id) => rings.find((r) => r.id === id)!.name)
      : [],
  );

  const landmarksOf = (id: RingId) => field?.landmarks.filter((l) => l.ring === id) ?? [];

  function selectRing(id: RingId) {
    focus = focus?.type === 'ring' && focus.id === id ? null : { type: 'ring', id };
  }
  function selectLandmark(id: string) {
    focus = focus?.type === 'landmark' && focus.id === id ? null : { type: 'landmark', id };
  }
  function reset() {
    focus = null;
  }
</script>

{#snippet detail()}
  {#if landmark && field}
    <p class="eyebrow" style:--ring={kindVar(RING_KIND[landmark.ring])}>{path.join(' › ')}</p>
    <h4>{landmark.name}</h4>
    <p>{landmark.what}</p>
    {#if landmark.lesson}
      <p class="label">In this course</p>
      <p>
        <a href={moduleHref(moduleOf(landmark.lesson))}>
          {field.lesson_titles[landmark.lesson]}, in module {moduleNumber(
            moduleOf(landmark.lesson),
          )}: {field.module_titles[moduleOf(landmark.lesson)]}
        </a>
      </p>
    {:else}
      <p class="quiet">
        Not covered by a lesson. It is on the map because it was AI long before learning took over.
      </p>
    {/if}
  {:else if focusRing && field}
    <p class="eyebrow" style:--ring={kindVar(RING_KIND[focusRing.id])}>{path.join(' › ')}</p>
    <h4>{focusRing.name}</h4>
    <p>{focusRing.definition}</p>
    <p class="label">How it works</p>
    <p>{focusRing.how_it_works}</p>
    <p class="label">Examples</p>
    <p>{focusRing.examples.join(', ')}.</p>
    {#if focusRing.modules.length}
      <p class="label">In this course</p>
      <ul class="modules">
        {#each focusRing.modules as id (id)}
          <li>
            <a href={moduleHref(id)}>Module {moduleNumber(id)}: {field.module_titles[id]}</a>
          </li>
        {/each}
      </ul>
    {/if}
  {:else}
    <p class="eyebrow">The whole field</p>
    <h4>Each box is a special case of the box around it</h4>
    <p>
      All generative AI is deep learning, all deep learning is machine learning, and all machine
      learning is AI. The reverse is not true: plenty of AI learns nothing, and plenty of machine
      learning has no neural network in it.
    </p>
    <p class="quiet">Select a box to zoom into it, or a landmark to see what it is.</p>
  {/if}
{/snippet}

{#snippet ringBox(index: number)}
  {@const ring = rings[index]}
  <section
    class="ring"
    class:is-outside={focusDepth > index}
    class:is-focus={focusDepth === index}
    style:--ring={kindVar(RING_KIND[ring.id])}
    aria-label={ring.name}
  >
    <button
      class="ring-name"
      type="button"
      aria-pressed={focus?.type === 'ring' && focus.id === ring.id}
      onclick={() => selectRing(ring.id)}
    >
      {ring.name}
    </button>
    <div class="fold">
      <ul class="chips">
        {#each landmarksOf(ring.id) as item (item.id)}
          <li>
            <button
              class="chip"
              type="button"
              aria-pressed={focus?.type === 'landmark' && focus.id === item.id}
              tabindex={focusDepth > index ? -1 : 0}
              onclick={() => selectLandmark(item.id)}
            >
              {item.name}
            </button>
          </li>
        {/each}
      </ul>
    </div>
    {#if compact && focusDepth === index}
      <!-- On a phone the explanation opens right under what was selected. -->
      <div class="panel is-inline" aria-live="polite">
        {@render detail()}
      </div>
    {/if}
    {#if index + 1 < rings.length}
      {@render ringBox(index + 1)}
    {/if}
  </section>
{/snippet}

<Piece
  id="field-map"
  title="Four names, one inside the other"
  data="illustrative"
  prompt="Select Generative AI, the innermost box. Which three boxes is it also inside?"
  source="lessons/m00_start_here/l01_map_of_ai/field.py"
  grid={false}
  onreset={reset}
>
  <div class="layout" class:is-compact={compact} use:box.observe>
    <div class="map">
      {#if rings.length}
        {@render ringBox(0)}
      {:else}
        <p class="loading">Loading the map…</p>
      {/if}
    </div>

    {#if !compact || !focusRing}
      <aside class="panel" aria-live="polite">
        {@render detail()}
      </aside>
    {/if}
  </div>
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .layout.is-compact {
    grid-template-columns: minmax(0, 1fr);
  }
  .is-compact > .panel {
    order: -1;
    min-height: 0;
  }
  .is-compact .ring-name,
  .is-compact .chip {
    padding-block: var(--sp-2);
  }
  .map {
    min-width: 0;
  }
  .ring {
    --ring: var(--c-neutral);
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    padding: var(--sp-3);
    border: 1.5px solid color-mix(in oklab, var(--ring) 55%, transparent);
    border-radius: var(--r-ctl);
    background: color-mix(in oklab, var(--ring) 7%, transparent);
    transition:
      padding var(--t-med) var(--ease),
      border-color var(--t-med) var(--ease),
      background-color var(--t-med) var(--ease);
  }
  .ring.is-focus {
    border-color: var(--ring);
    background: color-mix(in oklab, var(--ring) 14%, transparent);
  }
  .ring.is-outside {
    padding: var(--sp-1) var(--sp-2) var(--sp-2);
    gap: var(--sp-1);
    background: transparent;
  }
  .ring-name {
    align-self: flex-start;
    padding: var(--sp-1) var(--sp-3) var(--sp-1) var(--sp-2);
    border: 1px solid color-mix(in oklab, var(--ring) 45%, transparent);
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--ring) 10%, transparent);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 700;
    cursor: pointer;
  }
  .ring-name::before,
  .eyebrow::before {
    content: '';
    display: inline-block;
    width: 10px;
    height: 10px;
    margin-right: var(--sp-2);
    border-radius: 2px;
    background: var(--ring);
  }
  .ring-name:hover,
  .ring-name[aria-pressed='true'] {
    background: color-mix(in oklab, var(--ring) 22%, transparent);
  }
  .is-outside > .ring-name {
    font-size: var(--fs-00);
    opacity: 0.75;
  }
  /* The fold collapses a ring's own landmarks when the view zooms past it. */
  .fold {
    display: grid;
    grid-template-rows: 1fr;
    transition: grid-template-rows var(--t-med) var(--ease);
  }
  .is-outside > .fold {
    grid-template-rows: 0fr;
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
    min-height: 0;
    margin: 0;
    padding: 0;
    overflow: hidden;
    list-style: none;
  }
  .chips li {
    margin: 2px 0;
  }
  .chip {
    padding: var(--sp-1) var(--sp-3);
    border: 1px solid color-mix(in oklab, var(--ring) 45%, transparent);
    border-radius: 999px;
    background: var(--surface);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.4;
    cursor: pointer;
  }
  .chip:hover {
    border-color: var(--ring);
  }
  .chip[aria-pressed='true'] {
    border-color: var(--ring);
    background: color-mix(in oklab, var(--ring) 28%, var(--surface));
  }
  .ring-name:focus-visible,
  .chip:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .panel {
    min-width: 0;
    min-height: 22rem;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text);
  }
  .panel h4 {
    margin: var(--sp-1) 0 var(--sp-2);
    font-family: var(--font-display);
    font-size: var(--fs-3);
    line-height: 1.2;
    color: var(--text);
  }
  .panel p {
    margin: 0 0 var(--sp-2);
  }
  .eyebrow {
    --ring: var(--text-3);
    color: var(--text-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .label {
    margin-top: var(--sp-3) !important;
    margin-bottom: 2px !important;
    color: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .panel.is-inline {
    min-height: 0;
    padding: var(--sp-3);
    border-left: 3px solid var(--ring);
    border-radius: var(--r-chip);
    background: var(--surface);
    font-size: var(--fs-0);
  }
  .panel.is-inline h4 {
    font-size: var(--fs-2);
  }
  .quiet,
  .loading {
    color: var(--text-2);
  }
  .modules {
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .panel a {
    color: var(--text);
    text-decoration: underline;
    text-decoration-color: var(--text-3);
    text-underline-offset: 3px;
  }
  .panel a:hover {
    text-decoration-color: var(--text);
  }
</style>
