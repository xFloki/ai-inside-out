<!--
  JsonBlock: a JSON value printed line by line. The lines of `_meta` (what MCP adds to
  every message) carry a mark in the margin, and the keys that decide how a message is
  read (id, method, isError, error, code) are set in strong ink.

    <JsonBlock value={message} label="The tools/call request" />
-->
<script lang="ts">
  import { jsonLines } from './sequence';

  interface Props {
    /** Any JSON value, usually one JSON-RPC message. */
    value: unknown;
    /** What this JSON is, for screen readers. */
    label: string;
  }

  let { value, label }: Props = $props();

  const STRONG = new Set(['id', 'method', 'isError', 'error', 'code', 'resultType']);
  const lines = $derived(jsonLines(value));
</script>

<div class="json" role="group" aria-label={label}>
  {#each lines as line, n (n)}
    <div
      class="line"
      class:is-meta={line.meta}
      class:is-strong={line.key !== undefined && STRONG.has(line.key)}
      style:--indent={line.indent}
    >
      {#if line.key !== undefined}<span class="key">
          "{#each line.key.split('/') as part, i (i)}{#if i > 0}/<wbr />{/if}{part}{/each}{'": '}
        </span>{/if}<span class="value">{line.value}</span>
    </div>
  {/each}
</div>

<style>
  .json {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.55;
    font-variant-numeric: tabular-nums;
  }
  .line {
    /* A hanging indent: a long string wraps under its own start, not under the margin. */
    padding-left: calc(var(--indent) * 1.4ch + 2ch + var(--sp-2));
    text-indent: -2ch;
    border-left: 2px solid transparent;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .key {
    color: var(--text-2);
  }
  .value {
    color: var(--text);
  }
  .is-strong .key,
  .is-strong .value {
    color: var(--text);
    font-weight: 600;
  }
  .is-meta {
    border-left-color: var(--c-tool);
    background: color-mix(in oklab, var(--c-tool) 9%, transparent);
  }
  .is-meta .value {
    color: var(--text-2);
  }
</style>
