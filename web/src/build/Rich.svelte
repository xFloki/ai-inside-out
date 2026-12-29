<!-- Text with `backticks` set as code. -->
<script lang="ts">
  import { richParts } from '@kit/exercises/rich';
  let { text }: { text: string } = $props();
</script>

{#each richParts(text) as part, i (i)}{#if part.code}<code>
      {part.text}
    </code>{:else}{part.text}{/if}{/each}
