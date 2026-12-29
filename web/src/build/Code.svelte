<!-- Code to read. A long line wraps to the right of where it starts, so nothing has to be scrolled.
     Each line is a block and only an empty one holds a line break: copied code keeps its lines as they are. -->
<script lang="ts">
  let { code }: { code: string } = $props();
  const lines = $derived(
    code
      .trimEnd()
      .split('\n')
      .map((text) => ({ text, wide: text.search(/\S|$/) + 2 })),
  );
</script>

<pre>{#each lines as { text, wide }, i (i)}<span
      style:padding-left="{wide}ch"
      style:text-indent="-{wide}ch">{text || '\n'}</span
    >{/each}</pre>

<style>
  pre {
    margin: var(--sp-3) 0;
    padding: var(--sp-3) var(--sp-4);
    background: var(--surface-raised);
    border: 1px solid var(--rule);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    font-size: var(--fs-0);
    line-height: 1.6;
  }
  span {
    display: block;
  }
</style>
