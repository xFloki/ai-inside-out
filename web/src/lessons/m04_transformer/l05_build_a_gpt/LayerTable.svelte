<!--
  The model unrolled for one position: a row for every place where something is
  written into the residual stream. Each row shows who wrote (attention heads or the
  MLP), the stream after the write, and what the model would predict if it stopped there.
-->
<script lang="ts">
  import { showChar } from '@lessons/m04_transformer/_shared/gpt';
  import { fmtPct } from '@core/format';
  import Strip from './Strip.svelte';
  import { HEAD_WINDOW, recentWindow, type StopView } from './lab';

  interface Props {
    stops: StopView[];
    residualScale: number;
    writtenMax: number;
    /** The selected attention head. */
    layer: number;
    head: number;
    onpick: (layer: number, head: number) => void;
  }

  let { stops, residualScale, writtenMax, layer, head, onpick }: Props = $props();
</script>

<div class="table" role="table" aria-label="The residual stream after every write">
  <div class="row head" role="row">
    <span role="columnheader">written by</span>
    <span role="columnheader">heads: where each looks in the last {HEAD_WINDOW} characters</span>
    <span role="columnheader">residual stream after the write</span>
    <span role="columnheader">if it stopped here</span>
  </div>
  {#each stops as s (s.stop)}
    <div class={['row', { 'is-final': s.stop === stops.length - 1 }]} role="row">
      <span class="who" role="cell">
        {#if s.part === 'embedding'}
          <span class="block">input</span><span class="part">embedding</span>
        {:else}
          <span class="block">block {s.layer + 1}</span><span class="part">
            {s.part === 'mlp' ? 'MLP' : 'attention'}
          </span>
        {/if}
      </span>

      <span class="detail" role="cell">
        {#if s.heads}
          <span class="cap">heads: where each looks, last {HEAD_WINDOW} characters</span>
          <span class="heads">
            {#each s.heads as weights, h (h)}
              <button
                type="button"
                class={['head-btn', { 'is-on': s.layer === layer && h === head }]}
                aria-pressed={s.layer === layer && h === head}
                aria-label={`Show block ${s.layer + 1}, head ${h + 1} on the text`}
                onclick={() => onpick(s.layer, h)}
              >
                <span class="head-n" aria-hidden="true">{h + 1}</span>
                <Strip
                  values={recentWindow(weights)}
                  scale={1}
                  mode="amount"
                  kind="attention"
                  height={10}
                  label={`Attention of head ${h + 1} over the last ${HEAD_WINDOW} characters, newest on the right`}
                />
              </button>
            {/each}
          </span>
        {:else if s.part === 'mlp'}
          <span class="neurons">
            <span class="meter">
              <span style:width={`${((s.activeNeurons ?? 0) / (s.hiddenSize ?? 1)) * 100}%`}></span>
            </span>
            {s.activeNeurons} of {s.hiddenSize} units on
          </span>
        {:else}
          <span class="note">token + position</span>
        {/if}
      </span>

      <span class="stream" role="cell">
        <span class="cap">residual stream after the write</span>
        <Strip
          values={s.residual}
          scale={residualScale}
          label={`Residual stream after ${s.label}`}
        />
        <span
          class="written"
          title="How much this write changed the stream (length of the added vector)"
        >
          <span style:width={`${(s.written / (writtenMax || 1)) * 100}%`}></span>
        </span>
      </span>

      <span class="readout" role="cell">
        <span class="cap">if it stopped here</span>
        <span class="chip">{showChar(s.readout[0].ch)}</span>
        <span class="track">
          <span class="fill" style:width={`${s.readout[0].p * 100}%`}></span>
        </span>
        <span class="pct">
          {fmtPct(s.readout[0].p, s.readout[0].p > 0.99 && s.readout[0].p < 0.9995 ? 1 : 0)}
        </span>
      </span>
    </div>
  {/each}
</div>
<p class="key">
  Residual stream: <span class="sw neg"></span> negative, <span class="sw pos"></span> positive, one
  stripe per number. <span class="sw size"></span> The bar under it is how much this write changed it.
</p>

<style>
  .cap {
    display: none;
    color: var(--text-3);
  }
  .key {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-2);
  }
  .sw {
    display: inline-block;
    width: 0.7em;
    height: 0.7em;
    border-radius: 2px;
  }
  .sw.neg {
    background: var(--c-neg);
  }
  .sw.pos {
    background: var(--c-pos);
  }
  .sw.size {
    height: 3px;
    width: 1em;
    vertical-align: middle;
    background: var(--text-2);
  }
  .table {
    display: grid;
    gap: 2px;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
    min-width: 0;
  }
  .row {
    display: grid;
    grid-template-columns: 5.2rem minmax(9rem, 1.1fr) minmax(6rem, 1.2fr) 6.6rem;
    align-items: center;
    gap: var(--sp-3);
    padding: 5px var(--sp-2);
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--surface-raised) 55%, transparent);
    min-width: 0;
  }
  .row.head {
    background: transparent;
    color: var(--text-3);
    padding-block: 0 2px;
    align-items: end;
  }
  .row.is-final {
    box-shadow: inset 0 0 0 1px var(--line-strong);
  }
  .who {
    display: flex;
    flex-direction: column;
    line-height: 1.25;
  }
  .block {
    color: var(--text-3);
  }
  .part {
    color: var(--text);
    font-weight: 600;
  }
  .detail,
  .stream {
    min-width: 0;
  }
  .heads {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 2px 4px;
  }
  .head-btn {
    display: grid;
    grid-template-columns: 0.8rem 1fr;
    align-items: center;
    width: 100%;
    padding: 2px;
    font: inherit;
    color: var(--text-3);
    text-align: left;
    border: 1px solid transparent;
    border-radius: 3px;
    background: transparent;
    cursor: pointer;
  }
  .head-btn:hover {
    border-color: var(--text-3);
  }
  .head-btn.is-on {
    border-color: var(--text);
    color: var(--text);
  }
  .neurons {
    display: grid;
    gap: 4px;
    white-space: nowrap;
  }
  .meter,
  .written,
  .track {
    display: block;
    background: var(--surface);
    border-radius: 2px;
    overflow: hidden;
  }
  .meter {
    height: 5px;
  }
  .meter span {
    display: block;
    height: 100%;
    background: var(--c-vector);
  }
  .written {
    height: 3px;
    margin-top: 3px;
  }
  .written span {
    display: block;
    height: 100%;
    background: var(--text-2);
  }
  .note {
    color: var(--text-3);
  }
  .readout {
    display: grid;
    grid-template-columns: 1.5rem 1fr 2.5rem;
    align-items: center;
    gap: 6px;
  }
  .chip {
    text-align: center;
    color: var(--text);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    line-height: 1.4;
    font-size: var(--fs-0);
  }
  .track {
    height: 0.6rem;
  }
  .fill {
    display: block;
    height: 100%;
    background: var(--c-prob);
  }
  .pct {
    text-align: right;
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }

  @media (max-width: 44rem) {
    .row.head {
      display: none;
    }
    .cap {
      display: block;
      margin-bottom: 3px;
    }
    .readout .cap {
      grid-column: 1 / -1;
      margin: 0;
    }
    .row {
      grid-template-columns: 4.6rem 1fr;
      grid-template-areas:
        'who readout'
        'detail detail'
        'stream stream';
      gap: 6px var(--sp-2);
    }
    .who {
      grid-area: who;
    }
    .detail {
      grid-area: detail;
    }
    .stream {
      grid-area: stream;
    }
    .readout {
      grid-area: readout;
    }
  }
</style>
