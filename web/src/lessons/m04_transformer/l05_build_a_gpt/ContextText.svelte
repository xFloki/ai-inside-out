<!--
  The context window as the model sees it: one cell per character. A bar behind each
  character shows either how much the inspected position attends to it, or how sure
  the model was when it wrote it.
-->
<script lang="ts">
  import { tick } from 'svelte';
  import { showChar } from '@lessons/m04_transformer/_shared/gpt';
  import { fmtPct } from '@core/format';
  import type { CharCell } from './lab';

  interface Props {
    chars: CharCell[];
    /** The inspected position. */
    sel: number;
    mode: 'attention' | 'confidence';
    /** Attention weights from `sel` to positions 0..sel (mode "attention"). */
    weights: ArrayLike<number>;
    onselect: (t: number) => void;
  }

  let { chars, sel, mode, weights, onselect }: Props = $props();

  const maxWeight = $derived.by(() => {
    let m = 0;
    for (let i = 0; i < weights.length; i++) m = Math.max(m, weights[i]);
    return m || 1;
  });

  function level(t: number): number {
    if (mode === 'attention') return t <= sel ? weights[t] / maxWeight : 0;
    return chars[t].isPrompt ? 0 : (chars[t].prob ?? 0);
  }

  function describe(t: number): string {
    const c = chars[t];
    const name = c.ch === '\n' ? 'new line' : c.ch === ' ' ? 'space' : c.ch;
    if (mode === 'attention') {
      return t <= sel
        ? `${name}: ${fmtPct(weights[t])} of the attention`
        : `${name}: not visible from here`;
    }
    if (c.isPrompt) return `${name}: part of the prompt`;
    return `${name}: the model gave it ${fmtPct(c.prob ?? 0)}`;
  }

  let root: HTMLDivElement | undefined = $state();

  // One tab stop for the whole text; arrow keys move the inspected character.
  async function onkeydown(event: KeyboardEvent) {
    const last = chars.length - 1;
    let target = sel;
    if (event.key === 'ArrowLeft') target = sel - 1;
    else if (event.key === 'ArrowRight') target = sel + 1;
    else if (event.key === 'Home') target = 0;
    else if (event.key === 'End') target = last;
    else return;
    event.preventDefault();
    target = Math.min(last, Math.max(0, target));
    onselect(target);
    await tick();
    root?.querySelector<HTMLButtonElement>(`[data-t="${target}"]`)?.focus();
  }
</script>

<div
  bind:this={root}
  class={['context', { 'is-attention': mode === 'attention' }]}
  role="toolbar"
  aria-label="The context. Arrow keys move the inspected character."
  tabindex="-1"
  {onkeydown}
>
  {#each chars as c, t (t)}
    <button
      type="button"
      tabindex={t === sel ? 0 : -1}
      data-t={t}
      class={[
        'cell',
        {
          'is-prompt': c.isPrompt,
          'is-selected': t === sel,
          'is-unseen': mode === 'attention' && t > sel,
          'is-space': c.ch === ' ' || c.ch === '\n',
        },
      ]}
      style:--v={level(t)}
      title={describe(t)}
      aria-label={describe(t)}
      aria-pressed={t === sel}
      onclick={() => onselect(t)}
    >
      {showChar(c.ch)}
    </button>{#if c.ch === '\n'}<br />{/if}
  {/each}<span class="caret" aria-hidden="true"></span>
</div>

<style>
  .context {
    --bar: var(--c-prob);
    font-family: var(--font-mono);
    font-size: 0.875rem;
    line-height: 1;
    min-height: 9.5rem;
    padding: var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface);
    overflow-wrap: anywhere;
  }
  .context.is-attention {
    --bar: var(--c-attention);
  }
  .cell:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .cell {
    display: inline-block;
    width: 1.5ch;
    height: 1.7em;
    margin: 0 0 3px;
    padding: 0;
    border: 0;
    border-radius: 2px;
    font: inherit;
    line-height: 1.7em;
    text-align: center;
    color: var(--text);
    cursor: pointer;
    vertical-align: top;
    background: linear-gradient(
      to top,
      color-mix(in oklab, var(--bar) 45%, var(--surface)) calc(var(--v) * 100%),
      transparent 0
    );
  }
  .cell.is-prompt {
    color: var(--c-token);
  }
  .cell.is-space {
    color: var(--text-2);
  }
  .cell.is-unseen {
    opacity: 0.35;
  }
  .cell:hover {
    box-shadow: inset 0 0 0 1px var(--text-3);
  }
  .cell.is-selected {
    box-shadow: inset 0 0 0 1.5px var(--text);
  }
  .caret {
    display: inline-block;
    width: 0.5ch;
    height: 1.7em;
    vertical-align: top;
    background: var(--text-3);
  }
  /* A fixed height on film, so nothing below moves while the text grows. */
  :global(html.is-capture) .context {
    height: 11.75rem;
    overflow: hidden;
  }
</style>
