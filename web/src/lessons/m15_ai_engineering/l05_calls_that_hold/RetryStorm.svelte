<!--
  RetryStorm: forty requests are sent in the same second to a service that allows two per second.
  Every row is one request, every mark one try. The learner picks when a refused request comes back.

  Data: storm.json, a simulation:
  uv run python -m lessons.m15_ai_engineering.l05_calls_that_hold.export
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Legend, Piece, Readout, Scene, Segmented, Timeline } from '@kit';
  import Tooltip from '@kit/chart/Tooltip.svelte';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON } from './budget';

  interface Strategy {
    id: string;
    label: string;
    answered: number;
    sent: number;
    events: [number, number, number][]; // second, request, answered or not
  }
  interface Storm {
    requests: number;
    strategies: Strategy[];
  }
  const SPAN = 33; // seconds on the axis: the last try of the slowest rule is at 31.5
  const TOP = 6;
  const ROW = 7;
  const LEFT = 8;

  let storm = $state.raw<Storm | null>(null);
  let chosen = $state('at_once');
  let hover = $state<{ row: number; x: number; y: number } | null>(null);
  const tl = new Timeline({ duration: 11 });
  const box = new ElementSize(640, 320);

  onMount(async () => {
    storm = await loadData<Storm>(LESSON, 'storm');
    // Start on the finished run: the whole picture at a glance. Play replays it.
    tl.seek(tl.duration);
  });

  const strategy = $derived(storm?.strategies.find((s) => s.id === chosen));
  const options = $derived((storm?.strategies ?? []).map((s) => ({ value: s.id, label: s.label })));
  const rows = $derived.by(() => {
    if (!storm || !strategy) return [];
    const list = Array.from({ length: storm.requests }, (_, id) => {
      const tries = strategy.events.filter((e) => e[1] === id);
      const last = tries[tries.length - 1];
      return { id, tries, done: last[2] === 1, end: last[0] };
    });
    // The answered ones first, in the order of their answers.
    return list.sort((a, b) => Number(b.done) - Number(a.done) || a.end - b.end || a.id - b.id);
  });
  const now = $derived(tl.progress * SPAN);
  const seen = $derived((strategy?.events ?? []).filter((e) => e[0] <= now));
  const answered = $derived(seen.filter((e) => e[2]).length);
  const gaveUp = $derived(rows.filter((row) => !row.done && row.end <= now).length);

  const x = $derived((second: number) => LEFT + (second / SPAN) * (box.width - 2 * LEFT));
  const height = $derived(TOP + (storm?.requests ?? 40) * ROW + 22);
  const TICKS = [0, 5, 10, 15, 20, 25, 30];

  function point(event: PointerEvent) {
    const frame = (event.currentTarget as SVGElement).getBoundingClientRect();
    const y = event.clientY - frame.top;
    const row = Math.floor((y - TOP) / ROW);
    hover = rows[row] ? { row, x: event.clientX - frame.left, y } : null;
  }
  function reset() {
    chosen = 'at_once';
    tl.pause();
    tl.seek(tl.duration);
  }
</script>

<Piece
  id="retry-storm"
  title="Forty requests in the same second"
  data="real"
  prompt="Change when a refused request tries again. Which rule gets all forty answered?"
  source="lessons/m15_ai_engineering/l05_calls_that_hold/storm.py"
  onreset={reset}
  grid={false}
>
  <Scene timeline={tl} ready={storm !== null}>
    {#snippet children()}
      <div class="screen" use:box.observe>
        <svg
          width="100%"
          {height}
          role="img"
          aria-label={strategy
            ? `Try again ${strategy.label}: ${strategy.answered} of 40 requests answered, ${strategy.sent} calls sent.`
            : 'Loading'}
          onpointermove={point}
          onpointerleave={() => (hover = null)}
        >
          {#each TICKS as second (second)}
            <line
              class="tick"
              x1={x(second)}
              x2={x(second)}
              y1={TOP}
              y2={TOP + rows.length * ROW}
            />
            <text
              class="axis"
              x={x(second)}
              y={height - 4}
              text-anchor={second ? 'middle' : 'start'}
            >
              {second}{second === 30 ? ' s' : ''}
            </text>
          {/each}
          {#each rows as row, i (row.id)}
            {@const y = TOP + (i + 0.5) * ROW}
            <line
              class="waiting"
              class:is-on={hover?.row === i}
              x1={x(0)}
              x2={x(Math.min(now, row.end))}
              y1={y}
              y2={y}
            />
            {#each row.tries as [second, , ok], k (k)}
              {#if second <= now}
                {#if ok}
                  <circle class="ok" cx={x(second)} cy={y} r="3" />
                {:else}
                  <rect class="no" x={x(second) - 1.25} y={y - 2.75} width="2.5" height="5.5" />
                {/if}
              {/if}
            {/each}
          {/each}
          <line class="now" x1={x(now)} x2={x(now)} y1={TOP} y2={TOP + rows.length * ROW} />
        </svg>
        {#if hover && rows[hover.row]}
          {@const row = rows[hover.row]}
          <Tooltip x={hover.x} y={hover.y} visible bound={box.width}>
            {row.tries.length}
            {row.tries.length === 1 ? 'try' : 'tries'},
            {row.done ? 'answered' : 'gave up'} at {fmt(row.end, 1)} s
          </Tooltip>
        {/if}
      </div>
      <Legend
        items={[
          { kind: 'grad', label: 'refused' },
          { kind: 'prob', label: 'answered', mark: 'dot' },
          { kind: 'neutral', label: 'waiting', mark: 'line' },
        ]}
      />
    {/snippet}
    {#snippet position()}
      {fmt(now, 0)} s
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="answered" value={storm ? `${answered} of 40` : '–'} kind="prob" />
    <Readout label="calls sent" value={storm ? `${seen.length}` : '–'} />
    <Readout label="gave up" value={storm ? `${gaveUp}` : '–'} hint="after 6 tries" />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Try again" {options} bind:value={chosen} />
  {/snippet}
</Piece>

<style>
  .screen {
    position: relative;
    margin-bottom: var(--sp-3);
  }
  svg {
    display: block;
  }
  .tick {
    stroke: var(--surface-sunk);
  }
  .axis {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    fill: var(--text-2);
  }
  .waiting {
    stroke: var(--c-neutral);
    opacity: 0.35;
  }
  .waiting.is-on {
    opacity: 1;
  }
  .no {
    fill: var(--c-grad);
  }
  .ok {
    fill: var(--c-prob);
  }
  .now {
    stroke: var(--text);
    opacity: 0.6;
  }
</style>
