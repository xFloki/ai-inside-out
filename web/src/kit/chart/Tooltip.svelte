<!--
  Tooltip: the small box that follows the pointer inside a data view.
  Position it in pixels relative to the nearest positioned ancestor.

    <div style="position: relative">
      ...chart...
      <Tooltip x={hover.x} y={hover.y} visible={hover !== null}>
        <strong>cat</strong> 0.42
      </Tooltip>
    </div>
-->
<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    x: number;
    y: number;
    visible: boolean;
    /** Width of the container, to flip the tooltip before it leaves on the right. */
    bound?: number;
    children: Snippet;
  }

  let { x, y, visible, bound = Infinity, children }: Props = $props();

  const flip = $derived(x > bound - 150);
</script>

{#if visible}
  <div
    class="tooltip"
    class:is-flipped={flip}
    style:left={`${x}px`}
    style:top={`${y}px`}
    role="status"
  >
    {@render children()}
  </div>
{/if}

<style>
  .tooltip {
    position: absolute;
    z-index: 5;
    transform: translate(12px, calc(-100% - 10px));
    padding: 0.35rem 0.55rem;
    border-radius: var(--r-chip);
    border: 1px solid var(--line);
    background: var(--surface-raised);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.4;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
    pointer-events: none;
    box-shadow: 0 6px 16px -6px rgb(0 0 0 / 0.5);
  }
  .tooltip.is-flipped {
    transform: translate(calc(-100% - 12px), calc(-100% - 10px));
  }
</style>
