<!-- "Teach your bank statement to sort itself": the exercise, its picture and the finished tool. -->
<script lang="ts">
  import Workbench from '../Workbench.svelte';
  import { statement } from './statement';
  import StatementStage from './StatementStage.svelte';
  import SortMine from './SortMine.svelte';

  interface Props {
    lesson: string;
    next: string;
    nextLabel: string;
  }
  let links: Props = $props();
</script>

<Workbench exercise={statement} {...links} inRepo={false}>
  {#snippet stage(bench)}<StatementStage {bench} />{/snippet}
  {#snippet after(code, finished)}<SortMine {code} {finished} />{/snippet}
</Workbench>
