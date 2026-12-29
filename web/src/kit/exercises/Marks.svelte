<!--
  Marks: the two verdict marks every exercise uses. The shape carries the meaning
  (round tick, square cross); the hue is a second cue only.

    <Marks kind="right" />   <Marks kind="wrong" />
-->
<script lang="ts">
  interface Props {
    kind: 'right' | 'wrong';
    size?: number;
  }
  let { kind, size = 16 }: Props = $props();
</script>

{#if kind === 'right'}
  <svg class="icon is-right" viewBox="0 0 16 16" width={size} height={size} aria-hidden="true">
    <circle cx="8" cy="8" r="7" fill="currentColor" />
    <path
      d="M4.6 8.3 7 10.6l4.4-5"
      fill="none"
      stroke="var(--surface)"
      stroke-width="1.75"
      stroke-linecap="round"
      stroke-linejoin="round"
    />
  </svg>
{:else}
  <svg class="icon is-wrong" viewBox="0 0 16 16" width={size} height={size} aria-hidden="true">
    <rect x="1" y="1" width="14" height="14" rx="2" fill="currentColor" />
    <path
      d="m5 5 6 6m0-6-6 6"
      fill="none"
      stroke="var(--surface)"
      stroke-width="1.75"
      stroke-linecap="round"
    />
  </svg>
{/if}

<style>
  .icon {
    flex: none;
  }
  .is-right {
    color: var(--c-prob);
  }
  .is-wrong {
    color: var(--c-grad);
  }
</style>
