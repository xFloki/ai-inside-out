<!--
  Step: content that is visible only during one step (or a range of steps) of
  the enclosing Scene. Mostly used for captions.

    <Step at={0}>Each token scores every other token.</Step>
    <Step from={1} to={2}>Softmax turns scores into weights.</Step>
-->
<script lang="ts">
  import type { Snippet } from 'svelte';
  import { getSceneContext } from './context';

  interface Props {
    /** Show during exactly this step (0-based). */
    at?: number;
    /** Or show from this step… */
    from?: number;
    /** …to this step, both included. */
    to?: number;
    children: Snippet;
  }

  let { at, from, to, children }: Props = $props();

  const tl = getSceneContext();
  const visible = $derived.by(() => {
    if (!tl) return true;
    const lo = at ?? from ?? 0;
    const hi = at ?? to ?? Infinity;
    return tl.step >= lo && tl.step <= hi;
  });
</script>

{#if visible}
  <div class="step">{@render children()}</div>
{/if}

<style>
  .step {
    animation: step-in var(--t-med) var(--ease);
  }
  @keyframes step-in {
    from {
      opacity: 0;
    }
  }
</style>
