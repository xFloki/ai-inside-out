<!--
  TODO(scaffold): two lines on what this scene shows, step by step.
  Rename the file after what it shows (GradientDescentLab, not LinearRegressionPiece).

  This is the lesson's star piece: a Scene whose picture is a function of the timeline,
  so it can be played, stepped, scrubbed and captured (`pnpm capture m05_llms/l06_efficient_inference`).
  Nothing here may depend on the clock or on Math.random(): derive everything from `tl`.

  The numbers come from the Python export: web/public/data/m05_llms/l06_efficient_inference/example.json,
  written by `uv run python -m lessons.m05_llms.l06_efficient_inference.export`.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Readout, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';

  const LESSON = 'm05_llms/l06_efficient_inference';
  const STEPS = 8; // TODO(scaffold): the number of steps the scene really has
  const SECONDS_PER_STEP = 1;

  // The shape of example.json, exactly as export.py writes it.
  interface Example {
    x: number[];
    y: number[];
  }

  let example = $state<Example | null>(null);
  const tl = new Timeline({ duration: STEPS * SECONDS_PER_STEP, steps: STEPS });

  onMount(async () => {
    example = await loadData<Example>(LESSON, 'example');
  });

  const ready = $derived(example !== null);
  // Everything on screen derives from the timeline's step (and tl.stepT, 0 to 1 inside a step).
  const k = $derived(Math.min(STEPS - 1, tl.step));
  const x = $derived(example?.x[k] ?? 0);
  const y = $derived(example?.y[k] ?? 0);
</script>

<Piece
  id="efficient-inference"
  title="TODO(scaffold): what the scene shows"
  data="real"
  prompt="TODO(scaffold): press play, then one thing to try."
  source="lessons/m05_llms/l06_efficient_inference/export.py"
  onreset={() => tl.reset()}
>
  <Scene timeline={tl} {ready} autoplay>
    {#snippet children()}
      {#if example}
        <ol class="values" aria-label="The exported inputs. The current step is highlighted.">
          {#each example.x as value, i (i)}
            <li class:is-current={i === k} class:is-done={i < k}>{fmt(value)}</li>
          {/each}
        </ol>
      {:else}
        <p class="loading">Loading…</p>
      {/if}
    {/snippet}

    {#snippet caption()}
      TODO(scaffold): say what happens at step {k + 1}, in words a learner can check against the
      picture.
    {/snippet}

    {#snippet position()}
      step {k + 1}/{STEPS}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="input" value={fmt(x)} kind="token" />
    <Readout label="output" value={fmt(y)} kind="prob" />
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
    color: var(--inst-ink-3);
  }
  .values li.is-done {
    color: var(--inst-ink-2);
  }
  .values li.is-current {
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
