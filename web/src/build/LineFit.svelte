<!-- "Write gradient descent yourself": the exercise and its picture, put together. -->
<script lang="ts">
  import type { Point } from '@lessons/m01_learning_from_data/l01_linear_regression/gd';
  import { lineFit } from './line-fit';
  import LineStage from './LineStage.svelte';
  import Workbench from './Workbench.svelte';

  interface Props {
    /** The lesson's 20 points, for training. */
    twenty: Point[];
    lesson: string;
    next: string;
    nextLabel: string;
  }
  let { twenty, ...links }: Props = $props();
  // svelte-ignore state_referenced_locally
  const exercise = lineFit(twenty);
</script>

<Workbench {exercise} {...links}>
  {#snippet stage(bench)}<LineStage {bench} />{/snippet}
</Workbench>
