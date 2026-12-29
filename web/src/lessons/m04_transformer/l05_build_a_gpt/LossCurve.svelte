<!--
  Loss during training on a logarithmic step axis, with the saved checkpoints as dots.
  Used by the training dial and by the "noise to language" scene.
-->
<script lang="ts">
  import { ElementSize } from '@kit';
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
    /** Space the checkpoints evenly, to line up with a slider that steps through them. */
    even?: boolean;
    onpick?: (index: number) => void;
  }

  let {
    info,
    index,
    showTrain = false,
    axes = false,
    height = 64,
    even = false,
    onpick,
  }: Props = $props();

  // Laid out in real pixels, so the labels keep their size at any width.
  const box = new ElementSize(320, 64);
  const W = $derived(box.width);
  const pad = $derived(axes ? { l: 42, r: 16, t: 10, b: 40 } : { l: 8, r: 8, t: 14, b: 8 });
  // Most of the learning happens early, so the step axis is logarithmic.
  const saved = $derived(info.checkpoints.map((c) => c.step));
  function xOf(step: number): number {
    if (!even) return Math.log(step + 20);
    const next = saved.findIndex((s) => s >= step);
    if (next <= 0) return 0;
    return next - 1 + (step - saved[next - 1]) / (saved[next] - saved[next - 1]);
  }
  const xMin = $derived(xOf(0));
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

<div class="curve" use:box.observe>
  <svg
    viewBox={`0 0 ${W} ${height}`}
    width={W}
    {height}
    role="img"
    aria-label="Loss during training"
  >
    {#if axes}
      {#each [lossMax, (lossMax + lossMin) / 2, lossMin] as tick (tick)}
        <line x1={pad.l} x2={W - pad.r} y1={py(tick)} y2={py(tick)} stroke="var(--grid-strong)" />
        <text x={pad.l - 12} y={py(tick)} class="tick" text-anchor="end" dominant-baseline="middle">
          {fmt(tick, 1)}
        </text>
      {/each}
      {#each xTicks as tick (tick)}
        <text x={px(tick)} y={height - 24} class="tick" text-anchor="middle">
          {tick.toLocaleString('en-US')}
        </text>
      {/each}
      <text x={pad.l + 12} y={pad.t + 4} class="tick">loss</text>
      <text x={(pad.l + W - pad.r) / 2} y={height - 5} class="tick" text-anchor="middle">
        training step (log scale)
      </text>
    {/if}
    {#if even}
      <text x={px(0) + 16} y={py(info.checkpoints[0].val_loss) - 1} class="tick">
        {fmt(info.checkpoints[0].val_loss, 2)} loss on unseen text
      </text>
    {/if}
    {#if showTrain}
      <path d={line(info.evals.train_loss)} fill="none" stroke="var(--text-3)" stroke-width="1.5" />
    {/if}
    <path d={line(info.evals.val_loss)} fill="none" stroke="var(--c-grad)" stroke-width="2" />
    {#each info.checkpoints as c, i (c.name)}
      <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
      <circle
        cx={px(c.step)}
        cy={py(c.val_loss)}
        r={i === index ? 6 : 4}
        fill={i === index ? 'var(--text)' : 'var(--c-grad)'}
        stroke="var(--surface)"
        stroke-width="1.5"
        class={{ pickable: !!onpick }}
        onclick={() => onpick?.(i)}
      />
    {/each}
  </svg>
</div>

<style>
  .curve {
    min-width: 0;
  }
  svg {
    display: block;
    overflow: visible;
  }
  .tick {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    fill: var(--text-3);
  }
  .pickable {
    cursor: pointer;
  }
</style>
