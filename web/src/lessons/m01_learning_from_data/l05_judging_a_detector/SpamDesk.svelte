<!--
  A real spam filter and 2,564 messages it was not trained on. The learner moves the threshold,
  sets the price of both mistakes, makes spam rarer, and then tries the choice on new messages.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import { Button, ElementSize, Goal, Piece, Readout, Segmented, Slider, Tooltip } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import {
    LESSON,
    STOPS,
    accuracy,
    cheapest,
    cost,
    histogram,
    judge,
    precision,
    recall,
    sigmoid,
    type ScoreData,
  } from './judge';

  const SHARES = { common: 0.12, rare: 0.01, rarer: 0.001 };
  const LABEL = 20;
  const TICKS = [0.001, 0.1, 0.5, 0.9, 0.999];

  let data = $state.raw<ScoreData | null>(null);
  let z = $state(0);
  let rarity = $state<keyof typeof SHARES>('common');
  let missed = $state<'1' | '10'>('1');
  let lost = $state<'1' | '10' | '100'>('10');
  let set = $state<'val' | 'test'>('val');
  /** The bar under the pointer: which group, which bin. */
  let hover = $state<{ r: number; i: number } | null>(null);
  const size = new ElementSize();

  onMount(async () => {
    data = await loadData<ScoreData>(LESSON, 'scores');
  });

  const share = $derived(SHARES[rarity]);
  const groups = $derived(data?.words[set] ?? { spam: [0], real: [0] });
  const counts = $derived(judge(groups, z, share));
  const bill = $derived(cost(counts, Number(missed), Number(lost)));
  const nothing = $derived(1000 * share * Number(missed));
  const right = $derived(precision(counts));

  const width = $derived(Math.max(260, size.width));
  const PLOT = $derived(width > 480 ? 114 : 86);
  const x = $derived((logit: number) => ((logit + 9) / 18) * width);
  const rows = $derived(
    [
      { name: 'real messages', isSpam: false, bins: histogram(groups.real) },
      { name: 'spam', isSpam: true, bins: histogram(groups.spam) },
    ].map((row) => ({ ...row, top: Math.max(...row.bins) })),
  );

  /** 1,000 squares: the spam first, then the false alarms, then everybody else. */
  const squares = $derived.by(() => {
    const spam = Math.round(1000 * share);
    const caught = Math.round(counts.caught);
    const alarms = Math.round(counts.falseAlarms);
    return Array.from({ length: 1000 }, (_, i) =>
      i < caught ? 'caught' : i < spam ? 'missed' : i < spam + alarms ? 'false' : 'fine',
    );
  });
  /** The threshold when the learner switched to the new messages: moving it after that is peeking. */
  let settled = $state(0);
  $effect(() => {
    if (set === 'test') settled = untrack(() => z);
  });
  const lostHere = $derived(groups.real.filter((v) => v > z).length);
  const few = (n: number) => (n > 0 && n < 10 ? fmt(n, 1) : fmt(n, 0));
  /** Never round a small mistake away: 99.98% is not 100%. */
  const nearly = (p: number) => fmtPct(p, p > 0.999 && p < 1 ? 2 : 1);
  const money = (n: number) => fmt(n, n < 10 ? 2 : 1);
  const percent = (p: number) => fmtPct(p, p < 0.01 || p > 0.99 ? 2 : 0);

  function choose() {
    if (data) z = cheapest(data.words.val, share, Number(missed), Number(lost));
    set = 'val';
  }
  function reset() {
    z = 0;
    rarity = 'common';
    missed = '1';
    lost = '10';
    set = 'val';
  }
</script>

<Piece
  id="spam-desk"
  title="A spam filter on trial"
  data="real"
  prompt="Make spam 1 in 1,000 and press “Cheapest threshold”. Then switch to the new messages and look at the bill."
  source="lessons/m01_learning_from_data/l05_judging_a_detector/judge.py"
  grid={false}
  onreset={reset}
>
  <div class="layout">
    <div class="plot" use:size.observe>
      <svg
        {width}
        height={2 * (PLOT + LABEL) + 34}
        role="img"
        aria-label={`Two groups of messages by p(spam). Alarm above ${percent(sigmoid(z))}.`}
      >
        <rect class="zone" x={x(z)} y="0" width={width - x(z)} height={2 * (PLOT + LABEL)} />
        {#each rows as row, r (row.name)}
          {@const base = (r + 1) * (PLOT + LABEL)}
          <text class="row" x="0" y={base - PLOT - 6}>{row.name}</text>
          {#if !row.isSpam && lostHere > 0}
            <text class="lost" x={width} y={base - PLOT - 6} text-anchor="end">
              {fmt(lostHere, 0)} of {fmt(groups.real.length, 0)} lost
            </text>
          {/if}
          {#each row.bins as n, i (i)}
            {@const height = n ? Math.max(3, (n / row.top) * (PLOT - 6)) : 0}
            <rect
              class="bar"
              class:is-spam={row.isSpam}
              class:is-alarm={STOPS[i] >= z}
              x={x(STOPS[i]) + 1}
              width={width / 36 - 2}
              y={base - height}
              {height}
            />
          {/each}
          {#if !row.isSpam}
            {#each row.bins as n, i (i)}
              {#if n && STOPS[i] >= z}
                {@const top = base - Math.max(3, (n / row.top) * (PLOT - 6)) - 4}
                {@const mid = x(STOPS[i]) + width / 72}
                <path class="mark" d={`M${mid - 5} ${top - 8}h10l-5 8z`} />
              {/if}
            {/each}
          {/if}
          {#each row.bins as n, i (i)}
            <rect
              class="hit"
              role="presentation"
              x={x(STOPS[i])}
              width={width / 36}
              y={base - PLOT}
              height={PLOT}
              onpointerenter={() => (hover = n ? { r, i } : null)}
              onpointerleave={() => (hover = null)}
            />
          {/each}
          <line class="base" x1="0" x2={width} y1={base} y2={base} />
        {/each}
        <line class="limit" x1={x(z)} x2={x(z)} y1="0" y2={2 * (PLOT + LABEL)} />
        {#each TICKS as p (p)}
          <text
            class="tick"
            x={x(Math.log(p / (1 - p)))}
            y={2 * (PLOT + LABEL) + 15}
            text-anchor="middle"
          >
            {fmtPct(p, p < 0.01 || p > 0.99 ? 1 : 0)}
          </text>
        {/each}
        <text class="tick" x={width / 2} y={2 * (PLOT + LABEL) + 31} text-anchor="middle">
          p(spam), each group to its own height
        </text>
      </svg>
      <Tooltip
        x={hover ? x(STOPS[hover.i]) : 0}
        y={hover ? (hover.r + 1) * (PLOT + LABEL) - PLOT / 2 : 0}
        visible={hover !== null}
        bound={width}
      >
        {#if hover}
          {fmt(rows[hover.r].bins[hover.i], 0)}
          {rows[hover.r].name}, p from {percent(sigmoid(STOPS[hover.i]))} to {percent(
            sigmoid(STOPS[hover.i + 1]),
          )}
        {/if}
      </Tooltip>
    </div>
    <div class="side">
      <p class="cap">1,000 messages would become</p>
      <div class="squares" aria-hidden="true">
        {#each squares as kind, i (i)}<i class={kind}></i>{/each}
      </div>
      <dl>
        <div>
          <dt><i class="caught"></i>spam caught</dt>
          <dd>{few(counts.caught)}</dd>
        </div>
        <div>
          <dt><i class="missed"></i>spam missed</dt>
          <dd>{few(counts.missed)}</dd>
        </div>
        <div>
          <dt><i class="false"></i>real, lost</dt>
          <dd>{few(counts.falseAlarms)}</dd>
        </div>
        <div>
          <dt><i class="fine"></i>real, delivered</dt>
          <dd>{few(counts.leftAlone)}</dd>
        </div>
      </dl>
    </div>
  </div>

  {#snippet readout()}
    <Readout label="right" value={nearly(accuracy(counts))} hint="accuracy" />
    <Readout label="spam caught" value={fmtPct(recall(counts), 0)} hint="recall" kind="prob" />
    <Readout
      label="alarms that are right"
      value={Number.isNaN(right) ? 'no alarms' : fmtPct(right, 0)}
      hint="precision"
      kind="prob"
    />
    <Readout
      label="bill"
      value={money(bill)}
      hint={`doing nothing: ${nothing < 10 ? money(nothing) : fmt(nothing, 0)}`}
      kind="grad"
      large
    />
    <Goal
      id="m01-l05-beat-nothing"
      met={rarity !== 'common' &&
        set === 'test' &&
        missed === '1' &&
        lost !== '1' &&
        z === settled &&
        bill < 0.9 * nothing}
      label="With rare spam and a dear lost message, choose a threshold first. Then switch to the new messages and beat doing nothing by a tenth or more"
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Alarm above"
      bind:value={z}
      min={-9}
      max={9}
      step={0.5}
      format={(v) => percent(sigmoid(v))}
      kind="param"
    />
    <Button onclick={choose} disabled={!data}>Cheapest threshold</Button>
    <Segmented
      label="Spam is"
      bind:value={rarity}
      options={[
        { value: 'common', label: '12 in 100' },
        { value: 'rare', label: '1 in 100' },
        { value: 'rarer', label: '1 in 1,000' },
      ]}
    />
    <div class="prices">
      <Segmented label="Price: missed spam" bind:value={missed} options={['1', '10']} />
      <Segmented label="Price: lost real message" bind:value={lost} options={['1', '10', '100']} />
    </div>
    <Segmented
      label="Messages"
      bind:value={set}
      options={[
        { value: 'val', label: 'To choose on' },
        { value: 'test', label: 'New ones' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 17rem;
    gap: var(--sp-5);
  }
  .prices {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3) var(--sp-5);
  }
  .hit {
    fill: transparent;
  }
  .mark {
    fill: var(--c-grad);
  }
  .lost {
    fill: var(--text-2);
  }
  .plot {
    position: relative;
    min-width: 0;
  }
  svg {
    display: block;
    overflow: visible;
  }
  text {
    font: var(--fs-00) var(--font-mono);
    fill: var(--text-3);
  }
  .row {
    fill: var(--text);
  }
  .zone {
    fill: color-mix(in oklab, var(--text) 8%, transparent);
  }
  .base {
    stroke: var(--line-strong);
  }
  .limit {
    stroke: var(--text);
    stroke-width: 2;
  }
  .bar {
    fill: var(--c-neutral);
  }
  .bar.is-alarm {
    fill: transparent;
    stroke: var(--c-grad);
    stroke-width: 1.5;
  }
  .bar.is-spam {
    fill: var(--c-grad);
  }
  .bar.is-spam.is-alarm {
    fill: var(--c-prob);
    stroke: none;
  }
  .cap {
    margin: 0 0 var(--sp-2);
    font: var(--fs-00) var(--font-mono);
    color: var(--text-2);
  }
  .squares {
    display: grid;
    grid-template-columns: repeat(40, 1fr);
    gap: 1px;
  }
  .squares i {
    aspect-ratio: 1;
  }
  i.fine {
    background: color-mix(in oklab, var(--c-neutral) 35%, transparent);
  }
  i.caught {
    background: var(--c-prob);
  }
  i.missed {
    background: var(--c-grad);
  }
  i.false {
    box-shadow: inset 0 0 0 1.5px var(--c-grad);
  }
  dl {
    margin: var(--sp-3) 0 0;
    font: var(--fs-0) var(--font-mono);
    color: var(--text-2);
  }
  dl div {
    display: flex;
    justify-content: space-between;
    gap: var(--sp-3);
    line-height: 1.7;
  }
  dt i {
    display: inline-block;
    width: 0.7em;
    height: 0.7em;
    margin-right: 0.6em;
  }
  dd {
    margin: 0;
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  @media (max-width: 46rem) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-4);
    }
  }
</style>
