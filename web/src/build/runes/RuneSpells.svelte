<!-- "Draw a rune, cast a spell": the exercise and its game, put together. -->
<script lang="ts">
  import Workbench from '../Workbench.svelte';
  import { Notebook } from './notebook.svelte';
  import { runeSpells } from './runes';
  import RuneStage from './RuneStage.svelte';

  let links: { lesson: string; next: string; nextLabel: string } = $props();
  const notebook = new Notebook();
  const exercise = runeSpells(notebook);
</script>

<Workbench {exercise} {...links} inRepo={false}>
  {#snippet stage(bench)}<RuneStage {bench} {notebook} />{/snippet}
</Workbench>
