<!--
  TokenStrip: a sequence of tokens as chips that wrap like text.

    <TokenStrip label="Tokens of the prompt" tokens={[' The', ' cat', ' sat']} showIds />

    <TokenStrip label="What “it” attends to" tokens={words} weights={attention[selected ?? 0]}
                bind:selected bind:hovered />

  Without `weights` the chips are outlined in the token color: a tokenization
  display. With `weights` (0..1 per token) each chip is filled by its weight:
  an attention readout. Chips are buttons: Tab enters the strip, the arrow keys
  move along it, Enter selects.
-->
<script module lang="ts">
  /** A token with its vocabulary id and an optional short note for the tooltip. */
  export interface Token {
    text: string;
    id?: number;
    note?: string;
  }

  /** OKLab lightness of a computed color ("rgb(1, 2, 3)" or "color(srgb 0.1 0.2 0.3)"). */
  function lightness(css: string): number | null {
    const parts = css.match(/-?\d*\.?\d+(?:e-?\d+)?/g);
    if (!parts || parts.length < 3) return null;
    const unit = css.startsWith('rgb') ? 255 : 1;
    const [r, g, b] = parts.slice(0, 3).map((p) => {
      const c = Number(p) / unit;
      return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    });
    return (
      0.2104542553 * Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) +
      0.793617785 * Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) -
      0.0040720468 * Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    );
  }
</script>

<script lang="ts">
  import { onMount } from 'svelte';
  import { clamp } from '@core/math';
  import { fmtPct, showWhitespace as markWhitespace } from '@core/format';
  import { ElementSize } from './chart/size.svelte';
  import Tooltip from './chart/Tooltip.svelte';
  import { kindMix, kindVar, type ColorKind } from './kinds';

  interface Props {
    /** The tokens, in order. A plain string is a token without id or note. */
    tokens: readonly (string | Token)[];
    /** One weight in 0..1 per token, drawn as the strength of the chip's fill. */
    weights?: readonly number[];
    /** What the chips are: the color of their outline when there are no weights. */
    kind?: ColorKind;
    /** What the weights are: the color of the fill. */
    weightKind?: ColorKind;
    /** Index of the selected token (bindable). Selecting it again clears the selection. */
    selected?: number | null;
    /** Index of the token under the pointer or the keyboard focus (bindable). */
    hovered?: number | null;
    /** Print each token's id under its chip. */
    showIds?: boolean;
    /** Draw spaces, newlines and tabs as visible marks (·, ↵, ⇥). */
    showWhitespace?: boolean;
    /** Smaller chips, for long sequences. */
    dense?: boolean;
    /** How a weight is printed in the tooltip. */
    format?: (weight: number) => string;
    /** Called with the index of the newly selected token, or null when cleared. */
    onselect?: (index: number | null) => void;
    /** Called with the index of the token under the pointer or focus, or null. */
    onhover?: (index: number | null) => void;
    /** What the strip shows, for screen readers. */
    label: string;
  }

  let {
    tokens,
    weights,
    kind = 'token',
    weightKind = 'attention',
    selected = $bindable(null),
    hovered = $bindable(null),
    showIds = false,
    showWhitespace = true,
    dense = false,
    format = fmtPct,
    onselect,
    onhover,
    label,
  }: Props = $props();

  const box = new ElementSize(640, 40);
  const items = $derived(tokens.map((t): Token => (typeof t === 'string' ? { text: t } : t)));

  /** Splits a token into runs of text and runs of whitespace marks, so the marks can be dimmed. */
  function runs(text: string): { text: string; mark: boolean }[] {
    // A zero-width space keeps an empty token's chip as tall as the others.
    if (text === '') return [{ text: '\u200b', mark: false }];
    if (!showWhitespace) return [{ text: text.replace(/\s/g, ' '), mark: false }];
    const out: { text: string; mark: boolean }[] = [];
    for (const ch of text) {
      const shown = markWhitespace(ch);
      const mark = shown !== ch;
      const last = out[out.length - 1];
      if (last && last.mark === mark) last.text += shown;
      else out.push({ text: shown, mark });
    }
    return out;
  }

  // ── Color ────────────────────────────────────────────────
  // A weight fills the chip; past `flipAt` the fill is closer in lightness to the
  // text than to the surface, and the text switches to the surface color.
  let probe = $state<HTMLElement | null>(null);
  let theme = $state(0);
  let flipAt = $state(0.8);

  onMount(() => {
    const observer = new MutationObserver(() => theme++);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['data-theme', 'class'],
    });
    return () => observer.disconnect();
  });

  $effect(() => {
    void theme;
    const node = probe;
    if (!node) return;
    const read = (token: string) => {
      node.style.color = `var(${token})`;
      return lightness(getComputedStyle(node).color);
    };
    const [surface, text, fill] = ['--surface', '--text', `--c-${weightKind}`].map(read);
    if (surface === null || text === null || fill === null) return;
    const reach = Math.abs(fill - surface);
    flipAt = reach < 1e-6 ? Infinity : Math.abs(text - surface) / (2 * reach);
  });

  const weightOf = (i: number) => clamp(weights?.[i] ?? 0, 0, 1);

  function paint(i: number): string {
    if (!weights) {
      return `--chip-fill: ${kindMix(kind, 0.12)}; --chip-fill-hover: ${kindMix(kind, 0.26)}; --chip-edge: ${kindMix(kind, 0.6)}; --chip-edge-hover: ${kindVar(kind)}`;
    }
    const w = weightOf(i);
    const strong = w > flipAt;
    return [
      `--chip-fill: ${kindMix(weightKind, w)}`,
      `--chip-fill-hover: ${kindMix(weightKind, w)}`,
      `--chip-edge: ${kindMix(weightKind, Math.max(0.34, w))}`,
      `--chip-edge-hover: ${kindVar(weightKind)}`,
      `--chip-ink: var(${strong ? '--surface' : '--text'})`,
      `--chip-mark: ${strong ? 'color-mix(in oklab, var(--surface) 70%, transparent)' : 'var(--text-3)'}`,
    ].join('; ');
  }

  // ── Hover, focus and selection ────────────────────────────
  let chips = $state<(HTMLButtonElement | null)[]>([]);
  /** The chip that last had focus: the strip's single Tab stop. */
  let cursor = $state<number | null>(null);
  /** True while the hover comes from this strip (not from a parent setting `hovered`). */
  let own = $state(false);

  const stop = $derived(clamp(cursor ?? selected ?? 0, 0, Math.max(0, items.length - 1)));

  function hover(i: number | null) {
    own = i !== null;
    if (hovered === i) return;
    hovered = i;
    onhover?.(i);
  }

  function select(i: number) {
    const next = selected === i ? null : i;
    selected = next;
    onselect?.(next);
  }

  /** The chip in the visual row above or below that sits closest to this one. */
  function vertical(i: number, direction: 1 | -1): number {
    const from = chips[i]?.getBoundingClientRect();
    if (!from) return i;
    const center = from.left + from.width / 2;
    let best = i;
    let bestRow = Infinity;
    let bestDist = Infinity;
    chips.forEach((chip, k) => {
      if (!chip || k === i) return;
      const rect = chip.getBoundingClientRect();
      const rowGap = (rect.top - from.top) * direction;
      if (rowGap < 4) return;
      const dist = Math.abs(rect.left + rect.width / 2 - center);
      if (rowGap < bestRow - 4 || (Math.abs(rowGap - bestRow) <= 4 && dist < bestDist)) {
        best = k;
        bestRow = rowGap;
        bestDist = dist;
      }
    });
    return best;
  }

  function onkeydown(event: KeyboardEvent, i: number) {
    const last = items.length - 1;
    let to: number;
    if (event.key === 'ArrowRight') to = Math.min(last, i + 1);
    else if (event.key === 'ArrowLeft') to = Math.max(0, i - 1);
    else if (event.key === 'ArrowDown') to = vertical(i, 1);
    else if (event.key === 'ArrowUp') to = vertical(i, -1);
    else if (event.key === 'Home') to = 0;
    else if (event.key === 'End') to = last;
    else return;
    event.preventDefault();
    chips[to]?.focus();
  }

  const tip = $derived.by(() => {
    void box.width;
    const chip = own && hovered !== null ? chips[hovered] : null;
    return chip ? { x: chip.offsetLeft + chip.offsetWidth / 2 - 12, y: chip.offsetTop + 2 } : null;
  });
</script>

<div class="strip" class:is-dense={dense} role="group" aria-label={label} use:box.observe>
  <span class="probe" bind:this={probe} aria-hidden="true"></span>
  {#each items as item, i (i)}
    <button
      type="button"
      class="chip"
      class:is-selected={selected === i}
      class:is-hovered={hovered === i}
      bind:this={chips[i]}
      style={paint(i)}
      tabindex={i === stop ? 0 : -1}
      aria-pressed={selected === i}
      aria-label={`Token ${i + 1}: ${JSON.stringify(item.text)}${item.id !== undefined ? `${showIds ? '' : ', id'} ${item.id}` : ''}${weights ? `, ${format(weightOf(i))}` : ''}`}
      onclick={() => select(i)}
      onkeydown={(event) => onkeydown(event, i)}
      onpointerenter={() => hover(i)}
      onpointerleave={() => hover(null)}
      onfocus={() => {
        cursor = i;
        hover(i);
      }}
      onblur={() => hover(null)}
    >
      <span class="face">
        {#each runs(item.text) as run, k (k)}{#if run.mark}<span class="mark">
              {run.text}
            </span>{:else}{run.text}{/if}{/each}
      </span>
      {#if showIds && item.id !== undefined}<span class="id">{item.id}</span>{/if}
    </button>{#if item.text.includes('\n') && i < items.length - 1}<br />{/if}
  {/each}

  <Tooltip x={tip?.x ?? 0} y={tip?.y ?? 0} visible={tip !== null} bound={box.width}>
    {#if hovered !== null && items[hovered]}
      {@const item = items[hovered]}
      <strong>{JSON.stringify(item.text)}</strong>
      <span class="tip-meta">
        pos {hovered}{#if item.id !== undefined}&ensp;id {item.id}{/if}
      </span>
      {#if weights}<strong class="tip-weight">{format(weightOf(hovered))}</strong>{/if}
      {#if item.note}<span class="tip-note">{item.note}</span>{/if}
    {/if}
  </Tooltip>
</div>

<style>
  .strip {
    --gap: 4px;
    position: relative;
    /* Chips are inline boxes, so the strip wraps like a paragraph and "\n" can break the line. */
    margin: calc(var(--gap) / -2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    line-height: 0;
    min-width: 0;
  }
  .strip.is-dense {
    --gap: 2px;
    font-size: var(--fs-00);
  }
  .probe {
    display: none;
  }

  .chip {
    display: inline-flex;
    flex-direction: column;
    align-items: center;
    gap: 2px;
    max-width: calc(100% - var(--gap));
    margin: calc(var(--gap) / 2);
    padding: 0;
    border: 0;
    background: none;
    font: inherit;
    line-height: 1.35;
    color: var(--text);
    vertical-align: top;
    border-radius: var(--r-chip);
    cursor: pointer;
  }
  .face {
    display: block;
    max-width: 100%;
    min-width: 1.5em;
    padding: 0.2rem 0.42rem;
    border: 1px solid var(--chip-edge);
    border-radius: var(--r-chip);
    background: var(--chip-fill);
    color: var(--chip-ink, var(--text));
    text-align: center;
    white-space: pre;
    overflow: hidden;
    text-overflow: ellipsis;
    transition:
      border-color var(--t-fast) var(--ease),
      box-shadow var(--t-fast) var(--ease);
  }
  .is-dense .face {
    min-width: 1.2em;
    padding: 0.08rem 0.25rem;
  }
  .mark {
    color: var(--chip-mark, var(--text-3));
  }
  .id {
    font-size: var(--fs-00);
    line-height: 1.2;
    color: var(--text-3);
  }

  .chip:hover .face,
  .chip.is-hovered .face {
    border-color: var(--chip-edge-hover);
    background: var(--chip-fill-hover);
  }
  .chip.is-selected .face {
    border-color: var(--text);
    box-shadow:
      0 0 0 1px var(--text),
      0 0 0 3px var(--surface);
  }
  .chip.is-selected .id {
    color: var(--text);
  }
  .chip:focus-visible {
    outline: var(--focus);
    outline-offset: 3px;
  }

  .tip-meta {
    margin-left: 0.6em;
    color: var(--text-2);
  }
  .tip-weight {
    margin-left: 0.6em;
  }
  .tip-note {
    display: block;
    max-width: 16rem;
    white-space: normal;
    color: var(--text-2);
  }
</style>
