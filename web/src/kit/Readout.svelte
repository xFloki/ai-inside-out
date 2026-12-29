<!--
  Readout: a named number on the instrument, like a panel meter.

    <Readout label="loss" value={fmt(loss, 3)} kind="grad" />
    <Readout label="w" value={fmt(w)} kind="param" hint="slope" />

  The swatch carries the kind's colour; the number itself stays in text ink.
-->
<script lang="ts">
  import type { ColorKind } from './kinds';

  interface Props {
    label: string;
    /** Already formatted (use the helpers in lib/core/format). */
    value: string;
    kind?: ColorKind;
    /** Small note after the label. */
    hint?: string;
    /** Large numerals, for the one number that matters most. */
    large?: boolean;
  }

  let { label, value, kind, hint, large = false }: Props = $props();
</script>

<div class="readout" class:is-large={large}>
  <span class="label">
    {#if kind}<span class="swatch" style:background={`var(--c-${kind})`} aria-hidden="true"
      ></span>{/if}
    {label}
    {#if hint}<span class="hint">{hint}</span>{/if}
  </span>
  <span class="value">{value}</span>
</div>

<style>
  .readout {
    display: flex;
    flex-direction: column;
    gap: 0.1rem;
    font-family: var(--font-mono);
    min-width: 4.5rem;
  }
  .label {
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
    font-size: var(--fs-00);
    color: var(--text-2);
    white-space: nowrap;
  }
  .swatch {
    width: 0.6rem;
    height: 0.6rem;
    border-radius: 2px;
  }
  .hint {
    color: var(--text-3);
  }
  .value {
    font-size: 1.125rem;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    color: var(--text);
    line-height: 1.2;
  }
  .is-large .value {
    font-size: 1.75rem;
  }
</style>
