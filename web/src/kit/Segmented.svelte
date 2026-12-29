<!--
  Segmented: pick one of a few options (a bank of keys).

    <Segmented label="Dataset" bind:value={dataset}
               options={[{ value: 'line', label: 'Line' }, { value: 'curve', label: 'Curve' }]} />

  Options may also be plain strings: options={['SGD', 'Momentum', 'Adam']}.
-->
<script lang="ts" generics="T extends string | number">
  interface Option {
    value: T;
    label: string;
    disabled?: boolean;
  }

  interface Props {
    /** Names the group. Shown above the keys unless `hideLabel`. */
    label: string;
    options: readonly (Option | T)[];
    value: T;
    hideLabel?: boolean;
    disabled?: boolean;
    onchange?: (value: T) => void;
  }

  let {
    label,
    options,
    value = $bindable(),
    hideLabel = false,
    disabled = false,
    onchange,
  }: Props = $props();

  const uid = $props.id();
  const items = $derived(
    options.map((o): Option => (typeof o === 'object' ? o : { value: o, label: String(o) })),
  );

  function pick(v: T) {
    value = v;
    onchange?.(v);
  }
</script>

<fieldset class="segmented" {disabled}>
  <legend class:visually-hidden={hideLabel}>{label}</legend>
  <div class="keys">
    {#each items as item (item.value)}
      <label class="key" class:is-on={item.value === value}>
        <input
          type="radio"
          name={uid}
          value={item.value}
          checked={item.value === value}
          disabled={item.disabled}
          onchange={() => pick(item.value)}
        />
        <span>{item.label}</span>
      </label>
    {/each}
  </div>
</fieldset>

<style>
  .segmented {
    border: 0;
    margin: 0;
    padding: 0;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  legend {
    padding: 0;
    color: var(--text-2);
    margin-bottom: var(--sp-1);
  }
  .visually-hidden {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
  .keys {
    display: inline-flex;
    flex-wrap: wrap;
    padding: 2px;
    gap: 2px;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface);
    width: fit-content;
    max-width: 100%;
  }
  .key {
    position: relative;
    cursor: pointer;
  }
  .key input {
    position: absolute;
    opacity: 0;
    inset: 0;
    margin: 0;
    cursor: pointer;
  }
  .key span {
    display: block;
    padding: 0.3rem 0.7rem;
    border-radius: calc(var(--r-ctl) - 2px);
    color: var(--text-2);
    white-space: nowrap;
    transition:
      background var(--t-fast) var(--ease),
      color var(--t-fast) var(--ease);
  }
  .key:hover span {
    color: var(--text);
  }
  .key.is-on span {
    background: var(--text);
    color: var(--surface);
    font-weight: 600;
  }
  .key input:focus-visible + span {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .key input:disabled + span {
    opacity: 0.4;
    cursor: default;
  }
  fieldset:disabled {
    opacity: 0.45;
  }
</style>
