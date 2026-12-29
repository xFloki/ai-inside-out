<!--
  TextField: a line (or a few lines) of text the learner types into a piece.

    <TextField label="Your query" bind:value={query} placeholder="cats and dogs" />
    <TextField label="Text to split" bind:value={text} rows={4} maxlength={400} />

  With `onsubmit`, Enter submits (Ctrl or Cmd + Enter when there are several rows).
-->
<script lang="ts">
  interface Props {
    label: string;
    value: string;
    placeholder?: string;
    /** More than 1 makes it a text area. */
    rows?: number;
    /** Longest text accepted. A counter appears once 80% is used. */
    maxlength?: number;
    hideLabel?: boolean;
    disabled?: boolean;
    /** Preferred width, e.g. "24rem". It shrinks to fit. */
    width?: string;
    oninput?: (value: string) => void;
    onsubmit?: (value: string) => void;
  }

  let {
    label,
    value = $bindable(),
    placeholder,
    rows = 1,
    maxlength,
    hideLabel = false,
    disabled = false,
    width = '24rem',
    oninput,
    onsubmit,
  }: Props = $props();

  const nearLimit = $derived(maxlength !== undefined && value.length >= 0.8 * maxlength);

  function handle(event: Event) {
    value = (event.currentTarget as HTMLInputElement | HTMLTextAreaElement).value;
    oninput?.(value);
  }

  function onkeydown(event: KeyboardEvent) {
    if (event.key !== 'Enter' || event.isComposing || !onsubmit) return;
    if (rows > 1 && !(event.ctrlKey || event.metaKey)) return;
    event.preventDefault();
    onsubmit(value);
  }
</script>

<label class="field" style:--field-w={width}>
  <span class={['row', hideLabel && !nearLimit && 'visually-hidden']}>
    <span class={[hideLabel && 'visually-hidden']}>{label}</span>
    {#if nearLimit}<span class="count">{value.length}/{maxlength}</span>{/if}
  </span>
  {#if rows > 1}
    <textarea {rows} {value} {placeholder} {maxlength} {disabled} oninput={handle} {onkeydown}
    ></textarea>
  {:else}
    <input
      type="text"
      autocomplete="off"
      {value}
      {placeholder}
      {maxlength}
      {disabled}
      oninput={handle}
      {onkeydown}
    />
  {/if}
</label>

<style>
  .field {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    flex: 1 1 var(--field-w);
    min-width: 0;
    max-width: 100%;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .row {
    display: flex;
    justify-content: space-between;
    gap: var(--sp-3);
  }
  .count {
    margin-left: auto;
    font-variant-numeric: tabular-nums;
  }
  input,
  textarea {
    width: 100%;
    min-height: 2.75rem;
    padding: 0.6rem 0.75rem;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    color: var(--text);
    font-family: var(--font-mono);
    /* 16px stops phones from zooming the page in when the field gets focus. */
    font-size: 1rem;
    line-height: 1.5;
  }
  textarea {
    resize: vertical;
  }
  ::placeholder {
    color: var(--text-3);
    opacity: 1;
  }
  input:focus-visible,
  textarea:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  :disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
</style>
