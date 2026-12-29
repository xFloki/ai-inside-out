<!--
  The same 30 requests, served by the same machine under two rules. Each row is a slot of the
  batch and each bar a request: reading its prompt, then writing its answer. The learner changes
  how fast requests arrive and how many slots there are, and sees who waits and which slots idle.

  serving.ts simulates both runs from serving.json (timings of a real model and the workload):
  uv run python -m lessons.m12_production_and_responsibility.l01_serving.export
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Legend, Piece, Scene, Slider, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { makeRequests, serve, summarize, type Policy, type ServingData } from './serving';

  const LESSON = 'm12_production_and_responsibility/l01_serving';
  const START = { perSecond: 2, slots: 6 };
  const LANES: { policy: Policy; title: string; rule: string }[] = [
    { policy: 'static', title: 'Static batching', rule: 'a new batch when the last answer ends' },
    { policy: 'continuous', title: 'Continuous batching', rule: 'a free slot is refilled at once' },
  ];
  const tl = new Timeline({ duration: 12 });

  let data = $state<ServingData | null>(null);
  let perSecond = $state(START.perSecond);
  let slots = $state(START.slots);
  let hovered = $state<number | null>(null);

  onMount(async () => {
    data = await loadData<ServingData>(LESSON, 'serving');
    // Start on the finished runs: the whole comparison at a glance. Play replays it.
    tl.seek(tl.duration);
  });

  const lanes = $derived(
    LANES.map((lane) => {
      if (!data) return { ...lane, requests: [], summary: null };
      const requests = makeRequests(data.requests, perSecond);
      serve(data.measured, requests, slots, lane.policy);
      return { ...lane, requests, summary: summarize(requests, slots) };
    }),
  );
  /** Both lanes share one clock, as long as the slower run. */
  const span = $derived(Math.max(1, ...lanes.map((lane) => lane.summary?.total ?? 1)));
  const now = $derived(tl.progress * span);
  const ticks = $derived.by(() => {
    const seconds = span / 1000;
    const every = [5, 10, 20, 30, 60].find((step) => seconds / step <= 6) ?? 60;
    return Array.from({ length: Math.floor(seconds / every) + 1 }, (_, i) => i * every);
  });

  const left = (ms: number) => `${(100 * ms) / span}%`;
  const width = (from: number, to: number) =>
    `${(100 * Math.max(0, Math.min(to, now) - from)) / span}%`;
  const secs = (ms: number) => `${fmt(ms / 1000, 1)} s`;
  const waiting = (lane: (typeof lanes)[number]) =>
    lane.requests.filter((r) => r.arrival <= now && r.start > now).length;

  /** After a change, show the whole result instead of replaying it. */
  function changed() {
    tl.pause();
    tl.seek(tl.duration);
  }

  function reset() {
    perSecond = START.perSecond;
    slots = START.slots;
    hovered = null;
    changed();
  }
</script>

<Piece
  id="batching-lab"
  title="Thirty players, one machine"
  data="real"
  prompt="Press play and watch both queues. Then drag the slots down to 1."
  source="lessons/m12_production_and_responsibility/l01_serving/serving.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={data !== null}>
    {#snippet children()}
      <div class="top">
        <Legend
          items={[
            { label: 'reads the prompt', kind: 'token' },
            { label: 'writes the answer', kind: 'prob' },
          ]}
        />
        <span class="key"><i class="hatch"></i>empty slot</span>
      </div>
      {#each lanes as lane (lane.policy)}
        {@const queue = waiting(lane)}
        <section class="lane" aria-label={lane.title}>
          <header>
            <h4>{lane.title}</h4>
            <p class="rule">{lane.rule}</p>
            <p class="queue" aria-hidden="true">
              <span class="n">{queue} waiting</span>
              {#each { length: queue } as _, i (i)}<i></i>{/each}
            </p>
          </header>
          <div
            class="rows"
            role="img"
            aria-label={lane.summary
              ? `${lane.title}: ${slots} slots. Median time to first token ${secs(lane.summary.first_median)}, everything done after ${secs(lane.summary.total)}.`
              : lane.title}
          >
            {#each { length: slots } as _, slot (slot)}
              <div class="row">
                <span class="hatch idle" style:width={width(0, lane.summary?.total ?? 0)}></span>
                {#each lane.requests as r, i (i)}
                  {#if r.slot === slot && r.start < now}
                    <span
                      class="bar"
                      class:is-on={hovered === i}
                      class:is-off={hovered !== null && hovered !== i}
                      style:left={left(r.start)}
                      style:width={width(r.start, r.end)}
                      role="presentation"
                      onpointerenter={() => (hovered = i)}
                      onpointerleave={() => (hovered = null)}
                    >
                      <span
                        class="prefill"
                        style:width={`${(100 * (r.first - r.start)) / Math.max(1, Math.min(r.end, now) - r.start)}%`}
                      ></span>
                    </span>
                  {/if}
                {/each}
              </div>
            {/each}
            <span class="now" style:left={left(now)}></span>
          </div>
          {#if lane.summary}
            <dl>
              <div>
                <dt>first token, median</dt>
                <dd>{secs(lane.summary.first_median)}</dd>
              </div>
              <div>
                <dt>1 in 20 waits over</dt>
                <dd>{secs(lane.summary.first_p95)}</dd>
              </div>
              <div>
                <dt>tokens per second</dt>
                <dd>{fmt(lane.summary.tokens_per_second, 0)}</dd>
              </div>
              <div>
                <dt>slots in use</dt>
                <dd>{fmtPct(lane.summary.slots_busy, 0)}</dd>
              </div>
            </dl>
          {/if}
        </section>
      {/each}
      <div class="axis" aria-hidden="true">
        {#each ticks as tick (tick)}
          <span style:left={left(tick * 1000)}>{tick} s</span>
        {/each}
      </div>
    {/snippet}

    {#snippet caption()}
      {#if hovered !== null && data}
        Player {hovered + 1} gets an answer of {lanes[0].requests[hovered].answer} tokens. The first one
        comes after {secs(lanes[0].requests[hovered].first - lanes[0].requests[hovered].arrival)} with
        static batching and {secs(
          lanes[1].requests[hovered].first - lanes[1].requests[hovered].arrival,
        )} with continuous batching.
      {:else if slots === 1}
        With one slot there is nothing to refill: both rules serve one player at a time, and the
        queue grows.
      {:else}
        Same players, same questions, same machine. Point at a bar to follow one player through both
        runs.
      {/if}
    {/snippet}

    {#snippet position()}{fmt(now / 1000, 0)} s{/snippet}
  </Scene>

  {#snippet controls()}
    <Slider
      label="Questions per second"
      bind:value={perSecond}
      min={0.4}
      max={4}
      step={0.2}
      format={(v) => fmt(v, 1)}
      oninput={changed}
    />
    <Slider
      label="Slots"
      bind:value={slots}
      min={1}
      max={8}
      step={1}
      format={String}
      oninput={changed}
    />
  {/snippet}
</Piece>

<style>
  .top {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    align-items: center;
    margin-bottom: var(--sp-3);
    font: var(--fs-00) var(--font-mono);
    color: var(--text-2);
  }
  .key {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
  }
  .key i {
    width: 1.25rem;
    height: 0.65rem;
  }
  .hatch {
    border-radius: 3px;
    background: repeating-linear-gradient(-45deg, var(--line) 0 1px, transparent 1px 5px);
    box-shadow: inset 0 0 0 1px var(--line);
  }
  .lane {
    margin-bottom: var(--sp-4);
  }
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 0 var(--sp-3);
    margin-bottom: var(--sp-2);
    font: var(--fs-00) var(--font-mono);
    color: var(--text-2);
  }
  header h4 {
    margin: 0;
    font: 600 var(--fs-0) var(--font-mono);
    color: var(--text);
  }
  header p {
    margin: 0;
  }
  .queue {
    display: flex;
    align-items: center;
    gap: 3px;
    margin-left: auto;
    min-height: 1.4em;
  }
  .queue i {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--c-token);
  }
  .queue .n {
    margin-right: var(--sp-1);
    font-variant-numeric: tabular-nums;
  }
  .rows {
    position: relative;
    display: grid;
    gap: 3px;
  }
  .row {
    position: relative;
    height: 13px;
  }
  .idle {
    position: absolute;
    inset: 0 auto 0 0;
  }
  .bar {
    position: absolute;
    top: 0;
    bottom: 0;
    min-width: 2px;
    overflow: hidden;
    border-radius: 3px;
    background: var(--c-prob);
    box-shadow: 0 0 0 1px var(--surface);
  }
  .bar.is-off {
    opacity: 0.3;
  }
  .bar.is-on {
    box-shadow: 0 0 0 2px var(--text);
    z-index: 1;
  }
  .prefill {
    position: absolute;
    inset: 0 auto 0 0;
    max-width: 100%;
    background: var(--c-token);
  }
  .now {
    position: absolute;
    top: -3px;
    bottom: -3px;
    width: 1px;
    background: var(--text);
  }
  dl {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-5);
    margin: var(--sp-2) 0 0;
    font: var(--fs-00) var(--font-mono);
    font-variant-numeric: tabular-nums;
  }
  dl div {
    display: flex;
    gap: var(--sp-2);
  }
  dt {
    color: var(--text-2);
  }
  dd {
    margin: 0;
    font-weight: 600;
    color: var(--text);
  }
  .axis {
    position: relative;
    height: 1.3rem;
    border-top: 1px solid var(--line);
    font: var(--fs-00) var(--font-mono);
    color: var(--text-3);
  }
  .axis span {
    position: absolute;
    top: 0.2rem;
    transform: translateX(-50%);
    white-space: nowrap;
  }
  .axis span:first-child {
    transform: none;
  }
  @media (max-width: 34rem) {
    .queue {
      margin-left: 0;
      flex-basis: 100%;
    }
    .rule {
      display: none;
    }
    dl {
      display: grid;
      gap: var(--sp-1);
    }
    dl div {
      justify-content: space-between;
    }
  }
</style>
