<!--
  Slider: a labeled fader with its value printed beside the label.

    <Slider label="Learning rate" bind:value={lr} min={0.001} max={1} log
            format={(v) => fmt(v, 3)} kind="param" />
-->
<script lang="ts">
  import type { ColorKind } from './kinds';
  import { fmtAuto } from '@core/format';
  import Named from './Named.svelte';

  interface Props {
    /** `Backticks` mark a short name that the prompt uses too: "`h`, the gap". */
    label: string;
    value: number;
    min?: number;
    max?: number;
    /** Step of the value. With `log`, the step applies to the exponent and is ignored. */
    step?: number;
    /** Logarithmic scale (min must be > 0). */
    log?: boolean;
    /** How the value is printed. */
    format?: (value: number) => string;
    /** Color of the filled track: the kind of thing this knob controls. */
    kind?: ColorKind;
    disabled?: boolean;
    /** Minimum width of the control, e.g. "14rem". */
    width?: string;
    /** Called on every change, with the new value. */
    oninput?: (value: number) => void;
  }

  let {
    label,
    value = $bindable(),
    min = 0,
    max = 1,
    step = 0.01,
    log = false,
    format = fmtAuto,
    kind,
    disabled = false,
    width = '12rem',
    oninput,
  }: Props = $props();

  const RES = 1000;
  const toPos = (v: number) =>
    log ? (Math.log(v / min) / Math.log(max / min)) * RES : ((v - min) / (max - min)) * RES;
  const fromPos = (p: number) => {
    if (log) return min * Math.pow(max / min, p / RES);
    const raw = min + (p / RES) * (max - min);
    const snapped = Math.round(raw / step) * step;
    return Math.min(max, Math.max(min, Number(snapped.toFixed(10))));
  };

  const pos = $derived(Math.min(RES, Math.max(0, toPos(value))));

  function set(next: number) {
    if (next === value) return;
    value = next;
    oninput?.(value);
  }

  function handle(event: Event) {
    const input = event.currentTarget as HTMLInputElement;
    set(fromPos(Number(input.value)));
    // When the value snaps back to the step it was on, the thumb must snap back too.
    input.value = String(pos);
  }

  /** Arrow keys move one `step` (a hundredth of the scale with `log`), Page Up/Down ten. */
  function onkeydown(event: KeyboardEvent) {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    const moves: Record<string, number> = {
      ArrowRight: 1,
      ArrowUp: 1,
      ArrowLeft: -1,
      ArrowDown: -1,
      PageUp: 10,
      PageDown: -10,
    };
    const move = moves[event.key];
    if (!move) return;
    event.preventDefault();
    const next = log
      ? fromPos(toPos(value) + (move * RES) / 100)
      : (Math.round(value / step) + move) * step;
    set(Math.min(max, Math.max(min, Number(next.toFixed(10)))));
  }
</script>

<label
  class="slider"
  class:is-disabled={disabled}
  style:--w={width}
  style:--p={pos / RES}
  style:--fill={kind ? `var(--c-${kind})` : 'var(--text)'}
>
  <span class="row">
    <span class="label"><Named text={label} /></span>
    <output class="value">{format(value)}</output>
  </span>
  <input
    type="range"
    min="0"
    max={RES}
    step="any"
    value={pos}
    {disabled}
    oninput={handle}
    {onkeydown}
    aria-label={label.replaceAll('`', '')}
    aria-valuetext={format(value)}
  />
</label>

<style>
  .slider {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    flex: 1 1 var(--w);
    min-width: min(100%, var(--w));
    max-width: 24rem;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .row {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: var(--sp-3);
  }
  .value {
    color: var(--text);
    font-variant-numeric: tabular-nums;
    font-weight: 600;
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
      var(--fill) calc(var(--p) * 100%),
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
    background: var(--fill);
  }
  input::-webkit-slider-thumb {
    appearance: none;
    width: 14px;
    height: 22px;
    margin-top: -8px;
    border-radius: 3px;
    background: var(--text);
    border: 0;
    box-shadow:
      inset 0 0 0 1px var(--surface),
      inset 0 0 0 2px var(--text),
      0 2px 4px rgb(0 0 0 / 0.4);
    background-image: linear-gradient(var(--surface), var(--surface));
    background-size: 6px 2px;
    background-position: center;
    background-repeat: no-repeat;
  }
  input::-moz-range-thumb {
    width: 14px;
    height: 22px;
    border-radius: 3px;
    background: var(--text);
    border: 1px solid var(--surface);
  }
  input:focus-visible {
    outline: none;
  }
  input:focus-visible::-webkit-slider-thumb {
    outline: var(--focus);
    outline-offset: 2px;
  }
  input:focus-visible::-moz-range-thumb {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .is-disabled {
    opacity: 0.45;
  }
  .is-disabled input {
    cursor: default;
  }
</style>
