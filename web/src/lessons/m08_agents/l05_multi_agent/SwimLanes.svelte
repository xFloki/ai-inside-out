<!--
  Swimlanes: one lane per agent, time from left to right.

  Gray blocks are model calls, violet blocks are tools running, and the vertical
  arrows are the only things that cross between agents: a brief going out and a
  summary coming back. Each lane also shows how full that agent's context is.

  Everything is in runs.json, written by lessons/m08_agents/l05_multi_agent/export.py.
  The model is scripted. The loop, the delegation, the token estimates, the clock and
  the check of the final answer are the code of the lesson.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import {
    Piece,
    Scene,
    Readout,
    Legend,
    Segmented,
    Timeline,
    prefersReducedMotion,
    isCapturing,
  } from '@kit';
  import { loadData } from '@core/data';
  import {
    clockAt,
    contextAt,
    describe,
    shortCalls,
    toBeats,
    tokensAt,
    type LaneRun,
    type Runs,
  } from './lanes';

  const exact = (n: number) => n.toLocaleString('en-US'); // the prose quotes exact counts
  const LESSON = 'm08_agents/l05_multi_agent';
  const TASKS = [
    { value: 'broad', label: 'Nine lookups' },
    { value: 'coupled', label: 'Two functions that must agree' },
  ];
  const MODES: Record<string, string> = {
    single_steps: '1 agent, one read at a time',
    single_parallel: '1 agent, parallel reads',
    single: '1 agent',
    multi: 'Lead and subagents',
    multi_shared: 'Subagents, context passed on',
  };
  const LANE = 58; // height of one lane, px
  const TOP = 24; // from the top of a lane to its bar
  const BAR = 20;

  let data = $state<Runs | null>(null);
  let task = $state('broad');
  let mode = $state('multi');
  let width = $state(0);
  let replay = false;

  onMount(async () => {
    data = await loadData<Runs>(LESSON, 'runs');
  });

  const options = $derived((data?.runs ?? []).filter((r) => r.task === task));
  const run = $derived<LaneRun | null>(options.find((r) => r.mode === mode) ?? null);
  const beats = $derived(run ? toBeats(run) : []);
  const tl = $derived.by(() => {
    const n = Math.max(1, beats.length);
    return new Timeline({ duration: n * (n > 12 ? 0.8 : 1.8), steps: n });
  });
  const k = $derived(Math.min(tl.step, Math.max(0, beats.length - 1)));
  const finished = $derived(beats.length > 0 && k === beats.length - 1);
  const now = $derived(beats[k] ? clockAt(beats[k], tl.stepT) : 0);

  // One scale per task, so the lengths of its runs can be compared.
  const longest = $derived(Math.max(1, ...options.map((r) => r.summary.seconds)));
  const inner = $derived(Math.max(0, width - 12));
  const x = (t: number) => 6 + (t / longest) * inner;
  const height = $derived((run?.agents.length ?? 1) * LANE + 18);
  const row = (agent: string) => Math.max(0, run?.agents.indexOf(agent) ?? 0) * LANE;
  const peak = $derived(Math.max(1, ...options.map((r) => r.summary.lead_peak_context)));

  const bars = $derived((run?.events ?? []).filter((e) => e.kind === 'model' || e.kind === 'tool'));
  const messages = $derived.by(() => {
    let last = -Infinity;
    return (run?.events ?? [])
      .filter((e) => e.kind === 'delegate' || e.kind === 'return')
      .map((e) => {
        // Messages sent at almost the same moment are drawn side by side, never early.
        const at = x(e.t_start);
        const px = at - last < 7 ? last + 7 : at;
        last = px;
        const out = e.kind === 'delegate';
        return {
          ...e,
          px,
          y1: row(e.agent) + TOP + (out ? BAR : 0),
          y2: row(e.to ?? '') + TOP + (out ? 0 : BAR),
        };
      });
  });

  $effect(() => {
    const timeline = tl;
    if (!replay) return;
    replay = false;
    untrack(() => {
      if (!prefersReducedMotion() && !isCapturing()) timeline.play();
    });
  });

  function pickTask(value: string) {
    replay = true;
    task = value;
    mode = 'multi'; // both tasks have it
  }
  function pickMode(value: string) {
    replay = true;
    mode = value;
  }
  function reset() {
    tl.reset();
    task = 'broad';
    mode = 'multi';
  }

  function explain(): string {
    if (!run || !beats[k]) return '';
    if (finished) {
      return run.ok
        ? 'Done, and the answer is right. Compare the tokens and the clock with the other ways.'
        : `The pieces do not fit. Running the two functions together gives ${run.outcome}.`;
    }
    const kinds = new Set(beats[k].events.map((e) => e.kind));
    if (kinds.has('delegate')) {
      return 'A brief goes out. It is everything the subagent will know: it does not see the user, the plan or the other agents.';
    }
    if (kinds.has('return')) {
      return task === 'broad'
        ? 'A summary comes back. The pages the subagent read stay behind in its own context.'
        : 'The code comes back. Nothing says that a field name was chosen while writing it.';
    }
    if (kinds.has('tool')) {
      return run.agents.length > 1
        ? 'Each subagent fills its own context. The lead’s does not grow.'
        : 'Everything read goes into the only context there is, and is read again on every later call.';
    }
    return k === 0
      ? 'The first model call reads the task and decides what to do.'
      : 'A model call: it reads its whole context and writes the next step.';
  }
</script>

<Piece
  id="swim-lanes"
  title="One agent or several"
  data="scripted"
  prompt="Play the nine lookups. Then switch to the two functions that must agree, and find the word that breaks them."
  source="lessons/m08_agents/l05_multi_agent/export.py"
  grid={false}
  onreset={reset}
>
  <div class="pick">
    <Segmented label="Task" value={task} options={TASKS} onchange={pickTask} />
    <Segmented
      label="Who does it"
      value={mode}
      options={options.map((r) => ({ value: r.mode, label: MODES[r.mode] ?? r.label }))}
      onchange={pickMode}
    />
  </div>

  {#key `${data !== null}/${task}/${mode}`}
    <Scene timeline={tl} ready={data !== null}>
      {#snippet children()}
        {#if !run || !beats[k]}
          <p class="loading">Loading…</p>
        {:else}
          <p class="task">{data?.tasks[task]?.prompt}</p>
          <div class="lanes" bind:clientWidth={width} style:height={`${height}px`}>
            {#each run.agents as agent (agent)}
              {@const tokens = contextAt(run, agent, now)}
              <div class="lane" style:top={`${row(agent)}px`} style:height={`${LANE}px`}>
                <span class="name">{agent}</span>
                <span class="gauge" aria-hidden="true">
                  <span class="fill" style:width={`${Math.min(1, tokens / peak) * 100}%`}></span>
                </span>
                <span class="count">{exact(tokens)} tokens</span>
              </div>
            {/each}
            {#if width > 0}
              <svg
                {width}
                {height}
                role="img"
                aria-label="Model calls, tools and messages over time"
              >
                {#each run.agents as agent (agent)}
                  <line
                    class="rail"
                    x1={x(0)}
                    x2={x(run.summary.seconds)}
                    y1={row(agent) + TOP + BAR / 2}
                    y2={row(agent) + TOP + BAR / 2}
                  />
                {/each}
                {#each bars as e, i (i)}
                  {@const w = Math.max(2, x(e.t_end) - x(e.t_start) - 1)}
                  <rect
                    class="ghost {e.kind}"
                    x={x(e.t_start)}
                    y={row(e.agent) + TOP}
                    width={w}
                    height={BAR}
                    rx="2"
                  >
                    <title>
                      {`${e.agent}, ${e.kind === 'model' ? 'model call' : 'tool'}: ${e.t_start.toFixed(1)} to ${e.t_end.toFixed(1)} s`}
                    </title>
                  </rect>
                  {#if now > e.t_start}
                    <rect
                      class={e.kind}
                      x={x(e.t_start)}
                      y={row(e.agent) + TOP}
                      width={Math.min(w, Math.max(0, x(now) - x(e.t_start)))}
                      height={BAR}
                      rx="2"
                      pointer-events="none"
                    />
                  {/if}
                {/each}
                {#each messages as m, i (i)}
                  {#if now >= m.t_start && k >= beats.findIndex( (b) => b.events.some((e) => e.kind === m.kind && e.agent === m.agent && e.to === m.to && e.t_start === m.t_start) )}
                    {@const dir = m.y2 > m.y1 ? 1 : -1}
                    <g class="message {m.kind}">
                      <line x1={m.px} x2={m.px} y1={m.y1} y2={m.y2 - dir * 5} />
                      <path
                        d={`M ${m.px - 4} ${m.y2 - dir * 6} L ${m.px} ${m.y2} L ${m.px + 4} ${m.y2 - dir * 6} Z`}
                      />
                    </g>
                  {/if}
                {/each}
                {#each run.agents as agent (agent)}
                  <line
                    class="head"
                    x1={x(now)}
                    x2={x(now)}
                    y1={row(agent) + TOP - 3}
                    y2={row(agent) + TOP + BAR + 3}
                  />
                {/each}
                <text x={x(0)} y={height - 4}>0 s</text>
                <text x={x(longest)} y={height - 4} text-anchor="end">
                  {longest.toFixed(1)} s, the slowest way
                </text>
              </svg>
            {/if}
          </div>

          <div class="log" aria-label="What happens now">
            {#each beats as b, i (i)}
              <div
                class="panel"
                class:is-on={i === k}
                class:is-final={i === beats.length - 1}
                class:is-prose={task === 'broad'}
                aria-hidden={i !== k}
              >
                {#if i === beats.length - 1}
                  <p class="who">final answer</p>
                  <p class="text">{shortCalls(run.answer)}</p>
                  <p class="verdict" class:is-bad={!run.ok}>
                    <span class="lamp"></span>
                    {!run.ok
                      ? run.outcome
                      : task === 'broad'
                        ? 'correct: the only one that meets all three needs'
                        : `runs: ${run.outcome}`}
                  </p>
                {:else}
                  {#each describe(b.events) as entry, j (j)}
                    <div class="entry">
                      <p class="who">{entry.who}, {entry.kind}</p>
                      <p class="text">{entry.text}</p>
                    </div>
                  {/each}
                {/if}
              </div>
            {/each}
          </div>
        {/if}
      {/snippet}

      {#snippet caption()}
        {explain()}
      {/snippet}

      {#snippet position()}
        step {k + 1}/{Math.max(1, beats.length)}
      {/snippet}
    </Scene>
  {/key}

  {#snippet readout()}
    <Readout
      label="tokens used"
      hint={run ? `of ${exact(run.summary.total_tokens)}` : ''}
      value={run ? exact(tokensAt(run, now)) : '…'}
      large
    />
    <Readout
      label={run && run.agents.length > 1 ? 'lead’s context' : 'agent’s context'}
      hint={run ? `peak ${exact(run.summary.lead_peak_context)}` : ''}
      value={run ? exact(contextAt(run, run.agents[0], now)) : '…'}
      kind="token"
    />
    <Readout label="clock" hint="simulated" value={`${now.toFixed(1)} s`} />
    <Legend
      items={[
        { kind: 'neutral', label: 'model call', mark: 'box' },
        ...(task === 'broad' || !run || run.events.some((e) => e.kind === 'tool')
          ? [{ kind: 'tool' as const, label: 'tool running', mark: 'box' as const }]
          : []),
        { kind: 'token', label: 'brief, context size', mark: 'box' },
        { kind: 'prob', label: 'summary', mark: 'box' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 26rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
  .pick {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3) var(--sp-5);
    margin-bottom: var(--sp-4);
  }
  .task {
    margin: 0 0 var(--sp-4);
    max-width: 75ch;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .lanes {
    position: relative;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .lane {
    position: absolute;
    left: 6px;
    right: 6px;
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    max-height: 18px;
    color: var(--text-2);
  }
  .name {
    color: var(--text);
    min-width: 7.5em;
  }
  .gauge {
    width: 72px;
    height: 6px;
    border-radius: 2px;
    position: relative;
    z-index: 1;
    background: var(--surface-raised);
    overflow: hidden;
  }
  .fill {
    display: block;
    height: 100%;
    background: var(--c-token);
  }
  .count {
    font-variant-numeric: tabular-nums;
  }
  /* Arrows pass between a name and its counter, so both sit on the screen color. */
  .name,
  .count {
    position: relative;
    z-index: 1;
    padding-right: 3px;
    background: var(--inst-bg);
  }
  svg {
    position: absolute;
    inset: 0;
    font-family: var(--font-mono);
    font-size: 11px;
  }
  svg text {
    fill: var(--text-3);
  }
  .rail {
    stroke: var(--line);
  }
  .ghost {
    fill: none;
    stroke: var(--line-strong);
    stroke-width: 1;
  }
  .model {
    fill: var(--c-neutral);
  }
  .tool {
    fill: var(--c-tool);
  }
  .ghost.model,
  .ghost.tool {
    fill-opacity: 0.18;
  }
  .message line {
    stroke-width: 2;
  }
  .message.delegate {
    stroke: var(--c-token);
    fill: var(--c-token);
  }
  .message.return {
    stroke: var(--c-prob);
    fill: var(--c-prob);
  }
  .head {
    stroke: var(--text);
    stroke-width: 1;
  }

  /* All steps share one cell, so the height never changes while a run plays. */
  .log {
    display: grid;
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .panel {
    grid-area: 1 / 1;
    min-width: 0;
    visibility: hidden;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr));
    gap: var(--sp-3) var(--sp-4);
    align-content: start;
  }
  .panel.is-final {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-1);
  }
  .panel.is-on {
    visibility: visible;
  }
  .entry {
    min-width: 0;
  }
  .who {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .text {
    margin: 2px 0 0;
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .verdict {
    margin: 0;
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    color: var(--text);
  }
  /* On a phone the arrows need the room, and the count says the same as the gauge. */
  @media (max-width: 700px) {
    .gauge {
      display: none;
    }
    .panel.is-final .text {
      white-space: pre;
      overflow-x: auto;
    }
    .panel.is-final.is-prose .text {
      white-space: pre-wrap;
    }
  }
  .lamp {
    flex: none;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--c-prob);
  }
  .is-bad .lamp {
    background: var(--c-grad);
    border-radius: 2px;
  }
</style>
