<!--
  WireBody: a request or response body, one line per item, with marks.

  Shows JSON that really crossed a wire. A marked line gets a colored bar and a
  short note ("new", "earlier turn"), so the learner sees which part matters.

    <WireBody label="Request body" lines={requestLines(turn.request)} />
-->
<script lang="ts">
  import type { BodyLine, Mark } from './wire';
  import { kindVar, type ColorKind } from '@kit';

  interface Props {
    /** Says what the block is, for screen readers. */
    label: string;
    lines: readonly BodyLine[];
    /** Lines above the body, such as the request line and the headers. */
    head?: readonly string[];
  }

  let { label, lines, head = [] }: Props = $props();

  const KIND: Record<Exclude<Mark, null>, ColorKind> = {
    new: 'token',
    again: 'neutral',
    reply: 'prob',
    tool: 'tool',
    result: 'vector',
  };
</script>

<div class="wire-body" role="group" aria-label={label}>
  {#each head as text (text)}
    <div class="row is-head">{text}</div>
  {/each}
  {#each lines as l, i (i)}
    <div
      class="row"
      class:is-marked={l.mark !== null}
      class:is-quiet={l.mark === 'again'}
      style:--indent={l.indent}
      style:--c={l.mark ? kindVar(KIND[l.mark]) : null}
    >
      <span class="text">{l.text}</span>
      {#if l.note}<span class="note">{l.note}</span>{/if}
    </div>
  {/each}
</div>

<style>
  .wire-body {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.5;
    font-variant-ligatures: none;
    color: var(--text);
    background: var(--surface-sunk);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    padding: var(--sp-3);
    overflow-wrap: anywhere;
    min-width: 0;
  }
  .row {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 0 var(--sp-2);
    padding-left: calc(var(--indent, 0) * var(--sp-3));
    border-left: 3px solid transparent;
  }
  .row.is-head {
    color: var(--text-2);
  }
  .row.is-head:last-of-type {
    margin-bottom: var(--sp-2);
  }
  .row.is-marked {
    border-left-color: var(--c);
    padding-left: calc(var(--indent, 0) * var(--sp-3) - 3px + var(--sp-2));
    margin-left: calc(-1 * var(--sp-2));
  }
  .row.is-quiet .text {
    color: var(--text-2);
  }
  .text {
    min-width: 0;
    white-space: pre-wrap;
  }
  /* On a phone the quiet rows take one line, so the marked ones stay in view. */
  @media (max-width: 760px) {
    .row.is-quiet {
      flex-wrap: nowrap;
    }
    .row.is-quiet .text {
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
  }
  .note {
    flex: none;
    font-size: var(--fs-00);
    color: var(--text-2);
    border: 1px solid var(--c);
    border-radius: var(--r-chip);
    padding: 0 var(--sp-1);
  }
</style>
