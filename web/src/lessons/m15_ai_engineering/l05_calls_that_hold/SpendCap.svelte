<!--
  SpendCap: 22 recorded tasks of a research agent, one row each, every call as long as its price.
  A cap is checked before each call. The learner moves it and sees which tasks stop.

  Data: tasks.json, from recorded/agent_calls.json. budget.ts replays the cap in the browser.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Goal, Legend, Piece, Readout, Slider } from '@kit';
  import Tooltip from '@kit/chart/Tooltip.svelte';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { cost, LESSON, underCap, type TaskData } from './budget';

  const START = 12;
  const KEEP = 12;
  const MOST = 0.125; // dollars at the right edge
  const ROW = 14;
  const LEFT = 22;

  let data = $state.raw<TaskData | null>(null);
  let cents = $state(START);
  let hover = $state<{ row: number; x: number; y: number } | null>(null);
  const box = new ElementSize(640, 330);

  onMount(async () => {
    data = await loadData<TaskData>(LESSON, 'tasks');
  });

  const result = $derived(data ? underCap(data, cents / 100) : null);
  const allRight = $derived(data?.tasks.filter((task) => task.right).length ?? 0);
  const lowest = $derived(data?.caps.find((row) => row.right >= KEEP)?.cents);
  const rows = $derived(
    (result?.runs ?? []).map((run) => {
      let from = 0;
      const calls = run.task.calls.map(([input, output], i) => {
        const dollars = cost(data!.price, input, output);
        const call = { from, dollars, made: i < run.made };
        from += dollars;
        return call;
      });
      return { ...run, calls, full: from, done: run.made === run.task.calls.length };
    }),
  );
  const x = $derived((dollars: number) => LEFT + (dollars / MOST) * (box.width - LEFT - 6));
  const height = $derived(Math.max(1, rows.length) * ROW + 24);
  const inCents = (dollars: number) => `${fmt(dollars * 100, 1)} ¢`;

  function point(event: PointerEvent) {
    const frame = (event.currentTarget as SVGElement).getBoundingClientRect();
    const y = event.clientY - frame.top;
    const row = Math.floor(y / ROW);
    hover = rows[row] ? { row, x: event.clientX - frame.left, y } : null;
  }
</script>

<Piece
  id="spend-cap"
  title="A cap on every task"
  data="real"
  prompt="Lower the cap. Which tasks stop, and do you lose good answers or bad ones?"
  source="lessons/m15_ai_engineering/l05_calls_that_hold/budget.py"
  onreset={() => (cents = START)}
  grid={false}
>
  <div class="screen" use:box.observe>
    <svg
      width="100%"
      {height}
      role="img"
      aria-label={result
        ? `With a cap of ${cents} cents, ${result.stopped} of 22 tasks stop and ${result.right} right answers remain.`
        : 'Loading'}
      onpointermove={point}
      onpointerleave={() => (hover = null)}
    >
      {#each rows as row, i (row.task.question)}
        {@const y = i * ROW}
        <text class="mark" class:is-right={row.done && row.task.right} x="2" y={y + 11}>
          {row.done ? (row.task.right ? '✓' : '×') : '–'}
        </text>
        {#each row.calls as call, k (k)}
          <rect
            class="call"
            class:is-made={call.made}
            x={x(call.from) + 0.5}
            y={y + 2}
            width={Math.max(1, x(call.from + call.dollars) - x(call.from) - 1.5)}
            height={ROW - 4}
          />
        {/each}
      {/each}
      <line class="cap" x1={x(cents / 100)} x2={x(cents / 100)} y1="0" y2={rows.length * ROW} />
      {#each [0, 4, 8, 12] as tick (tick)}
        <text class="axis" x={x(tick / 100)} y={height - 5} text-anchor={tick ? 'middle' : 'start'}>
          {tick} ¢
        </text>
      {/each}
    </svg>
    {#if hover && rows[hover.row]}
      {@const row = rows[hover.row]}
      <Tooltip x={hover.x} y={hover.y} visible bound={box.width}>
        {row.task.question}<br />
        {row.made} of {row.calls.length} calls, {inCents(row.spent)}
      </Tooltip>
    {/if}
  </div>
  <Legend
    items={[
      { kind: 'token', label: 'one call, as long as its price' },
      { kind: 'neutral', label: 'not made' },
    ]}
  />
  <p class="note">
    <span>✓ right answer</span> <span>× wrong answer</span> <span>– stopped by the cap</span>
  </p>

  {#snippet readout()}
    <Readout label="spent" value={result ? `$${fmt(result.spent, 2)}` : '–'} kind="token" />
    <Readout label="stopped" value={result ? `${result.stopped} of 22` : '–'} />
    <Readout label="right answers" value={result ? `${result.right} of ${allRight}` : '–'} />
    <Goal
      id="m15-l05-cap"
      label="Find the lowest cap that keeps 12 of the 13 right answers."
      met={result !== null && cents === lowest}
      success="At 8 cents, four tasks stop. Three of them were going to be wrong."
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Cap for each task"
      bind:value={cents}
      min={2}
      max={12}
      step={1}
      format={(v) => `${v} ¢`}
      width="16rem"
    />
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
  .mark {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    fill: var(--text-2);
  }
  .mark.is-right {
    fill: var(--c-prob);
  }
  .call {
    fill: var(--c-neutral);
    opacity: 0.55;
  }
  .call.is-made {
    fill: var(--c-token);
    opacity: 1;
  }
  .cap {
    stroke: var(--text);
    stroke-width: 2;
  }
  .axis {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    fill: var(--text-2);
  }
  .note span {
    margin-right: var(--sp-3);
    white-space: nowrap;
  }
  .note {
    margin: var(--sp-2) 0 0;
    color: var(--text-2);
    font-size: var(--fs-0);
  }
</style>
