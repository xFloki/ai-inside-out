<!-- "Teach a ghost to drive like you": the exercise and its game, put together. -->
<script lang="ts">
  import Workbench from '../Workbench.svelte';
  import { Garage } from './garage.svelte';
  import { ghostDriver } from './ghost';
  import GhostStage from './GhostStage.svelte';

  let links: { lesson: string; next: string; nextLabel: string } = $props();
  const garage = new Garage();
  const exercise = ghostDriver(garage);
</script>

<Workbench {exercise} {...links}>
  {#snippet stage(bench)}<GhostStage {bench} {garage} />{/snippet}
</Workbench>
