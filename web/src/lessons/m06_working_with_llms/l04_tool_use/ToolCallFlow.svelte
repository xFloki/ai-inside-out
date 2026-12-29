<!--
  ToolCallFlow: seven recorded conversations between you, a model and your code.
  On the left, the messages in the order they were sent. On the right, the same
  moment as raw text: the prompt the model read and the characters it wrote.
  Everything comes from flows.json, which export.py builds from real runs of
  Qwen3-1.7B (record.py).

  Time: the scene has one step per message. At rest on step k, messages 0..k
  have arrived; while the scene plays through step k, message k+1 travels.
  The last step ends with a line that sums up the loop.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Segmented, Readout, Legend, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount } from '@core/format';
  import {
    LESSON,
    SHORT_TITLES,
    STEP_NAMES,
    batchIndex,
    captionFor,
    formatCall,
    formatResult,
    modelCallAt,
    splitBlocks,
    splitPrompt,
    type FlowStep,
    type FlowsFile,
    type Party,
    type Scenario,
  } from './flow';

  const ID = 'tool-call-flow';
  const START = 'single_call';
  const STEP_SECONDS = 2;
  const LANES: { id: Party; label: string; sub: string }[] = [
    { id: 'user', label: 'You', sub: 'ask the question' },
    { id: 'model', label: 'The model', sub: 'reads text, writes text' },
    { id: 'tools', label: 'Your code', sub: 'runs the tools' },
  ];
  const COLUMN: Record<Party, number> = { user: 1, model: 2, tools: 3 };

  let file = $state<FlowsFile | null>(null);
  let failed = $state('');
  let chosen = $state(START);
  let tl = $state.raw<Timeline | null>(null);

  /** A scene for one conversation, opened on its last frame: the whole exchange. */
  function timelineFor(scenario: Scenario): Timeline {
    const timeline = new Timeline({
      duration: scenario.steps.length * STEP_SECONDS,
      steps: scenario.steps.map((step) => STEP_NAMES[step.kind]),
    });
    timeline.seek(timeline.duration);
    return timeline;
  }

  function choose(id: string) {
    const scenario = file?.scenarios.find((s) => s.id === id);
    if (!scenario) return;
    tl?.destroy();
    chosen = id;
    tl = timelineFor(scenario);
  }

  onMount(() => {
    loadData<FlowsFile>(LESSON, 'flows')
      .then((data) => {
        file = data;
        choose(START);
      })
      .catch((error: Error) => (failed = error.message));
  });

  const scenario = $derived(file?.scenarios.find((s) => s.id === chosen) ?? null);
  const steps = $derived(scenario?.steps ?? []);
  const options = $derived(
    (file?.scenarios ?? []).map((s) => ({ value: s.id, label: SHORT_TITLES[s.id] ?? s.title })),
  );

  // Index of the newest thing on screen: a message, or steps.length for the closing line.
  const shown = $derived(
    tl ? Math.min(steps.length, Math.ceil(tl.t / STEP_SECONDS - 1e-9)) : steps.length,
  );
  // How far the newest message has traveled, 0..1. It arrives a little before its step ends.
  const travel = $derived(
    tl && shown > 0
      ? Math.min(1, Math.max(0, ((tl.t - (shown - 1) * STEP_SECONDS) / STEP_SECONDS) * 1.5))
      : 1,
  );
  const done = $derived(shown >= steps.length);
  const current = $derived(Math.min(shown, steps.length - 1));
  const step = $derived<FlowStep | undefined>(steps[current]);

  const at = $derived(steps.length ? modelCallAt(steps, current) : { call: 0, wrote: false });
  const call = $derived(scenario?.llmCalls[at.call]);
  const segments = $derived(call ? splitPrompt(call.prompt) : []);
  const nth = $derived(steps.length ? batchIndex(steps, current) : 0);
  // The message on screen that is new in the prompt: the question, or a tool result.
  const newInPrompt = $derived(!at.wrote && step ? step.kind : null);

  const totals = $derived.by(() => {
    const calls = scenario?.llmCalls ?? [];
    return {
      calls: calls.length,
      read: calls.reduce((sum, c) => sum + c.inputTokens, 0),
      written: calls.reduce((sum, c) => sum + c.outputTokens, 0),
      seconds: calls.reduce((sum, c) => sum + c.seconds, 0),
    };
  });

  function body(s: FlowStep): string {
    if (s.kind === 'call') return formatCall(s);
    if (s.kind === 'result') return formatResult(s);
    return s.text ?? '';
  }

  function progressOf(index: number): number {
    if (index < shown) return 1;
    return index === shown ? travel : 0;
  }

  /** A prompt segment cut around its tool results. Trailing blank lines are dropped. */
  const promptParts = (text: string) => splitBlocks(text.replace(/\s+$/, ''), 'tool_response');
</script>

<Piece
  id={ID}
  title="A tool call, message by message"
  data="real"
  prompt="Press play to replay the conversation one message at a time. Then pick “Tool fails” and read what goes back to the model."
  source="lessons/m06_working_with_llms/l04_tool_use/record.py"
  onreset={() => choose(START)}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !tl || !scenario}
    <p class="status">Loading the recorded conversations…</p>
  {:else}
    {#key tl}
      <Scene timeline={tl}>
        {#snippet children()}
          <p class="lede"><strong>{scenario.title}.</strong> {scenario.takeaway}</p>
          <div class="stage">
            <div class="lanes">
              <div class="heads" aria-hidden="true">
                {#each LANES as lane (lane.id)}
                  <div class="head">
                    <span class="head-label">{lane.label}</span>
                    <span class="head-sub">{lane.sub}</span>
                  </div>
                {/each}
              </div>
              <ol class="messages" aria-label="The messages of this conversation, in order">
                {#each steps as s, i (i)}
                  {@const toLeft = COLUMN[s.to] < COLUMN[s.from]}
                  <li
                    class={`message is-${s.kind}`}
                    class:is-hidden={i > shown}
                    class:is-current={i === current && !done}
                    style:grid-column={`${Math.min(COLUMN[s.from], COLUMN[s.to])} / span 2`}
                  >
                    <div class="wire" class:is-left={toLeft} style:--p={progressOf(i)}>
                      <span class="wire-fill"></span>
                      <span class="wire-tip"></span>
                    </div>
                    <div class="card">
                      <p class="card-head">
                        <span class="swatch" aria-hidden="true"></span>
                        <span class="sr-only">
                          {s.from === 'user'
                            ? 'You'
                            : s.from === 'model'
                              ? 'The model'
                              : 'Your code'}
                          to
                          {s.to === 'user' ? 'you' : s.to === 'model' ? 'the model' : 'your code'}:
                        </span>
                        {STEP_NAMES[s.kind].toLowerCase()}
                        {#if s.id}<span class="call-id">{s.id}</span>{/if}
                        {#if s.isError}<span class="error">error</span>{/if}
                      </p>
                      <p class="card-body" class:is-code={s.kind === 'call' || s.kind === 'result'}>
                        {body(s)}
                      </p>
                    </div>
                  </li>
                {/each}
                <li class="summary" class:is-hidden={!done}>
                  Loop finished: {totals.calls} model {totals.calls === 1 ? 'call' : 'calls'},
                  {fmtCount(totals.read)} tokens read, {fmtCount(totals.written)} written,
                  {fmt(totals.seconds, 1)} s on {file?.hardware}.
                </li>
              </ol>
            </div>

            {#if call}
              <section class="raw" aria-label="The same moment as raw text">
                <h4 class="raw-title">
                  Model call {at.call + 1} of {scenario.llmCalls.length}, as raw text
                </h4>

                <div class="pane is-read">
                  <p class="pane-title">
                    <span class="swatch" aria-hidden="true"></span>
                    The model reads <span class="markers">(role markers not shown)</span>
                    <span class="pane-meta">{fmtCount(call.inputTokens)} tokens</span>
                  </p>
                  {#each segments as segment, i (i)}
                    {@const last = i === segments.length - 1}
                    {@const fresh = newInPrompt !== null && i === segments.length - 2}
                    {#if segment.role === 'system'}
                      <details class="segment">
                        <summary>
                          <span class="role">system</span>
                          your instructions and the {file?.tools.length} tool descriptions, as text ({segment.text.length.toLocaleString(
                            'en-US',
                          )} characters)
                        </summary>
                        <!-- prettier-ignore -->
                        <div class="text">{segment.text}</div>
                      </details>
                    {:else}
                      <div class="segment" class:is-fresh={fresh && newInPrompt === 'question'}>
                        <span class="role">
                          {segment.role}{#if last}<span class="role-note">
                              the model continues from here
                            </span>{/if}
                        </span>
                        <!-- prettier-ignore -->
                        <div class="text">{#each promptParts(segment.text) as part, n (n)}<span class:is-mark={fresh && newInPrompt === 'result' && part.block === nth}>{part.text}</span>{/each}</div>
                      </div>
                    {/if}
                  {/each}
                </div>

                <div class="pane is-write">
                  <p class="pane-title">
                    <span class="swatch" aria-hidden="true"></span>
                    The model writes
                    {#if at.wrote}
                      <span class="pane-meta">
                        {fmtCount(call.outputTokens)} tokens in {fmt(call.seconds, 1)} s
                      </span>
                    {/if}
                  </p>
                  {#if at.wrote}
                    {@const parts = splitBlocks(call.output, 'tool_call')}
                    <!-- prettier-ignore -->
                    <div class="text output">{#each parts as part, n (n)}<span class:is-mark={step?.kind === 'call' ? part.block === nth : parts.length === 1}>{part.text}</span>{/each}</div>
                    <p class="note">
                      {#if step?.kind === 'call'}
                        Your code finds the <span class="tag">&lt;tool_call&gt;</span> tags in this text
                        and parses the JSON between them. That is the whole "call".
                      {:else}
                        No <span class="tag">&lt;tool_call&gt;</span> tag in this text, so it is the answer.
                      {/if}
                    </p>
                  {:else}
                    <p class="note is-pending">
                      Nothing yet. The model is about to read the prompt above.
                    </p>
                  {/if}
                </div>
              </section>
            {/if}
          </div>
        {/snippet}
        {#snippet caption()}
          <p class="caption-text">
            {#if done}
              {#if totals.calls > 1}
                The last reply had no tool call, so the loop stops. One question took {totals.calls}
                model calls, and the second one read the whole conversation again.
              {:else}
                One model call and no tool: the loop ran once and stopped.
              {/if}
            {:else}
              {captionFor(steps, current)}
            {/if}
          </p>
        {/snippet}
        {#snippet position()}
          <span class="where">
            {#if done}
              done
            {:else}
              {current + 1}/{steps.length} {STEP_NAMES[steps[current].kind].toLowerCase()}
            {/if}
          </span>
        {/snippet}
      </Scene>
    {/key}
  {/if}

  {#snippet readout()}
    {#if call && scenario}
      <Readout label="model call" value={`${at.call + 1} of ${scenario.llmCalls.length}`} />
      <Readout label="tokens read" value={fmtCount(call.inputTokens)} kind="token" />
      <Readout
        label="tokens written"
        value={at.wrote ? fmtCount(call.outputTokens) : '…'}
        kind="prob"
      />
      <Readout label="stop reason" value={at.wrote ? call.stopReason : '…'} />
      <Legend
        items={[
          { kind: 'token', label: 'text you send' },
          { kind: 'prob', label: 'text the model writes' },
          { kind: 'tool', label: 'tool calls and results' },
        ]}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented label="Conversation" value={chosen} {options} onchange={choose} />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-7) 0;
    color: var(--text-2);
    text-align: center;
  }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
  .lede {
    margin: 0 0 var(--sp-4);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text-2);
  }
  .lede strong {
    color: var(--text);
    font-weight: 600;
  }

  .stage {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 21rem), 1fr));
    gap: var(--sp-5);
    align-items: start;
  }

  /* ── The three lanes ─────────────────────────────────────── */
  .lanes {
    position: relative;
    min-width: 0;
  }
  .heads {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    margin-bottom: var(--sp-2);
  }
  .head {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    gap: 2px;
    padding: 0 var(--sp-1);
  }
  .head-label {
    padding: 0.2rem 0.6rem;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    background: var(--surface);
    color: var(--text);
    font-weight: 600;
    white-space: nowrap;
  }
  .head-sub {
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .messages {
    position: relative;
    list-style: none;
    margin: 0;
    padding: var(--sp-2) 0 0;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    row-gap: var(--sp-3);
    /* The lifelines: one dashed rule down the middle of each lane. */
    background-image:
      linear-gradient(var(--line) 60%, transparent 0),
      linear-gradient(var(--line) 60%, transparent 0),
      linear-gradient(var(--line) 60%, transparent 0);
    background-size: 1px 8px;
    background-repeat: repeat-y;
    background-position:
      16.667% 0,
      50% 0,
      83.333% 0;
  }
  .message {
    min-width: 0;
    --k: var(--c-neutral);
  }
  .message.is-question {
    --k: var(--c-token);
  }
  .message.is-call,
  .message.is-result {
    --k: var(--c-tool);
  }
  .message.is-answer {
    --k: var(--c-prob);
  }
  .is-hidden {
    visibility: hidden;
  }

  /* The arrow from the sender's lifeline to the receiver's. */
  .wire {
    position: relative;
    height: 12px;
    margin: 0 25%;
  }
  .wire::before {
    content: '';
    position: absolute;
    left: 0;
    right: 0;
    top: 5px;
    height: 2px;
    background: var(--line);
  }
  .wire-fill {
    position: absolute;
    top: 5px;
    left: 0;
    height: 2px;
    width: calc(var(--p) * 100%);
    background: var(--k);
  }
  .wire-tip {
    position: absolute;
    top: 1px;
    left: calc(var(--p) * 100%);
    width: 0;
    height: 0;
    margin-left: -8px;
    border-top: 5px solid transparent;
    border-bottom: 5px solid transparent;
    border-left: 8px solid var(--k);
  }
  .wire.is-left .wire-fill {
    left: auto;
    right: 0;
  }
  .wire.is-left .wire-tip {
    left: auto;
    right: calc(var(--p) * 100%);
    margin-left: 0;
    margin-right: -8px;
    border-left: 0;
    border-right: 8px solid var(--k);
  }

  .card {
    margin: 2px var(--sp-1) 0;
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-left: 3px solid var(--k);
    border-radius: var(--r-chip);
    background: var(--surface-raised);
  }
  .is-current .card {
    border-color: var(--line-strong);
    border-left-color: var(--k);
  }
  .card-head {
    margin: 0 0 2px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5em;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .swatch {
    flex: none;
    width: 0.6rem;
    height: 0.6rem;
    border-radius: 2px;
    background: var(--k);
  }
  .call-id {
    color: var(--text-2);
  }
  .error {
    padding: 0 0.4em;
    border: 1px solid var(--c-grad);
    border-radius: var(--r-chip);
    color: var(--text);
  }
  .card-body {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.4;
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .card-body.is-code {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.45;
  }
  .summary {
    grid-column: 1 / -1;
    margin: var(--sp-1) var(--sp-1) 0;
    padding: var(--sp-2) var(--sp-3);
    border-top: 1px solid var(--line-strong);
    background: var(--surface);
    color: var(--text-2);
    font-size: var(--fs-00);
    line-height: 1.5;
  }

  .markers {
    color: var(--text-2);
    font-weight: 400;
  }

  /* ── The raw text ────────────────────────────────────────── */
  .raw {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
  }
  .raw-title {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  .pane {
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
    padding: var(--sp-2) var(--sp-3) var(--sp-3);
    --k: var(--c-token);
  }
  .pane.is-write {
    --k: var(--c-prob);
  }
  .pane-title {
    margin: 0 0 var(--sp-2);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5em;
    font-size: var(--fs-00);
    color: var(--text);
  }
  .pane-meta {
    margin-left: auto;
    color: var(--text-2);
  }
  .segment {
    margin-top: var(--sp-2);
    padding-left: var(--sp-2);
    border-left: 2px solid var(--line);
  }
  .segment.is-fresh {
    border-left-color: var(--c-token);
  }
  .segment.is-fresh .text {
    background: color-mix(in oklab, var(--c-token) 16%, transparent);
  }
  .role {
    display: block;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .role-note {
    margin-left: 0.6em;
    font-family: var(--font-body);
  }
  summary {
    cursor: pointer;
    font-size: var(--fs-00);
    color: var(--text-2);
    line-height: 1.5;
  }
  summary .role {
    display: inline;
    margin-right: 0.5em;
  }
  summary:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .text {
    margin: 2px 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    border-radius: 2px;
  }
  details .text {
    max-height: 16rem;
    overflow-y: auto;
    color: var(--text-2);
  }
  .is-mark {
    background: color-mix(in oklab, var(--c-tool) 26%, transparent);
    border-radius: 2px;
    padding: 1px 0;
    -webkit-box-decoration-break: clone;
    box-decoration-break: clone;
  }
  .output .is-mark {
    background: color-mix(in oklab, var(--c-prob) 20%, transparent);
  }
  .note {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.45;
    color: var(--text-2);
  }
  .note .tag {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text);
  }
  .note.is-pending {
    margin-top: 0;
    color: var(--text-2);
  }

  .caption-text {
    margin: 0;
  }
  .where {
    white-space: nowrap;
  }

  /* Stacked layout: the raw text first, in boxes of a fixed height, then the messages, so the
     arrows that play moves are right above the play button and nothing jumps. */
  @media (max-width: 46rem) {
    .raw {
      order: -1;
    }
    .pane.is-read {
      height: 15rem;
      overflow-y: auto;
    }
    .pane.is-write {
      height: 9rem;
      overflow-y: auto;
    }
  }
  @media (max-width: 30rem) {
    .head-sub {
      display: none;
    }
    .card {
      padding: var(--sp-2);
    }
  }
</style>
