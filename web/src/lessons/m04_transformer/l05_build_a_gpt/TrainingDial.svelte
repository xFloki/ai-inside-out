<!--
  The training dial: pick one of the saved checkpoints. The curve is the validation
  loss measured during training; the dots are the checkpoints the page can load.
-->
<script lang="ts">
  import { fmt, fmtPct } from '@core/format';
  import type { ModelInfo } from './types';

  interface Props {
    info: ModelInfo;
    /** Index of the selected checkpoint. */
    index: number;
    /** True while that checkpoint's weights are being fetched. */
    loading: boolean;
    onchange: (index: number) => void;
  }

  let { info, index, loading, onchange }: Props = $props();

  const W = 320;
  const H = 64;
  const PAD = 6;
  // Most of the learning happens early, so the step axis is logarithmic.
  const xOf = (step: number) => Math.log(step + 20);
  const xMax = $derived(xOf(info.training.max_steps));
  const xMin = xOf(0);
  const lossMax = $derived(Math.max(...info.evals.val_loss));
  const lossMin = $derived(Math.min(...info.evals.val_loss));
  const px = (step: number) => PAD + ((xOf(step) - xMin) / (xMax - xMin)) * (W - 2 * PAD);
  const py = (loss: number) => PAD + (1 - (loss - lossMin) / (lossMax - lossMin || 1)) * (H - 2 * PAD);
  const curve = $derived(
    info.evals.step.map((s, i) => `${i ? 'L' : 'M'}${px(s).toFixed(1)},${py(info.evals.val_loss[i]).toFixed(1)}`).join(''),
  );
  const current = $derived(info.checkpoints[index]);
  const uid = $props.id();
</script>

<div class="dial">
  <div class="top">
    <label class="label" for={uid}>Training</label>
    <span class="value">
      step {current.step.toLocaleString('en-US')}
      <span class="of">of {info.training.max_steps.toLocaleString('en-US')}</span>
      {#if loading}<span class="loading">loading weights…</span>{/if}
    </span>
  </div>

  <svg viewBox={`0 0 ${W} ${H}`} class="curve" role="img" aria-label="Validation loss during training">
    <path d={curve} fill="none" stroke="var(--c-grad)" stroke-width="1.5" vector-effect="non-scaling-stroke" />
    {#each info.checkpoints as c, i (c.name)}
      <circle
        cx={px(c.step)}
        cy={py(c.val_loss)}
        r={i === index ? 4.5 : 2.5}
        fill={i === index ? 'var(--text)' : 'var(--c-grad)'}
        stroke="var(--surface)"
        stroke-width="1.5"
      />
    {/each}
  </svg>

  <input
    id={uid}
    type="range"
    min="0"
    max={info.checkpoints.length - 1}
    step="1"
    value={index}
    style:--p={index / (info.checkpoints.length - 1)}
    aria-valuetext={`step ${current.step}`}
    oninput={(event) => onchange(Number(event.currentTarget.value))}
  />

  <p class="reading">
    loss <strong>{fmt(current.val_loss_int8, 2)}</strong>: on text it has never seen, the right character gets
    <strong>{fmtPct(Math.exp(-current.val_loss_int8), 1)}</strong> on average
  </p>
</div>

<style>
  .dial {
    display: grid;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
    min-width: 0;
  }
  .top {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: var(--sp-3);
    flex-wrap: wrap;
  }
  .label {
    color: var(--text-2);
  }
  .value {
    color: var(--text);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  .of,
  .loading {
    color: var(--text-3);
    font-weight: 400;
  }
  .loading {
    margin-left: 0.6em;
  }
  .curve {
    display: block;
    width: 100%;
    height: 4rem;
    overflow: visible;
  }
  input {
    appearance: none;
    width: 100%;
    height: 1.75rem;
    margin: 0;
    background: transparent;
    cursor: pointer;
  }
  input::-webkit-slider-runnable-track {
    height: 6px;
    border-radius: 3px;
    background: linear-gradient(90deg, var(--c-grad) calc(var(--p) * 100%), var(--line) calc(var(--p) * 100%));
  }
  input::-moz-range-track {
    height: 6px;
    border-radius: 3px;
    background: var(--line);
  }
  input::-moz-range-progress {
    height: 6px;
    border-radius: 3px;
    background: var(--c-grad);
  }
  input::-webkit-slider-thumb {
    appearance: none;
    width: 14px;
    height: 22px;
    margin-top: -8px;
    border-radius: 3px;
    background: var(--text);
    border: 0;
  }
  input::-moz-range-thumb {
    width: 14px;
    height: 22px;
    border-radius: 3px;
    background: var(--text);
    border: 0;
  }
  input:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .reading {
    margin: 0;
    font-size: var(--fs-00);
    line-height: 1.4;
    color: var(--text-2);
  }
  .reading strong {
    color: var(--text);
  }
</style>
