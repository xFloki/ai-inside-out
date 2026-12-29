<!--
  FillGaps: the trained diffusion model running in the browser. The learner writes a line with
  gaps, and the model fills them one character per round, looking at both sides.

  Weights: diffusion.bin, written by lessons/m11_beyond_transformers/l02_text_diffusion/train.py.
  The model itself is engine.ts, tested against Python.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Scene, Timeline } from '@kit';
  import { loadTensors } from '@core/data';
  import { createRng } from '@core/rng';
  import CellLegend from './CellLegend.svelte';
  import CharCells from './CharCells.svelte';
  import { decode, encode, LENGTH, MASK, unmaskRound, type Weights } from './engine';

  const PRESETS = [
    { name: 'A key', text: 'the _____ key opens the green ______________' },
    { name: 'Two gaps', text: 'the ______ key opens the ______ gate.' },
    { name: 'A guard', text: '___ _____________ the bridge.' },
    { name: 'Nothing', text: '_'.repeat(LENGTH) },
  ];

  let weights = $state.raw<Weights | null>(null);
  let failed = $state(false);
  let text = $state(PRESETS[0].text);
  /** The line after every round. Only the first entry until the learner presses Fill. */
  let frames = $state.raw<number[][]>([toIds(PRESETS[0].text)]);
  let tl = $state.raw(new Timeline({ duration: 1, steps: 1 }));
  /** The first seed. From here on, Two gaps shows both of its answers within three presses. */
  const FIRST_SEED = 11;
  let seed = FIRST_SEED;

  onMount(async () => {
    try {
      weights = await loadTensors('m11_beyond_transformers/l02_text_diffusion', 'diffusion');
    } catch {
      failed = true;
    }
  });

  function toIds(line: string): number[] {
    return encode(line.toLowerCase().replaceAll('_', '#'));
  }
  const given = $derived(toIds(text).map((id) => id !== MASK));
  const gaps = $derived(given.filter((g) => !g).length);

  const at = $derived(Math.min(tl.atEnd ? frames.length - 1 : tl.step, frames.length - 1));
  const canvas = $derived(frames[at]);
  const before = $derived(at > 0 ? decode(frames[at - 1]) : undefined);

  function show(next: number[][]) {
    tl.pause();
    frames = next;
    tl = new Timeline({ duration: Math.max(1, 0.12 * next.length), steps: next.length });
  }

  function load(line: string) {
    text = line;
    show([toIds(line)]);
  }

  /** Runs every round at once, then plays them back. */
  function fill() {
    if (!weights || gaps === 0) return;
    const rng = createRng(seed++);
    const rounds = [toIds(text)];
    while (rounds.at(-1)!.includes(MASK)) {
      rounds.push(unmaskRound(weights, rounds.at(-1)!, 1, rng));
    }
    show(rounds);
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) tl.seek(tl.duration);
    else tl.play();
  }

  function reset() {
    seed = FIRST_SEED;
    load(PRESETS[0].text);
  }
</script>

<Piece
  id="fill-the-gaps"
  title="Fill the gaps, from both sides"
  data="real"
  prompt="Press Fill. Which word told the model the color of the key? Then try Two gaps, a few times."
  source="lessons/m11_beyond_transformers/l02_text_diffusion/diffusion.py"
  onreset={reset}
  grid={false}
>
  <div class="gaps">
    <label>
      <span>
        Your line. An underscore is a gap; the model knows small letters, spaces and periods.
      </span>
      <input
        type="text"
        value={text}
        maxlength={LENGTH}
        spellcheck="false"
        autocapitalize="off"
        autocomplete="off"
        oninput={(e) => load(e.currentTarget.value)}
      />
    </label>
    <!-- A Scene keeps the timeline it starts with, so a new line needs a new Scene. -->
    {#key tl}
      <Scene timeline={tl} transport={frames.length > 1}>
        {#snippet children()}
          <CharCells text={decode(canvas)} {before} {given} label="The line" />
        {/snippet}
        {#snippet position()}round {at}{/snippet}
      </Scene>
    {/key}
    <CellLegend given />
    <p class="status" aria-live="polite">
      {#if failed}
        The model could not be loaded.
      {:else if !weights}
        Loading 156,637 parameters…
      {:else if gaps === 0}
        No gaps: type some underscores.
      {:else if frames.length === 1}
        {gaps} gaps, one per round
      {:else if canvas.includes(MASK)}
        {canvas.filter((id) => id === MASK).length} characters to go
      {:else}
        Done. Press Fill again: is the answer always different?
      {/if}
    </p>
  </div>
  {#snippet controls()}
    <Button variant="solid" onclick={fill} disabled={!weights || gaps === 0}>Fill</Button>
    {#each PRESETS as preset (preset.name)}
      <Button variant="quiet" onclick={() => load(preset.text)}>{preset.name}</Button>
    {/each}
  {/snippet}
</Piece>

<style>
  .gaps {
    display: grid;
    gap: var(--sp-4);
  }
  label {
    display: grid;
    gap: var(--sp-2);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  input {
    width: 100%;
    max-width: 46rem;
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 1rem;
  }
  input:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .status {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
</style>
