<!--
  TODO(scaffold): two lines on what this piece shows and what the learner does with it.
  Rename the file after what it shows (GradientDescentLab, not LinearRegressionPiece).

  The numbers come from the lesson's export: web/public/data/m10_reinforcement_learning/l03_search_and_self_play/example.json,
  written by the lesson's export:
  uv run python -m lessons.m10_reinforcement_learning.l03_search_and_self_play.export
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';

  const LESSON = 'm10_reinforcement_learning/l03_search_and_self_play';

  // The shape of example.json, exactly as the export writes it.
  interface Example {
    x: number[];
    y: number[];
  }

  let example = $state<Example | null>(null);
  let chosen = $state(0);

  onMount(async () => {
    example = await loadData<Example>(LESSON, 'example');
  });

  const count = $derived(example?.x.length ?? 1);
  const x = $derived(example?.x[chosen] ?? 0);
  const y = $derived(example?.y[chosen] ?? 0);
</script>

<Piece
  id="search-and-self-play"
  title="TODO(scaffold): what the piece shows"
  data="real"
  prompt="TODO(scaffold): one thing to try first."
  source="lessons/m10_reinforcement_learning/l03_search_and_self_play/export.py"
  width="text"
  onreset={() => (chosen = 0)}
>
  {#if example}
    <ol class="values" aria-label="The exported inputs. The chosen one is highlighted.">
      {#each example.x as value, i (i)}
        <li class:is-chosen={i === chosen}>{fmt(value)}</li>
      {/each}
    </ol>
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet readout()}
    <Readout label="input" value={fmt(x)} kind="token" />
    <Readout label="output" value={fmt(y)} kind="prob" />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Which input"
      bind:value={chosen}
      min={0}
      max={count - 1}
      step={1}
      format={(value) => String(value + 1)}
    />
  {/snippet}
</Piece>

<style>
  /* Tokens only (web/src/styles/tokens.css): no hex, rgb() or named colors. */
  .values {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-1);
  }
  .values li {
    padding: var(--sp-1) var(--sp-2);
    border: 1px solid var(--inst-edge);
    border-radius: var(--r-chip);
    color: var(--inst-ink-2);
  }
  .values li.is-chosen {
    border-color: var(--c-token);
    color: var(--inst-ink);
  }
  .loading {
    margin: 0;
    min-height: 6rem;
    display: grid;
    place-items: center;
    color: var(--inst-ink-3);
  }
</style>
