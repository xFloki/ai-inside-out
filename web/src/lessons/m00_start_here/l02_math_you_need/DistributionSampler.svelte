<!--
  Logits become probabilities (softmax), and sampling from the probabilities gives
  frequencies that approach them as the number of draws grows.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Legend, Piece, Readout, Segmented, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount, fmtPct } from '@core/format';
  import { softmax, sum } from '@core/math';
  import { createRng, sampleIndex } from '@core/rng';

  const LESSON = 'm00_start_here/l02_math_you_need';
  const DRAWS = [10, 100, 1000, 10000];

  interface Distribution {
    context: string;
    options: string[];
    logits: number[];
  }

  // Shown until distribution.json arrives; export.py writes the same values.
  let context = $state('The cat sat on the');
  let options = $state(['mat', 'sofa', 'roof', 'moon']);
  let start = $state([2, 1, 0.5, -1]);
  let logits = $state([2, 1, 0.5, -1]);
  let draws = $state(100);
  let seed = $state(0);

  onMount(async () => {
    const data = await loadData<Distribution>(LESSON, 'distribution');
    context = data.context;
    options = data.options;
    start = data.logits;
    logits = [...data.logits];
  });

  const probs = $derived(softmax(logits));
  const frequencies = $derived.by(() => {
    const rng = createRng(seed + 1);
    const counts = new Array<number>(probs.length).fill(0);
    for (let i = 0; i < draws; i++) counts[sampleIndex(rng, probs)]++;
    return counts.map((c) => c / draws);
  });
  const worstGap = $derived(Math.max(...probs.map((p, i) => Math.abs(p - frequencies[i]))));

  function reset() {
    logits = [...start];
    draws = 100;
    seed = 0;
  }
</script>

<Piece
  id="distribution"
  title="From logits to probabilities to samples"
  data="illustrative"
  prompt="Set the draws to 10 and press Draw again a few times. Then try 10K."
  source="lessons/m00_start_here/l02_math_you_need/probability.py"
  width="text"
  onreset={reset}
>
  <p class="context">{context} <span class="blank">___</span></p>
  <div class="rows">
    {#each options as option, i (option)}
      <div class="row">
        <Slider
          label={option}
          bind:value={logits[i]}
          min={-3}
          max={3}
          step={0.1}
          kind="vector"
          width="9rem"
          format={(v) => fmt(v, 1)}
        />
        <div
          class="bar"
          role="img"
          aria-label={`${option}: probability ${fmtPct(probs[i])}, sampled ${fmtPct(frequencies[i])}`}
        >
          <span class="fill" style:width={`${probs[i] * 100}%`}></span>
          <span class="mark" style:left={`${frequencies[i] * 100}%`}></span>
        </div>
        <span class="pct">{fmtPct(probs[i])}</span>
      </div>
    {/each}
  </div>

  {#snippet readout()}
    <Readout label="sum of probabilities" value={fmt(sum(probs))} kind="prob" />
    <Readout label="draws" value={fmtCount(draws)} />
    <Readout label="largest gap" value={fmtPct(worstGap)} hint="frequency vs probability" />
    <Legend
      items={[
        { kind: 'vector', label: 'logit', mark: 'line' },
        { kind: 'prob', label: 'probability', mark: 'box' },
        { kind: 'neutral', label: 'share of the draws', mark: 'dot' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Draws"
      bind:value={draws}
      options={DRAWS.map((n) => ({ value: n, label: fmtCount(n) }))}
    />
    <Button onclick={() => seed++}>Draw again</Button>
  {/snippet}
</Piece>

<style>
  .context {
    margin: 0 0 var(--sp-4);
    font-family: var(--font-mono);
    font-size: var(--fs-2);
    color: var(--c-token);
  }
  .blank {
    color: var(--text-3);
  }
  .rows {
    display: grid;
    gap: var(--sp-3);
  }
  .row {
    display: grid;
    grid-template-columns: minmax(8rem, 11rem) minmax(4rem, 1fr) 3.6rem;
    gap: var(--sp-4);
    align-items: end;
  }
  @media (max-width: 540px) {
    .row {
      grid-template-columns: 1fr 3.6rem;
      gap: var(--sp-2) var(--sp-3);
    }
    .row > :global(:first-child) {
      grid-column: 1 / -1;
    }
  }
  .bar {
    position: relative;
    height: 18px;
    margin-bottom: 3px;
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
    box-shadow: inset 0 0 0 1px var(--line);
  }
  .fill {
    position: absolute;
    inset: 0 auto 0 0;
    border-radius: var(--r-chip);
    background: var(--c-prob);
    transition: width var(--t-fast) var(--ease);
  }
  .mark {
    position: absolute;
    top: 50%;
    width: 12px;
    height: 12px;
    margin: -6px 0 0 -6px;
    border-radius: 50%;
    background: var(--c-neutral);
    box-shadow: 0 0 0 2px var(--surface);
  }
  .pct {
    font-family: var(--font-mono);
    font-size: var(--fs-1);
    font-variant-numeric: tabular-nums;
    text-align: right;
    color: var(--text);
    margin-bottom: 2px;
  }
</style>
