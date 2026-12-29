<!--
  A row of small photos to choose one from. Works like a radio group: one tab stop, arrow keys.
-->
<script lang="ts">
  interface Props {
    names: readonly string[];
    srcs: readonly string[];
    value: string;
    label?: string;
  }
  let { names, srcs, value = $bindable(), label = 'Photo' }: Props = $props();
  const uid = $props.id();
</script>

<fieldset>
  <legend>{label}</legend>
  <div class="row">
    {#each names as name, i (name)}
      <label class:is-on={name === value}>
        <input type="radio" name={uid} value={name} bind:group={value} class="visually-hidden" />
        <img src={srcs[i]} alt={name} width="44" height="44" />
      </label>
    {/each}
  </div>
</fieldset>

<style>
  fieldset {
    margin: 0;
    padding: 0;
    border: 0;
    min-width: 0;
  }
  legend {
    padding: 0;
    margin-bottom: var(--sp-1);
    font-size: var(--fs-0);
    color: var(--inst-ink-2);
  }
  .row {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1);
  }
  label {
    position: relative;
    display: block;
    padding: 2px;
    border: 2px solid transparent;
    border-radius: var(--r-chip);
    cursor: pointer;
  }
  label.is-on {
    border-color: var(--inst-ink);
  }
  label:has(:focus-visible) {
    outline: 2px solid var(--focus, var(--inst-ink));
    outline-offset: 2px;
  }
  img {
    display: block;
    border-radius: 2px;
  }
</style>
