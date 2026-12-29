<!--
  FinalTest: a ModuleTest whose questions can show a recorded training run.
  Used by src/pages/tests/fundamentals.astro and training.astro.
-->
<script lang="ts">
  import type { ComponentProps } from 'svelte';
  import ModuleTest from '@kit/exercises/ModuleTest.svelte';
  import RunChart from './RunChart.svelte';
  import type { RunLog } from './types';

  interface Props extends Omit<ComponentProps<typeof ModuleTest>, 'figure'> {
    /** Curves by question key. A question without an entry shows none. */
    runs?: Record<string, RunLog>;
  }
  let { runs = {}, ...rest }: Props = $props();
</script>

<ModuleTest {...rest}>
  {#snippet figure(item, i)}
    {#if runs[item.key]}
      <RunChart log={runs[item.key]} name="the run of question {i + 1}" />
    {/if}
  {/snippet}
</ModuleTest>
