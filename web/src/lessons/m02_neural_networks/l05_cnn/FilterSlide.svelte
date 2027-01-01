<!--
  FilterSlide: one 3x3 filter sliding over a 28x28 digit, one position per step.
  At every position: the patch under the filter, the nine products, their sum,
  and the feature map filling in.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    PixelMap,
    Segmented,
    Readout,
    Legend,
    Timeline,
    signMix,
    kindMix,
  } from '@kit';
  import { loadData, loadTensors } from '@core/data';
  import { fmt, fmtSigned } from '@core/format';
  import { LESSON, SIZE, correlate, fromPixels, patchProducts } from './cnn';

  interface Sample {
    label: number;
    pixels: number[];
  }
  interface Filters {
    vertical_edge: number[][];
    horizontal_edge: number[][];
  }

  const OUT = SIZE - 2; // 26: a 3x3 filter fits in 26 positions along each side
  const POSITIONS = OUT * OUT;
  const DIGITS = ['0', '3', '7'];
  /** The piece opens half-way, with the filter on the stroke of the 7. */
  const START = 407;
  const tl = new Timeline({ duration: 8, steps: POSITIONS });
  tl.goToStep(START);

  let samples = $state.raw<Sample[] | null>(null);
  let handMade = $state.raw<Filters | null>(null);
  let learned = $state.raw<Float32Array | null>(null);
  let failed = $state('');

  let digit = $state('7');
  let filter = $state<'vertical' | 'horizontal' | 'learned'>('vertical');
  let learnedIndex = $state('1');

  onMount(() => {
    Promise.all([
      loadData<{ examples: Sample[] }>(LESSON, 'samples'),
      loadData<Filters>(LESSON, 'filters'),
      loadTensors(LESSON, 'weights'),
    ])
      .then(([s, f, w]) => {
        samples = s.examples;
        handMade = f;
        learned = w['conv1.weight'].data as Float32Array;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const ready = $derived(samples !== null && handMade !== null && learned !== null);
  const image = $derived.by(() => {
    const sample = samples?.find((s) => s.label === Number(digit));
    return sample ? fromPixels(sample.pixels) : new Float32Array(SIZE * SIZE);
  });
  const kernel = $derived.by(() => {
    if (filter === 'learned' && learned) {
      const k = Number(learnedIndex) - 1;
      return Array.from(learned.subarray(k * 9, k * 9 + 9));
    }
    if (!handMade) return new Array<number>(9).fill(0);
    return (filter === 'horizontal' ? handMade.horizontal_edge : handMade.vertical_edge).flat();
  });
  const full = $derived(correlate(image, SIZE, kernel));
  const peak = $derived(Math.max(1e-6, ...Array.from(full, Math.abs)));
  const kernelPeak = $derived(Math.max(1e-6, ...kernel.map(Math.abs)));

  // Everything below is a function of the timeline's step.
  const position = $derived(Math.min(POSITIONS - 1, tl.step));
  const row = $derived(Math.floor(position / OUT));
  const col = $derived(position % OUT);
  const here = $derived(patchProducts(image, SIZE, kernel, row, col));
  const filled = $derived.by(() => {
    const out = new Float32Array(POSITIONS).fill(NaN);
    out.set(full.subarray(0, position + 1));
    return out;
  });

  function reset() {
    digit = '7';
    filter = 'vertical';
    learnedIndex = '1';
    tl.goToStep(START);
  }
</script>

<Piece
  id="filter-slide"
  title="One filter, every position"
  data="real"
  prompt="Press play, or move one step at a time to check a sum. Then switch to the horizontal-edge filter: the same digit, a different map."
  source="lessons/m02_neural_networks/l05_cnn/conv.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else}
    <Scene timeline={tl} {ready} speeds>
      {#snippet children()}
        <div class="slide">
          <div class="panel">
            <p class="cap">input, 28 × 28</p>
            <div class="frame-box">
              <PixelMap
                values={image}
                rows={SIZE}
                cols={SIZE}
                kind="token"
                max={1}
                label={`An MNIST ${digit}`}
                describe={(r, c, v) => `row ${r + 1}, column ${c + 1}: ${fmt(v, 2)}`}
              />
              <span
                class="frame"
                style:left={`${(col / SIZE) * 100}%`}
                style:top={`${(row / SIZE) * 100}%`}
                style:width={`${(3 / SIZE) * 100}%`}
                style:height={`${(3 / SIZE) * 100}%`}
              ></span>
            </div>
          </div>

          <div class="panel math">
            <p class="cap">patch × filter, cell by cell</p>
            <div class="grids">
              <div class="grid3" aria-label="The 3 by 3 patch under the filter">
                {#each here.patch as v, i (i)}
                  <span class="cell" style:background={kindMix('token', v * 0.45)}>
                    {fmt(v, 2)}
                  </span>
                {/each}
              </div>
              <span class="op">×</span>
              <div class="grid3" aria-label="The filter's nine weights">
                {#each kernel as w, i (i)}
                  <span class="cell" style:background={signMix((w / kernelPeak) * 0.7)}>
                    {fmt(w, 2)}
                  </span>
                {/each}
              </div>
              <span class="op">=</span>
              <div class="grid3" aria-label="The nine products">
                {#each here.products as p, i (i)}
                  <span class="cell" style:background={signMix((p / kernelPeak) * 0.7)}>
                    {fmt(p, 2)}
                  </span>
                {/each}
              </div>
            </div>
            <p class="sum">
              sum of the nine products
              <strong>{fmtSigned(here.sum, 2)}</strong>
            </p>
          </div>

          <div class="panel">
            <p class="cap">feature map, 26 × 26</p>
            <div class="frame-box">
              <PixelMap
                values={filled}
                rows={OUT}
                cols={OUT}
                diverging
                max={peak}
                label="The feature map, filled in up to the current position"
                describe={(r, c, v) =>
                  `rows ${r + 1} to ${r + 3}, columns ${c + 1} to ${c + 3}: ${fmtSigned(v, 2)}`}
              />
              <span
                class="frame"
                style:left={`${(col / OUT) * 100}%`}
                style:top={`${(row / OUT) * 100}%`}
                style:width={`${(1 / OUT) * 100}%`}
                style:height={`${(1 / OUT) * 100}%`}
              ></span>
            </div>
          </div>
        </div>
      {/snippet}
      {#snippet caption()}
        <p class="says">
          The filter sits on rows {row + 1} to {row + 3}, columns {col + 1} to {col + 3}. Nine
          multiplications and one sum give one number of the feature map. No border of zeros and no
          bias here, so the map is 26 × 26.
        </p>
      {/snippet}
    </Scene>
  {/if}

  {#snippet readout()}
    <Readout label="position" value={`${position + 1} of ${POSITIONS}`} />
    <Readout
      label="output here"
      value={fmtSigned(here.sum, 2)}
      kind={Math.abs(here.sum) < 0.005 ? 'neutral' : here.sum < 0 ? 'neg' : 'pos'}
    />
    <Legend
      items={[
        { kind: 'token', label: 'pixels' },
        { kind: 'pos', label: 'positive: like the filter' },
        { kind: 'neg', label: 'negative: its opposite' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Filter"
      bind:value={filter}
      options={[
        { value: 'vertical', label: 'Vertical edge (hand-made)' },
        { value: 'horizontal', label: 'Horizontal edge (hand-made)' },
        { value: 'learned', label: 'Learned by the network' },
      ]}
    />
    {#if filter === 'learned'}
      <Segmented
        label="Which learned filter"
        bind:value={learnedIndex}
        options={['1', '2', '3', '4', '5', '6', '7', '8']}
      />
    {/if}
    <Segmented label="Digit" bind:value={digit} options={DIGITS} />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6);
    color: var(--text-2);
  }
  .slide {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .cap {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .frame-box {
    position: relative;
  }
  .frame {
    position: absolute;
    box-sizing: border-box;
    border: 2px solid var(--text);
    border-radius: 2px;
    pointer-events: none;
  }
  .grids {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2);
  }
  .grid3 {
    display: grid;
    grid-template-columns: repeat(3, 2.6em);
    gap: 2px;
  }
  .cell {
    display: grid;
    place-items: center;
    height: 2.2em;
    border-radius: var(--r-chip);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  .op {
    color: var(--text-2);
  }
  .sum {
    margin: var(--sp-3) 0 0;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .sum strong {
    display: block;
    font-size: var(--fs-3);
    font-weight: 600;
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .says {
    margin: 0;
  }
  @media (max-width: 46rem) {
    .slide {
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    }
    .math {
      grid-column: 1 / -1;
      grid-row: 2;
    }
  }
</style>
