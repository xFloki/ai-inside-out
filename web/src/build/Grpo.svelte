<!-- "Write GRPO yourself": the exercise and its picture, put together. -->
<script lang="ts">
  import { grpo } from './grpo';
  import GrpoStage from './GrpoStage.svelte';
  import Workbench from './Workbench.svelte';

  let links: { lesson: string; next: string; nextLabel: string } = $props();
</script>

<Workbench exercise={grpo} {...links}>
  {#snippet stage(bench)}<GrpoStage {bench} />{/snippet}
</Workbench>
