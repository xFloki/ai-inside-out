<!-- The 16 hidden neurons, each as a picture of its 144 weights on the glass. -->
<script lang="ts">
  import { PixelMap } from '@kit';
  import type { Net } from './network';
  import { SIDE } from './rune';

  /** `from`: show how far the weights have moved from these, instead of the weights. */
  let { net, from = null }: { net: Net; from?: Net | null } = $props();
  const maps = $derived(
    net[0].map((row, j) => row.slice(0, SIDE * SIDE).map((w, i) => (from ? w - from[0][j][i] : w))),
  );
  const top = $derived(Math.max(from ? 0.005 : 0.05, ...maps.flat().map(Math.abs)));
</script>

<figure>
  <figcaption>
    {from ? 'How the 16 hidden neurons have changed. Gray: not at all.' : 'The 16 hidden neurons.'} Orange
    squares want ink there, blue ones do not.
  </figcaption>
  <div class="maps">
    {#each maps as values, j (j)}
      <PixelMap
        {values}
        rows={SIDE}
        cols={SIDE}
        diverging
        max={top}
        label="Hidden neuron {j + 1}"
      />
    {/each}
  </div>
</figure>

<style>
  figure {
    margin: var(--sp-4) 0 0;
  }
  figcaption {
    margin-bottom: var(--sp-2);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .maps {
    display: grid;
    grid-template-columns: repeat(8, 1fr);
    gap: var(--sp-1);
  }
</style>
