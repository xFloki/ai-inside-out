<!--
  The training dial: pick one of the saved checkpoints. The curve is the validation
  loss measured during training; the dots are the checkpoints the page can load.
-->
<script lang="ts">
  import { fmt, fmtPct } from '@core/format';
  import LossCurve from './LossCurve.svelte';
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

  <LossCurve {info} {index} even onpick={onchange} />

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
    loss <strong>{fmt(current.val_loss, 2)}</strong> on text it has never seen: the same as giving
    the right character a chance of
    <strong>{fmtPct(Math.exp(-current.val_loss), 1)}</strong> every time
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
    background: linear-gradient(
      90deg,
      var(--text-2) calc(var(--p) * 100%),
      var(--line) calc(var(--p) * 100%)
    );
  }
  input::-moz-range-track {
    height: 6px;
    border-radius: 3px;
    background: var(--line);
  }
  input::-moz-range-progress {
    height: 6px;
    border-radius: 3px;
    background: var(--text-2);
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
