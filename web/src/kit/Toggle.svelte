<!--
  Toggle: a slide switch for an on/off option.

    <Toggle label="Show residuals" bind:checked={showResiduals} />
-->
<script lang="ts">
  interface Props {
    label: string;
    checked: boolean;
    disabled?: boolean;
    onchange?: (checked: boolean) => void;
  }

  let { label, checked = $bindable(), disabled = false, onchange }: Props = $props();
</script>

<label class="toggle" class:is-disabled={disabled}>
  <input
    type="checkbox"
    role="switch"
    bind:checked
    {disabled}
    onchange={() => onchange?.(checked)}
  />
  <span class="track" aria-hidden="true"><span class="thumb"></span></span>
  <span class="label">{label}</span>
</label>

<style>
  .toggle {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
    min-height: 2rem;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
    cursor: pointer;
    user-select: none;
  }
  input {
    position: absolute;
    opacity: 0;
    width: 1px;
    height: 1px;
  }
  .track {
    flex: none;
    width: 2.25rem;
    height: 1.25rem;
    border-radius: 0.625rem;
    border: 1px solid var(--line);
    background: var(--surface);
    padding: 2px;
    transition: background var(--t-fast) var(--ease);
  }
  .thumb {
    display: block;
    width: 0.875rem;
    height: 0.875rem;
    border-radius: 50%;
    background: var(--text-3);
    transition:
      transform var(--t-fast) var(--ease),
      background var(--t-fast) var(--ease);
  }
  input:checked + .track {
    background: var(--text);
    border-color: var(--text);
  }
  input:checked + .track .thumb {
    transform: translateX(1rem);
    background: var(--surface);
  }
  input:checked ~ .label {
    color: var(--text);
  }
  input:focus-visible + .track {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .is-disabled {
    opacity: 0.45;
    cursor: default;
  }
</style>
