<!--
  Named: a line of text in which the names of things you handle stand out.

  Text between backticks becomes a small tag, so a one-letter name never reads like a word of the
  sentence. Piece uses it for the prompt and Slider for the label, so both show the same tag.

    <Named text="Drag `k` from 1 to 10." />
    <Named text="Drag the tip of arrow `a`." colors={{ a: kindVar('vector') }} />
-->
<script lang="ts">
  import { richParts } from './exercises/rich';

  interface Props {
    /** The text. `Backticks` mark a name. */
    text: string;
    /** The color each name has in the drawing, as CSS. A name without one gets a plain tag. */
    colors?: Record<string, string>;
  }

  let { text, colors = {} }: Props = $props();
</script>

{#each richParts(text) as part, i (i)}{#if part.code}<b
      class="name"
      style:--name-color={colors[part.text]}
    >
      {part.text}
    </b>{:else}{part.text}{/if}{/each}

<style>
  .name {
    display: inline-block;
    padding: 0 0.4em;
    border: 1.5px solid var(--name-color, var(--text-2));
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--name-color, var(--text-2)) 16%, transparent);
    font-family: var(--font-mono);
    font-size: 0.92em;
    font-weight: 700;
    line-height: 1.3;
    color: var(--text);
    white-space: nowrap;
  }
</style>
