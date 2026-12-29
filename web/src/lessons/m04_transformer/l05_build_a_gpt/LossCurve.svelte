<!--
  Loss during training on a logarithmic step axis, with the saved checkpoints as dots.
  Used by the training dial and by the "noise to language" scene.
-->
<script lang="ts">
  import { fmt } from '@core/format';
  import type { ModelInfo } from './types';

  interface Props {
    info: ModelInfo;
    /** Index of the highlighted checkpoint. */
    index: number;
    /** Also draw the loss on the training text. */
    showTrain?: boolean;
    /** Draw axis labels (off for the small dial). */
    axes?: boolean;
    height?: number;
    onpick?: (index: number) => void;
  }

  let { info, index, showTrain = false, axes = false, height = 64, onpick }: Props = $props();

  const W = 320;
  const pad = $derived(axes ? { l: 30, r: 8, t: 8, b: 20 } : { l: 6, r: 6, t: 6, b: 6 });
  // Most of the learning happens early, so the step axis is logarithmic.
  const xOf = (step: number) => Math.log(step + 20);
  const xMin = xOf(0);
  const xMax = $derived(xOf(info.training.max_steps));
  const all = $derived(
    showTrain ? [...info.evals.val_loss, ...info.evals.train_loss] : info.evals.val_loss,
  );
  const lossMax = $derived(Math.max(...all));
  const lossMin = $derived(Math.min(...all));
  const px = (step: number) => pad.l + ((xOf(step) - xMin) / (xMax - xMin)) * (W - pad.l - pad.r);
  const py = (loss: number) =>
    pad.t + (1 - (loss - lossMin) / (lossMax - lossMin || 1)) * (height - pad.t - pad.b);
  const line = (values: number[]) =>
    info.evals.step
      .map((s, i) => `${i ? 'L' : 'M'}${px(s).toFixed(1)},${py(values[i]).toFixed(1)}`)
      .join('');
  const xTicks = $derived(
    info.checkpoints
      .map((c) => c.step)
      .filter((s) => [0, 100, 1000].includes(s) || s === info.training.max_steps),
  );
</script>

<svg
  viewBox={`0 0 ${W} ${height}`}
  class="curve"
  style:aspect-ratio={`${W} / ${height}`}
  role="img"
  aria-label="Loss during training"
>
  {#if axes}
    {#each [lossMax, (lossMax + lossMin) / 2, lossMin] as tick (tick)}
      <line
        x1={pad.l}
        x2={W - pad.r}
        y1={py(tick)}
        y2={py(tick)}
        stroke="var(--grid-strong)"
        vector-effect="non-scaling-stroke"
      />
      <text x={pad.l - 4} y={py(tick)} class="tick" text-anchor="end" dominant-baseline="middle">
        {fmt(tick, 1)}
      </text>
    {/each}
    {#each xTicks as tick (tick)}
      <text x={px(tick)} y={height - 5} class="tick" text-anchor="middle">
        {tick.toLocaleString('en-US')}
      </text>
    {/each}
  {/if}
  {#if showTrain}
    <path
      d={line(info.evals.train_loss)}
      fill="none"
      stroke="var(--text-3)"
      stroke-width="1.25"
      vector-effect="non-scaling-stroke"
    />
  {/if}
  <path
    d={line(info.evals.val_loss)}
    fill="none"
    stroke="var(--c-grad)"
    stroke-width="1.5"
    vector-effect="non-scaling-stroke"
  />
  {#each info.checkpoints as c, i (c.name)}
    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
    <circle
      cx={px(c.step)}
      cy={py(c.val_loss)}
      r={i === index ? 4.5 : 2.5}
      fill={i === index ? 'var(--text)' : 'var(--c-grad)'}
      stroke="var(--surface)"
      stroke-width="1.5"
      class={{ pickable: !!onpick }}
      onclick={() => onpick?.(i)}
    />
  {/each}
</svg>

<style>
  .curve {
    display: block;
    width: 100%;
    height: auto;
    overflow: visible;
  }
  .tick {
    font-family: var(--font-mono);
    font-size: 8px;
    fill: var(--text-3);
  }
  .pickable {
    cursor: pointer;
  }
</style>
