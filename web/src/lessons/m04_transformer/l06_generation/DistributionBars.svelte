<!--
  The next-token distribution before and after the sampling settings. One column per
  candidate, most likely first. The outline is what the model said; the filled bar is
  what is left to draw from; the strip underneath is the wheel the die lands on.
-->
<script lang="ts">
  import { ElementSize } from '@kit';
  import { showChar } from '@lessons/m04_transformer/_shared/gpt';
  import { fmtPct } from '@core/format';
  import { ranked } from './sampling';

  interface Props {
    vocab: readonly string[];
    /** Softmax of the raw logits. */
    model: ArrayLike<number>;
    /** The distribution the token is drawn from. */
    final: ArrayLike<number>;
    /** The uniform random number of this step, and the token it selects. */
    u: number;
    chosen: number;
  }

  let { vocab, model, final, u, chosen }: Props = $props();

  // As many columns as fit with a readable percentage above each one.
  const box = new ElementSize(560, 200);
  const columns = $derived(Math.min(16, Math.max(6, Math.floor(box.width / 33))));
  const order = $derived(ranked(model));
  const shown = $derived.by(() => {
    const ids = order.slice(0, columns);
    if (!ids.includes(chosen)) ids[ids.length - 1] = chosen; // the chosen token is always on screen
    return ids;
  });
  const top = $derived(Math.max(0.05, ...shown.map((id) => Math.max(model[id], final[id]))));
  const restFinal = $derived(1 - shown.reduce((sum, id) => sum + final[id], 0));
  const restCount = $derived(vocab.length - shown.length);

  // The wheel: every token with a non-zero final probability, in vocabulary order, as pick() walks them.
  const wheel = $derived.by(() => {
    const segments: { id: number; from: number; width: number }[] = [];
    let from = 0;
    for (let id = 0; id < final.length; id++) {
      if (final[id] <= 0) continue;
      segments.push({ id, from, width: final[id] });
      from += final[id];
    }
    return segments;
  });
</script>

<div class="dist" use:box.observe>
  <div
    class="columns"
    style:--n={shown.length}
    role="img"
    aria-label="Probability of each candidate before and after the settings"
  >
    {#each shown as id (id)}
      <div
        class={['col', { 'is-cut': final[id] <= 0, 'is-chosen': id === chosen }]}
        title={`${showChar(vocab[id])}: model ${fmtPct(model[id])}, after settings ${fmtPct(final[id])}`}
      >
        <span class="pct">{final[id] > 0 ? fmtPct(final[id], 0) : '–'}</span>
        <span class="bars">
          <span class="fill" style:height={`${(final[id] / top) * 100}%`}></span>
          <span class="ghost" style:height={`${(model[id] / top) * 100}%`}></span>
        </span>
        <span class="ch">{showChar(vocab[id])}</span>
      </div>
    {/each}
  </div>
  <p class="rest">
    the other {restCount} characters share {fmtPct(Math.max(0, restFinal))}
  </p>

  <div class="wheel-wrap">
    <div
      class="wheel"
      role="img"
      aria-label={`The die landed on ${u.toFixed(2)}, which selects ${showChar(vocab[chosen])}`}
    >
      {#each wheel as segment (segment.id)}
        <span
          class={[
            'segment',
            { 'is-chosen': segment.id === chosen, 'is-thin': segment.width < 0.012 },
          ]}
          style:left={`${segment.from * 100}%`}
          style:width={`${segment.width * 100}%`}
        >
          {#if segment.width > 0.045}{showChar(vocab[segment.id])}{/if}
        </span>
      {/each}
      <span class="pointer" style:left={`${u * 100}%`}></span>
    </div>
    <p class="rest">
      the die: a random number, here <strong>{u.toFixed(2)}</strong>, lands on
      <strong class="picked">{showChar(vocab[chosen])}</strong>. Wider slices are hit more often.
    </p>
  </div>
</div>

<style>
  .dist {
    display: grid;
    gap: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
    min-width: 0;
  }
  .columns {
    display: grid;
    grid-template-columns: repeat(var(--n), minmax(0, 1fr));
    gap: 3px;
    align-items: end;
  }
  .col {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto 8.5rem auto;
    gap: 3px;
    justify-items: stretch;
    text-align: center;
    min-width: 0;
  }
  .pct {
    font-size: var(--fs-00);
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
    overflow: hidden;
  }
  .bars {
    position: relative;
    display: block;
    border-bottom: 1px solid var(--line-strong);
  }
  .ghost,
  .fill {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    border-radius: 2px 2px 0 0;
  }
  .ghost {
    border: 1px dashed var(--text-2);
    border-bottom: 0;
  }
  .fill {
    background: var(--c-prob);
  }
  .ch {
    color: var(--text);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    line-height: 1.4;
    font-size: var(--fs-0);
  }
  .is-cut .ch {
    color: var(--text-3);
    text-decoration: line-through;
  }
  .is-chosen .ch {
    border-color: var(--text);
    box-shadow: 0 0 0 1px var(--text);
  }
  .rest {
    margin: 0;
    line-height: 1.4;
  }
  .rest strong {
    color: var(--text);
  }
  .rest .picked {
    color: var(--c-prob);
  }
  .wheel-wrap {
    display: grid;
    gap: var(--sp-1);
    margin-top: var(--sp-2);
  }
  .wheel {
    position: relative;
    height: 1.6rem;
    border-radius: 3px;
    background: var(--surface-raised);
  }
  .segment {
    position: absolute;
    top: 0;
    bottom: 0;
    display: grid;
    place-items: center;
    overflow: hidden;
    color: var(--surface);
    font-weight: 600;
    background: color-mix(in oklab, var(--c-prob) 55%, var(--surface));
    box-shadow: inset -1px 0 0 var(--surface);
  }
  .segment.is-thin {
    box-shadow: none;
  }
  .segment.is-chosen {
    background: var(--c-prob);
  }
  .pointer {
    position: absolute;
    top: -4px;
    bottom: -4px;
    width: 2px;
    margin-left: -1px;
    background: var(--text);
  }
  @media (max-width: 30rem) {
    .col {
      grid-template-rows: auto 6.5rem auto;
    }
  }
</style>
