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
    /** Width of the container. The tooltip measures itself and stays inside it. */
    bound?: number;
    children: Snippet;
  }

  let { x, y, visible, bound = Infinity, children }: Props = $props();

  const GAP = 12;
  /** The tooltip's own width, measured once it is on the page. */
  let width = $state(0);

  const left = $derived.by(() => {
    const right = x + GAP;
    if (right + width <= bound) return right;
    const flipped = x - GAP - width;
    // No room on either side: slide along the edge instead of leaving the container.
    return flipped >= 0 ? flipped : Math.max(0, bound - width);
  });
  const maxWidth = $derived(
    Number.isFinite(bound) ? `min(22rem, max(${Math.round(bound)}px, 14rem))` : '22rem',
  );
</script>

{#if visible}
  <div
    class="tooltip"
    bind:offsetWidth={width}
    style:left={`${left}px`}
    style:top={`${y}px`}
    style:max-width={maxWidth}
    role="status"
  >
    {@render children()}
  </div>
{/if}

<style>
  .tooltip {
    position: absolute;
    z-index: 5;
    width: max-content;
    transform: translateY(calc(-100% - 10px));
    padding: 0.35rem 0.55rem;
    border-radius: var(--r-chip);
    border: 1px solid var(--line);
    background: var(--surface-raised);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.4;
    font-variant-numeric: tabular-nums;
    overflow-wrap: break-word;
    pointer-events: none;
    box-shadow: 0 6px 16px -6px rgb(0 0 0 / 0.5);
  }
</style>
