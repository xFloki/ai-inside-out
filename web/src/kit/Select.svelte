<!--
  Select: pick one of many options from a menu. For up to about five short
  options use Segmented, which shows them all.

    <Select label="Question" bind:value={id}
            options={[{ value: 'q1', label: 'Who wrote it?', group: 'Answered' },
                      { value: 'q2', label: 'When?', group: 'Not in the documents' }]} />

  Options may also be plain strings. Options that share a `group` are listed under it.
-->
<script lang="ts" generics="T extends string | number">
  interface Option {
    value: T;
    label: string;
    /** Heading the option is listed under. */
    group?: string;
    disabled?: boolean;
  }

  interface Props {
    /** Names the control. Shown above the menu unless `hideLabel`. */
    label: string;
    options: readonly (Option | T)[];
    value: T;
    hideLabel?: boolean;
    disabled?: boolean;
    /** Preferred width, e.g. "16rem". It shrinks to fit and never overflows. */
    width?: string;
    onchange?: (value: T) => void;
  }

  let {
    label,
    options,
    value = $bindable(),
    hideLabel = false,
    disabled = false,
    width = '16rem',
    onchange,
  }: Props = $props();

  const items = $derived(
    options.map((o): Option => (typeof o === 'object' ? o : { value: o, label: String(o) })),
  );
  const groups = $derived(
    [...new Set(items.map((o) => o.group))].map((name) => ({
      name,
      items: items.filter((o) => o.group === name),
    })),
  );
  // The menu works with indexes, so a number stays a number.
  const index = $derived(items.findIndex((o) => o.value === value));

  function pick(event: Event) {
    value = items[Number((event.currentTarget as HTMLSelectElement).value)].value;
    onchange?.(value);
  }
</script>

{#snippet choice(item: Option)}
  <option
    value={String(items.indexOf(item))}
    disabled={item.disabled}
    selected={items.indexOf(item) === index}
  >
    {item.label}
  </option>
{/snippet}

<label class={['select', disabled && 'is-disabled']} style:--select-w={width}>
  <span class={['label', hideLabel && 'visually-hidden']}>{label}</span>
  <span class="box">
    <select value={String(index)} {disabled} onchange={pick}>
      {#each groups as group (group.name ?? '')}
        {#if group.name}
          <optgroup label={group.name}>
            {#each group.items as item (item.value)}{@render choice(item)}{/each}
          </optgroup>
        {:else}
          {#each group.items as item (item.value)}{@render choice(item)}{/each}
        {/if}
      {/each}
    </select>
    <svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">
      <path
        d="m2.5 4.5 3.5 3.5 3.5-3.5"
        fill="none"
        stroke="currentColor"
        stroke-width="1.5"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    </svg>
  </span>
</label>

<style>
  .select {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    flex: 0 1 var(--select-w);
    min-width: 0;
    max-width: 100%;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .box {
    position: relative;
    display: block;
    color: var(--text);
  }
  select {
    appearance: none;
    width: 100%;
    min-height: 2.75rem;
    padding: 0 2.25rem 0 0.75rem;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: inherit;
    font: inherit;
    text-overflow: ellipsis;
    cursor: pointer;
  }
  select:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  option,
  optgroup {
    background: var(--surface-raised);
    color: var(--text);
  }
  svg {
    position: absolute;
    right: 0.8rem;
    top: 50%;
    translate: 0 -50%;
    pointer-events: none;
  }
  .is-disabled {
    opacity: 0.5;
  }
  .is-disabled select {
    cursor: not-allowed;
  }
</style>
