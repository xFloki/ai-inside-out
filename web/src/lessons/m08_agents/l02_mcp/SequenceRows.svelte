<!--
  SequenceRows: a sequence diagram. One column per party, one row per message, in the
  order the messages were sent. A request is a solid arrow, a response a dashed one.

    <SequenceRows label="The price session" lanes={['user', 'model', 'host', 'server']}
                  {events} progress={(i) => travel(i, tl.step, tl.stepT, tl.atEnd)}
                  current={shown} bind:selected />

  The picture is a function of `progress`: 0 draws a dim arrow for a message that is
  still to come, 1 the whole arrow in color, anything between an arrow on its way. Rows are
  buttons: Tab reaches them and Enter selects one.
-->
<script lang="ts">
  import { kindVar } from '@kit';
  import { PARTY_LABEL, arrowLabel, eventKind, type McpEvent, type Party } from './sequence';

  interface Props {
    /** What the diagram shows, for screen readers. */
    label: string;
    /** The parties, left to right. */
    lanes: readonly Party[];
    /** A second line under each party's name. */
    subs?: Partial<Record<Party, string>>;
    /** The messages, top to bottom. */
    events: readonly McpEvent[];
    /** How far message i has traveled, 0 to 1. Default: all have arrived. */
    progress?: (index: number) => number;
    /** Index of the message the scene is at; it gets the bright row. */
    current?: number;
    /** Index of the selected message (bindable). */
    selected?: number | null;
    /** Called with the index of the message that was picked. */
    onpick?: (index: number) => void;
    /** Names the channel between two neighboring parties, printed above their columns. */
    bands?: readonly {
      from: Party;
      to: Party;
      label: string;
      /** Shown instead of `label` when the diagram is narrow. */
      short?: string;
      kind: 'token' | 'tool';
    }[];
  }

  let {
    label,
    lanes,
    subs = {},
    events,
    progress = () => 1,
    current = -1,
    selected = $bindable(null),
    onpick,
    bands = [],
  }: Props = $props();

  /** Center of a party's column, in percent of the width. */
  const center = (party: Party) => ((lanes.indexOf(party) + 0.5) / lanes.length) * 100;

  function pick(index: number) {
    selected = index;
    onpick?.(index);
  }
</script>

<div class="sequence" role="group" aria-label={label} style:--lanes={lanes.length}>
  <div class="heads">
    {#each lanes as party (party)}
      <div class="head">
        <span class="name">{PARTY_LABEL[party]}</span>
        {#if subs[party]}<span class="sub">{subs[party]}</span>{/if}
      </div>
    {/each}
  </div>

  {#if bands.length}
    <div class="bands" aria-hidden="true">
      {#each bands as band (band.label)}
        {@const a = center(band.from)}
        {@const b = center(band.to)}
        <span
          class="band"
          style:left={`${Math.min(a, b)}%`}
          style:width={`${Math.abs(b - a)}%`}
          style:--k={kindVar(band.kind)}
        >
          <span class="long">{band.label}</span>
          <span class="short">{band.short ?? band.label}</span>
        </span>
      {/each}
    </div>
  {/if}

  <ol class="rows">
    {#each lanes as party (party)}
      <li class="lifeline" aria-hidden="true" style:left={`${center(party)}%`}></li>
    {/each}
    {#each events as event, i (i)}
      {@const p = progress(i)}
      {@const a = center(event.from)}
      {@const b = center(event.to)}
      {@const tip = a + (b - a) * p}
      <li class="row" class:is-now={i === current} class:is-selected={i === selected}>
        <button
          type="button"
          class="hit"
          aria-pressed={i === selected}
          aria-label={`Message ${i + 1}: ${arrowLabel(event)}, from ${PARTY_LABEL[event.from]} to ${PARTY_LABEL[event.to]}`}
          onclick={() => pick(i)}
        >
          {#if p < 1}
            <span
              class="ghost"
              class:points-left={b < a}
              style:left={`${Math.min(tip, b)}%`}
              style:width={`${Math.abs(b - tip)}%`}
            ></span>
          {/if}
          <span class="text" class:is-future={p <= 0} style:left={`${(a + b) / 2}%`}>
            {arrowLabel(event)}
          </span>
          {#if p > 0}
            <span
              class="shaft"
              class:is-dashed={event.kind === 'response'}
              style:left={`${Math.min(a, tip)}%`}
              style:width={`${Math.abs(tip - a)}%`}
              style:--k={kindVar(eventKind(event))}
            ></span>
            <span
              class="tip"
              class:points-left={b < a}
              style:left={`${tip}%`}
              style:--k={kindVar(eventKind(event))}
            ></span>
          {/if}
        </button>
      </li>
    {/each}
  </ol>
</div>

<style>
  .sequence {
    container-type: inline-size;
    min-width: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text);
  }
  .heads {
    display: grid;
    grid-template-columns: repeat(var(--lanes), minmax(0, 1fr));
  }
  .head {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 1px;
    padding: 0 2px var(--sp-2);
    text-align: center;
    min-width: 0;
  }
  .name {
    padding: 0.2rem 0.55rem;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    font-weight: 600;
    white-space: nowrap;
  }
  .sub {
    color: var(--text-3);
    font-size: var(--fs-00);
    line-height: 1.3;
    overflow-wrap: anywhere;
  }

  .bands {
    position: relative;
    height: 1.6rem;
  }
  .band {
    position: absolute;
    top: 0;
    height: 100%;
    display: grid;
    place-items: center;
    border-top: 2px solid var(--k);
    color: var(--text-2);
    white-space: nowrap;
  }
  /* A small tick at each end, so the bracket reads as "between these two". */
  .band::before,
  .band::after {
    content: '';
    position: absolute;
    top: 0;
    width: 2px;
    height: 0.4rem;
    background: var(--k);
  }
  .band::before {
    left: 0;
  }
  .band::after {
    right: 0;
  }
  .band span {
    padding-top: 0.25rem;
    line-height: 1.2;
  }
  .band .short {
    display: none;
  }
  @container (max-width: 27rem) {
    .band .long {
      display: none;
    }
    .band .short {
      display: inline;
    }
  }

  .rows {
    position: relative;
    list-style: none;
    margin: 0;
    padding: var(--sp-1) 0;
  }
  .lifeline {
    position: absolute;
    top: 0;
    bottom: 0;
    width: 0;
    border-left: 1px dashed var(--line-strong);
    opacity: 0.55;
  }
  .row {
    position: relative;
    margin: 0;
  }
  .hit {
    position: relative;
    display: block;
    width: 100%;
    height: 2.1rem;
    padding: 0;
    border: 0;
    border-radius: var(--r-chip);
    background: transparent;
    color: inherit;
    font: inherit;
    cursor: pointer;
  }
  :global(html.is-capture) .hit {
    height: 1.85rem;
  }
  .hit:hover {
    background: color-mix(in oklab, var(--text) 6%, transparent);
  }
  .hit:focus-visible {
    outline: var(--focus);
    outline-offset: -2px;
  }
  .is-now .hit {
    background: color-mix(in oklab, var(--text) 9%, transparent);
  }
  .is-selected .hit {
    box-shadow: inset 0 0 0 1px var(--text-2);
  }

  .ghost {
    opacity: 0.45;
    position: absolute;
    top: 1.5rem;
    height: 0;
    border-top: 1px solid var(--line-strong);
  }
  .ghost::after {
    content: '';
    position: absolute;
    top: -4px;
    right: 0;
    border-top: 4px solid transparent;
    border-bottom: 4px solid transparent;
    border-left: 6px solid var(--line-strong);
  }
  .ghost.points-left::after {
    right: auto;
    left: 0;
    border-left: 0;
    border-right: 6px solid var(--line-strong);
  }
  .text {
    position: absolute;
    top: 0.12rem;
    transform: translateX(-50%);
    padding: 0 0.3rem;
    background: var(--surface);
    border-radius: var(--r-chip);
    color: var(--text-2);
    line-height: 1.25;
    white-space: nowrap;
  }
  .text.is-future {
    color: var(--text-3);
  }
  .is-now .text,
  .is-selected .text {
    color: var(--text);
    font-weight: 600;
  }
  .shaft {
    position: absolute;
    top: calc(1.5rem - 1px);
    height: 2px;
    background: var(--k);
  }
  .shaft.is-dashed {
    background: repeating-linear-gradient(90deg, var(--k) 0 6px, transparent 6px 10px);
  }
  .tip {
    position: absolute;
    top: calc(1.5rem - 5px);
    width: 0;
    height: 0;
    border-top: 5px solid transparent;
    border-bottom: 5px solid transparent;
    border-left: 8px solid var(--k);
    transform: translateX(-100%);
  }
  .tip.points-left {
    border-left: 0;
    border-right: 8px solid var(--k);
    transform: none;
  }
</style>
