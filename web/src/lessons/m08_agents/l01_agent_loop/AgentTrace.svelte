<!--
  AgentTrace: five recorded runs of the lesson's agent, played phase by phase.
  Top left, the loop: the model writes, your code runs the tool, the result
  comes back. Under it, the current step as text: what the model wrote, what
  the parser made of it, what was appended. On the right, the transcript, which
  is everything the agent remembers and what the next step reads.
  Everything comes from runs.json, which export.py builds from real runs of
  Qwen3-1.7B (record.py).

  Time: the scene has one slot per phase (see trace.ts). At rest on slot k,
  phases 0..k have happened; while the scene plays through slot k, phase k+1
  comes in. The last slot brings the verdict.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    Readout,
    Legend,
    Timeline,
    FlowDiagram,
    LineChart,
    captureTarget,
    type FlowEdge,
    type FlowMessage,
    type FlowNode,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtAuto } from '@core/format';
  import {
    LESSON,
    PHASE_NAMES,
    SHORT_TITLES,
    VERDICT_WORDS,
    buildPhases,
    captionFor,
    formatAction,
    isError,
    oneLine,
    rawParts,
    repeats,
    sceneAt,
    stepView,
    tokensReadSoFar,
    type Run,
    type RunsFile,
  } from './trace';

  const ID = 'agent-trace';
  const START = 'bells';
  /** The run that is filmed: short, and it has every kind of phase. */
  const FILMED = 'helmet_price';
  const PHASE_SECONDS = 1;
  const LEAVE = 0.08;
  const TRAVEL = 0.6;

  const NODES: FlowNode[] = [
    { id: 'you', label: 'you', kind: 'token', shape: 'actor', x: 0, y: 0, cx: 0, cy: 0 },
    {
      id: 'model',
      label: 'model',
      sub: 'writes the next step',
      kind: 'prob',
      x: 1.25,
      y: 0,
      cx: 0,
      cy: 1,
    },
    {
      id: 'code',
      label: 'your code',
      sub: 'runs the tool',
      kind: 'tool',
      x: 3,
      y: 0,
      cx: 0,
      cy: 2.1,
    },
  ];
  const EDGES: FlowEdge[] = [
    { from: 'you', to: 'model' },
    { from: 'model', to: 'you' },
    { from: 'model', to: 'code', curve: 0.16, label: 'act' },
    { from: 'code', to: 'model', curve: 0.16, label: 'observe' },
    { from: 'model', to: 'model' },
  ];

  let file = $state<RunsFile | null>(null);
  let failed = $state('');
  let chosen = $state(START);
  let picked = $state<number | null>(null);
  let list = $state<HTMLElement | null>(null);
  let tl = $state.raw<Timeline | null>(null);
  /** The transcript is taller than its window, so it says that it scrolls. */
  let scrolls = $state(false);

  /** A scene for one run. It opens on its last frame: the whole run and its verdict. */
  function timelineFor(run: Run, atEnd: boolean): Timeline {
    const phases = buildPhases(run);
    const timeline = new Timeline({
      duration: phases.length * PHASE_SECONDS,
      steps: phases.map((phase) => PHASE_NAMES[phase.kind]),
    });
    if (atEnd) timeline.seek(timeline.duration);
    return timeline;
  }

  function choose(id: string, atEnd = true) {
    const next = file?.runs.find((r) => r.id === id);
    if (!next) return;
    tl?.destroy();
    chosen = id;
    picked = null;
    tl = timelineFor(next, atEnd);
  }

  onMount(() => {
    const filming = captureTarget() === ID;
    loadData<RunsFile>(LESSON, 'runs')
      .then((data) => {
        file = data;
        choose(filming ? FILMED : START, !filming);
      })
      .catch((error: Error) => (failed = error.message));
  });

  const run = $derived(file?.runs.find((r) => r.id === chosen) ?? null);
  const phases = $derived(run ? buildPhases(run) : []);
  const options = $derived(
    (file?.runs ?? []).map((r) => ({ value: r.id, label: SHORT_TITLES[r.id] ?? r.title })),
  );
  const toolNames = $derived((file?.tools ?? []).map((tool) => tool.name));

  const scene = $derived(sceneAt(tl ? tl.t : Infinity, PHASE_SECONDS, Math.max(1, phases.length)));
  const phaseIndex = $derived(Math.min(scene.shown, phases.length - 1));
  const phase = $derived(phases[phaseIndex]);
  // The step whose text is printed on the left: the one the scene is at, or the one you clicked.
  const stepIndex = $derived(picked ?? phase?.step ?? 0);
  const step = $derived(run?.steps[stepIndex]);

  // Where the transcript scrolls, keep the step on show inside it, below the pinned task.
  $effect(() => {
    const at = scene.done && picked === null ? Infinity : stepIndex;
    scrolls = !!list && list.scrollHeight > list.clientHeight + 1;
    if (!list || !scrolls) return;
    const entry = list.querySelectorAll<HTMLElement>('.is-step')[at];
    const task = list.querySelector<HTMLElement>('.is-task')?.offsetHeight ?? 0;
    list.scrollTop = entry
      ? entry.getBoundingClientRect().top -
        list.getBoundingClientRect().top +
        list.scrollTop -
        task -
        8
      : list.scrollHeight;
  });
  const view = $derived(
    picked !== null || scene.done || !run
      ? { wrote: 1, acted: 1, observed: 1 }
      : stepView(phases, stepIndex, scene),
  );
  /** Reserves the height of the longest reply, so no line of any step is ever cut off. */
  const longestReply = $derived(
    (run?.steps ?? []).reduce((best, s) => (s.raw.length > best.length ? s.raw : best), ''),
  );
  const loops = $derived(run ? repeats(run) : []);

  // Moving the scene lets go of a clicked step, so the left side follows the scene again.
  $effect(() => {
    void scene.shown;
    untrack(() => (picked = null));
  });

  // Every phase's message along the loop, timed inside its slot.
  const messages = $derived<FlowMessage[]>(
    run
      ? phases.flatMap((p, k): FlowMessage[] => {
          if (k === 0 || p.kind === 'limit') return [];
          const at = (k - 1 + LEAVE) * PHASE_SECONDS;
          const duration = TRAVEL * PHASE_SECONDS;
          const s = run.steps[p.step];
          if (p.kind === 'think')
            return [{ edge: ['model', 'model'], at, duration, label: 'writes', kind: 'prob' }];
          if (p.kind === 'act')
            return [
              { edge: ['model', 'code'], at, duration, label: s.action ?? 'text', kind: 'tool' },
            ];
          if (p.kind === 'observe')
            return [{ edge: ['code', 'model'], at, duration, label: 'observation', kind: 'tool' }];
          return [{ edge: ['model', 'you'], at, duration, label: 'final answer', kind: 'prob' }];
        })
      : [],
  );
  const working = $derived.by(() => {
    if (!phase || scene.done) return [];
    const arrived = scene.progress >= LEAVE + TRAVEL;
    switch (phase.kind) {
      case 'task':
      case 'think':
        return ['model'];
      case 'act':
        return [arrived ? 'code' : 'model'];
      case 'observe':
        return [arrived ? 'model' : 'code'];
      case 'answer':
        return [arrived ? 'you' : 'model'];
      default:
        return [];
    }
  });

  const tokenSeries = $derived(
    run
      ? [
          {
            name: 'tokens read',
            kind: 'token' as const,
            points: run.steps.map((s, i) => [i + 1, s.inputTokens] as [number, number]),
          },
        ]
      : [],
  );
  const stepsBegun = $derived(
    run ? run.steps.filter((_, i) => stepView(phases, i, scene).wrote > 0).length : 0,
  );

  function stepState(i: number) {
    return stepView(phases, i, scene);
  }

  function reset() {
    choose(START);
  }
</script>

<Piece
  id={ID}
  title="An agent at work, one step at a time"
  data="real"
  prompt="Pick “March revenue” and find the step where a sensible-looking run goes wrong."
  source="lessons/m08_agents/l01_agent_loop/record.py"
  grid={false}
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !tl || !run || !step || !file}
    <p class="status">Loading the recorded runs…</p>
  {:else}
    <div class="runs">
      <Segmented label="Recorded run" value={chosen} {options} onchange={(id) => choose(id)} />
    </div>
    {#key tl}
      <Scene timeline={tl} speeds>
        {#snippet children()}
          <div class="stage">
            <div class="loop">
              <FlowDiagram
                label="The agent loop: you give the model a task, the model writes an action, your code runs the tool and returns an observation, until the model writes a final answer"
                nodes={NODES}
                edges={EDGES}
                {messages}
                t={scene.done ? -1 : (tl?.t ?? 0)}
                active={working}
                compactBelow={400}
              />
            </div>

            <section class="now" aria-label="The current step as text">
              <h4 class="now-title">
                Step {stepIndex + 1} of {run.steps.length}{picked !== null ? ' (picked)' : ''}
                <span class="now-meta">read {fmtAuto(step.inputTokens)} tokens to write this</span>
              </h4>

              <div class="pane is-think" class:is-live={!scene.done && phase.kind === 'think'}>
                <p class="pane-title">
                  <span class="swatch" aria-hidden="true"></span>
                  Think: the model writes
                  <span class="pane-meta">{step.outputTokens} tokens</span>
                </p>
                <!-- prettier-ignore -->
                <div class="text raw"><div class="sizer" aria-hidden="true">{longestReply}</div><div>{#each rawParts(step.raw, view.wrote) as part, n (n)}<span class:is-marker={part.marker}>{part.text}</span>{/each}</div></div>
              </div>

              <div
                class="pane is-act"
                class:is-live={!scene.done && phase.kind === 'act'}
                class:is-waiting={step.finalAnswer === null ? view.acted === 0 : view.wrote < 1}
              >
                <p class="pane-title">
                  <span class="swatch" aria-hidden="true"></span>
                  {#if step.finalAnswer !== null}
                    Your code finds “Final Answer:” and stops
                  {:else}
                    Act: your code parses the text and runs
                  {/if}
                </p>
                <div class="text">
                  {#if step.finalAnswer !== null}
                    return "{step.finalAnswer}"
                  {:else}
                    {formatAction(step)}
                    {#if step.action && !toolNames.includes(step.action)}
                      <span class="flag">no tool has this name</span>
                    {/if}
                  {/if}
                </div>
              </div>

              <div
                class="pane is-observe"
                class:is-live={!scene.done && phase.kind === 'observe'}
                class:is-waiting={view.observed === 0}
              >
                <p class="pane-title">
                  <span class="swatch" aria-hidden="true"></span>
                  {#if step.finalAnswer !== null}
                    Nothing is appended: the loop is over
                  {:else}
                    Observe: appended to the transcript
                    {#if isError(step)}<span class="flag">error</span>{/if}
                  {/if}
                </p>
                <!-- prettier-ignore -->
                <div class="text obs">{step.observation === null ? '' : `Observation: ${step.observation}`}</div>
              </div>
            </section>

            <ol
              class="transcript"
              bind:this={list}
              aria-label="The transcript: everything the agent has read and written"
            >
              <li class="entry is-task">
                <p class="entry-head">
                  <span class="swatch" aria-hidden="true"></span>
                  task
                  <span class="entry-meta">
                    + the system prompt with {file?.tools.length} tools
                  </span>
                  {#if scrolls}
                    <span class="scroll-cue">{run.steps.length} steps, scroll to read</span>
                  {/if}
                </p>
                <p class="entry-body">{run.task}</p>
              </li>
              {#each run.steps as s, i (i)}
                {@const v = stepState(i)}
                <li
                  class="entry is-step"
                  class:is-hidden={v.wrote === 0}
                  class:is-current={!scene.done && phase.step === i && scene.shown > 0}
                  class:is-picked={picked === i}
                >
                  <button
                    type="button"
                    class="pick"
                    aria-pressed={picked === i}
                    tabindex={v.wrote === 0 ? -1 : 0}
                    onclick={() => {
                      tl?.pause();
                      picked = picked === i ? null : i;
                    }}
                  >
                    <span class="entry-head">
                      <span class="step-name">step {i + 1}</span>
                      {#if loops.includes(i)}<span class="flag">same as step {i}</span>{/if}
                      <span class="entry-meta">{fmtAuto(s.inputTokens)} tokens read</span>
                      <span class="open" aria-hidden="true">{picked === i ? '−' : '+'}</span>
                    </span>
                    <span class="row is-think" class:is-pending={v.wrote < 1}>
                      <span class="swatch" aria-hidden="true"></span>
                      <span class="row-text clamp">{s.thought || '(no thought found)'}</span>
                    </span>
                    {#if s.finalAnswer !== null}
                      <span class="row is-think" class:is-pending={v.wrote < 1}>
                        <span class="swatch" aria-hidden="true"></span>
                        <span class="row-text"><strong>Final answer:</strong> {s.finalAnswer}</span>
                      </span>
                    {:else}
                      <span class="row is-tool" class:is-pending={v.acted === 0}>
                        <span class="swatch" aria-hidden="true"></span>
                        <span class="row-text is-code">{formatAction(s)}</span>
                      </span>
                      <span class="row is-tool is-result" class:is-pending={v.observed < 1}>
                        <span class="swatch" aria-hidden="true"></span>
                        <span class="row-text is-code clamp">{oneLine(s.observation ?? '')}</span>
                      </span>
                    {/if}
                  </button>
                </li>
              {/each}
              <li class={`verdict is-${run.verdict}`} class:is-hidden={!scene.done}>
                <p class="verdict-head">
                  <span class="swatch" aria-hidden="true"></span>
                  <strong>{VERDICT_WORDS[run.verdict]}</strong>
                  {#if run.outcome === 'step_limit'}
                    stopped by the step limit after {run.steps.length} steps
                  {:else}
                    the right answer is {run.expected}
                  {/if}
                </p>
                {#if run.verdict === 'wrong'}
                  <details class="verdict-note">
                    <summary>Found the step? Show what went wrong</summary>
                    {run.note}
                  </details>
                {:else}
                  <p class="verdict-note">{run.note}</p>
                {/if}
              </li>
            </ol>

            <div class="chart">
              <p class="chart-title">Tokens the model reads at each step</p>
              <LineChart
                label={`Tokens read at each of the ${run.steps.length} steps of this run, from ${run.steps[0].inputTokens} to ${run.steps[run.steps.length - 1].inputTokens}`}
                series={tokenSeries}
                xLabel="step"
                xDomain={[0.8, Math.max(2, run.steps.length) + 0.2]}
                yDomain={[0, 1200]}
                xFormat={(x) => fmt(x, 0)}
                height={150}
                cursor={stepsBegun > 0 ? (picked ?? stepsBegun - 1) + 1 : null}
                dimAfterCursor
                showPoints
                legend="none"
              />
            </div>
          </div>
        {/snippet}
        {#snippet caption()}
          <p class="caption-text">
            {#if picked !== null}
              You picked step {picked + 1}. The three boxes show the text the model wrote, what your
              code made of it, and what went back into the transcript.
            {:else if scene.done}
              {#if run.outcome === 'step_limit'}
                The model wrote no valid final answer in {run.steps.length} steps, so the limit ended
                the run. Nothing else in the loop guarantees that a run ends.
              {:else}
                One task took {run.steps.length} model calls, which read
                {fmtAuto(tokensReadSoFar(run, run.steps.length - 1))} tokens in total, because every call
                reads the whole transcript again.
              {/if}
            {:else}
              {captionFor(run, phases, phaseIndex)}
            {/if}
          </p>
        {/snippet}
        {#snippet position()}
          <span class="where">
            {#if scene.done}
              done
            {:else if phase.kind === 'task'}
              task
            {:else}
              step {phase.step + 1}/{run.steps.length} {PHASE_NAMES[phase.kind].toLowerCase()}
            {/if}
          </span>
        {/snippet}
      </Scene>
    {/key}
  {/if}

  {#snippet readout()}
    {#if run && step}
      <Readout label="step" value={`${stepIndex + 1} of ${run.steps.length}`} />
      <Readout
        label="tokens read"
        value={fmtAuto(step.inputTokens)}
        kind="token"
        hint="this step"
      />
      <Readout
        label="tokens read"
        value={fmtAuto(tokensReadSoFar(run, picked ?? Math.max(0, stepsBegun - 1)))}
        kind="token"
        hint="so far"
      />
      <Readout
        label="outcome"
        value={scene.done ? VERDICT_WORDS[run.verdict] : 'running'}
        kind={scene.done ? (run.verdict === 'correct' ? 'prob' : 'grad') : undefined}
      />
      <Legend
        items={[
          { kind: 'token', label: 'text you give' },
          { kind: 'prob', label: 'text the model writes' },
          { kind: 'tool', label: 'tool calls and results' },
        ]}
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-7) 0;
    color: var(--text-2);
    text-align: center;
  }

  .runs {
    margin-bottom: var(--sp-4);
  }
  .stage {
    display: grid;
    grid-template-columns: minmax(0, 5fr) minmax(0, 6fr);
    grid-template-areas:
      'loop transcript'
      'now transcript'
      'chart transcript';
    grid-template-rows: auto auto 1fr;
    gap: var(--sp-4) var(--sp-5);
    align-items: start;
  }
  .loop {
    grid-area: loop;
    min-width: 0;
  }
  .now {
    grid-area: now;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
  }
  .transcript {
    grid-area: transcript;
  }
  .chart {
    grid-area: chart;
    min-width: 0;
  }

  .swatch {
    flex: none;
    width: 0.6rem;
    height: 0.6rem;
    border-radius: 2px;
    background: var(--k, var(--c-neutral));
  }
  .flag {
    padding: 0 0.4em;
    border: 1px solid var(--c-grad);
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text);
    white-space: nowrap;
  }

  /* ── The current step as text ────────────────────────────── */
  .now-title {
    margin: 0;
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 0 0.8em;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  .now-meta {
    font-size: var(--fs-00);
    font-weight: 400;
    color: var(--text-2);
  }
  .pane {
    border: 1px solid var(--line);
    border-left: 3px solid var(--k);
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
    padding: var(--sp-2) var(--sp-3);
    --k: var(--c-prob);
  }
  .pane.is-act,
  .pane.is-observe {
    --k: var(--c-tool);
  }
  .pane.is-live {
    border-color: var(--line-strong);
    border-left-color: var(--k);
    background: var(--surface-raised);
  }
  .pane.is-waiting .text {
    visibility: hidden;
  }
  .pane.is-waiting {
    border-left-color: var(--line);
  }
  .pane-title {
    margin: 0 0 2px;
    display: flex;
    align-items: center;
    gap: 0.5em;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .pane-meta {
    flex: none;
    margin-left: auto;
    color: var(--text-2);
  }
  .text {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  /* Reserved heights, so the piece does not change size from one step to the next. */
  .text.raw {
    display: grid;
  }
  .text.raw > div {
    grid-area: 1 / 1;
    min-width: 0;
  }
  .sizer {
    visibility: hidden;
  }
  .text.obs {
    height: 4.5em;
    overflow-y: auto;
  }
  .is-marker {
    font-weight: 700;
    background: color-mix(in oklab, var(--c-prob) 22%, transparent);
    border-radius: 2px;
  }

  /* ── The transcript ──────────────────────────────────────── */
  .transcript {
    list-style: none;
    margin: 0;
    padding: 0;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    /* A long run scrolls inside this window, which follows the step being played. */
    max-height: 48rem;
    overflow-y: auto;
  }
  .entry {
    min-width: 0;
  }
  .entry.is-task,
  .pick {
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    padding: var(--sp-2) var(--sp-3);
  }
  .entry.is-task {
    position: sticky;
    top: 0;
    z-index: 1;
    border-left: 3px solid var(--c-token);
    --k: var(--c-token);
  }
  .pick {
    display: flex;
    flex-direction: column;
    gap: 3px;
    width: 100%;
    text-align: left;
    font: inherit;
    color: inherit;
    cursor: pointer;
  }
  .pick:hover {
    border-color: var(--line-strong);
  }
  .pick:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .is-current .pick,
  .is-picked .pick {
    border-color: var(--text-2);
  }
  .entry-head {
    margin: 0;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.3em 0.6em;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .step-name {
    font-weight: 600;
    color: var(--text);
  }
  .is-step .entry-meta {
    margin-left: auto;
  }
  .entry-meta {
    color: var(--text-2);
  }
  .scroll-cue {
    margin-left: auto;
    color: var(--text);
  }
  .entry-body {
    margin: 2px 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.4;
    color: var(--text);
  }
  .open {
    width: 1.1em;
    text-align: center;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    color: var(--text);
  }
  .row {
    display: flex;
    align-items: baseline;
    gap: 0.5em;
    min-width: 0;
    --k: var(--c-prob);
  }
  .row .swatch {
    position: relative;
    top: 0.05em;
  }
  .row.is-tool {
    --k: var(--c-tool);
  }
  /* A result is drawn hollow: same kind as the call, coming the other way. */
  .row.is-result .swatch {
    background: transparent;
    box-shadow: inset 0 0 0 2px var(--k);
  }
  .row.is-pending {
    visibility: hidden;
  }
  .row-text {
    min-width: 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.4;
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .row-text.is-code {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
  }
  .clamp {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    overflow: hidden;
  }
  .is-picked .clamp {
    display: block;
  }
  .is-hidden {
    visibility: hidden;
  }

  .verdict {
    margin-top: var(--sp-1);
    padding: var(--sp-2) var(--sp-3);
    border-top: 2px solid var(--k);
    background: var(--surface);
    --k: var(--c-grad);
  }
  .verdict.is-correct {
    --k: var(--c-prob);
  }
  .verdict-head {
    margin: 0;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.3em 0.6em;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .verdict-head strong {
    color: var(--text);
  }
  .verdict-note {
    margin: var(--sp-1) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text);
  }

  .chart-title {
    margin: 0 0 var(--sp-1);
    font-size: var(--fs-00);
    color: var(--text-2);
  }

  /* The film is 720 px tall: leave room for the caption. */
  :global(html.is-capture) .chart {
    display: none;
  }

  :global(html.is-capture) .runs {
    display: none;
  }
  :global(html.is-capture) .transcript {
    max-height: none;
  }
  :global(html.is-capture #piece-agent-trace .caption) {
    max-width: none;
  }
  .caption-text {
    margin: 0;
  }
  .where {
    white-space: nowrap;
  }

  /* One column. The loop and the current step come last, right above the play button that moves
     them. Nothing jumps while the scene plays. */
  @media (max-width: 52rem) {
    .stage {
      grid-template-columns: minmax(0, 1fr);
      grid-template-areas: 'transcript' 'loop' 'now';
      grid-template-rows: none;
    }
    /* Every step card prints the same number, so the phone does without the chart. */
    .chart {
      display: none;
    }
    .is-result .clamp {
      display: block;
    }
    /* A smaller window on a phone, so the play button stays within reach of what it moves. */
    .transcript {
      max-height: 26rem;
      border-bottom: 1px solid var(--line-strong);
    }
  }
</style>
