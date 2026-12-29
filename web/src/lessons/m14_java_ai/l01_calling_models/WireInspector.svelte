<!--
  WireInspector: one three-turn conversation, request by request.

  The learner steps through the requests and responses that the lesson's Java code really sent
  and sees the history list grow in their own process while the API keeps nothing. A switch
  replays the same questions without resending the history.

  Data: web/public/data/m14_java_ai/l01_calling_models/wire.json, written by Export.java.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Step,
    Segmented,
    Readout,
    Legend,
    Timeline,
    FlowDiagram,
    type FlowEdge,
    type FlowMessage,
    type FlowNode,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmtCount } from '@core/format';
  import WireBody from '@lessons/m14_java_ai/_shared/WireBody.svelte';
  import {
    headLines,
    historyAt,
    inputTokensThrough,
    requestLines,
    responseLines,
    type Wire,
  } from './wire-data';

  const LESSON = 'm14_java_ai/l01_calling_models';
  const STEP_SECONDS = 2.5;
  const STEPS = ['Request 1', 'Response 1', 'Request 2', 'Response 2', 'Request 3', 'Response 3'];

  type Mode = 'resend' | 'forget';

  let wire = $state<Wire | null>(null);
  let mode = $state<Mode>('resend');
  const tl = new Timeline({ duration: STEPS.length * STEP_SECONDS, steps: STEPS });

  onMount(() => {
    loadData<Wire>(LESSON, 'wire').then((data) => (wire = data));
    return () => tl.destroy();
  });

  const run = $derived(wire ? (mode === 'resend' ? wire.withHistory : wire.withoutHistory) : null);
  const turnIndex = $derived(Math.floor(tl.step / 2));
  const isResponse = $derived(tl.step % 2 === 1);
  const turn = $derived(run?.turns[turnIndex] ?? null);
  // The list in your process: complete turns, plus the question being asked.
  const history = $derived(
    run ? historyAt(run, turnIndex + (isResponse ? 1 : 0), !isResponse) : [],
  );
  const sentCount = $derived(turn?.request.messages.length ?? 0);
  // Which entries of the history list are inside the request of this turn.
  const firstSent = $derived(turnIndex * 2 + 1 - sentCount);

  const nodes: FlowNode[] = $derived([
    {
      id: 'jvm',
      label: 'Your JVM',
      sub: `list:\u00a0${history.length}`,
      kind: 'token',
      shape: 'actor',
      x: 0,
      y: 0,
      cx: 0,
      cy: 0,
    },
    {
      id: 'api',
      label: 'Messages API',
      sub: 'remembers nothing',
      kind: 'tool',
      shape: 'box',
      x: 2,
      y: 0,
      cx: 1,
      cy: 0,
    },
  ]);
  const edges: FlowEdge[] = [
    { from: 'jvm', to: 'api', curve: 0.12, kind: 'token' },
    { from: 'api', to: 'jvm', curve: 0.12, kind: 'prob' },
  ];
  const messages: FlowMessage[] = $derived(
    run
      ? run.turns.flatMap((t, i) => [
          {
            edge: 0,
            at: (2 * i + 0.1) * STEP_SECONDS,
            duration: 0.6 * STEP_SECONDS,
            label: `${fmtCount(t.requestBytes)} bytes`,
            kind: 'token' as const,
          },
          {
            edge: 1,
            at: (2 * i + 1.1) * STEP_SECONDS,
            duration: 0.6 * STEP_SECONDS,
            label: `${t.outputTokens} tokens`,
            kind: 'prob' as const,
          },
        ])
      : [],
  );

  function reset() {
    mode = 'resend';
    tl.reset();
  }
</script>

<Piece
  id="wire-inspector"
  title="One conversation, three requests"
  data="real"
  prompt="Step to request 3 and count the messages in it. Then switch to “Only the new message” and read the answers again."
  source="lessons/m14_java_ai/l01_calling_models/src/main/java/aiinsideout/m14_java_ai/l01_calling_models/Export.java"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={wire !== null}>
    {#snippet children()}
      {#if wire && run && turn}
        <FlowDiagram
          label={`Your JVM and the Messages API. ${isResponse ? 'The response is coming back.' : 'The request is on its way.'}`}
          {nodes}
          {edges}
          {messages}
          t={tl.t}
          active={[isResponse ? 'api' : 'jvm']}
          compactBelow={0}
        />
        <div class="panels">
          <section class="panel" aria-label="The history list in your process">
            <h4>The list in your process</h4>
            <ol class="history">
              {#each history as message, i (i)}
                {@const sent = i >= firstSent && i < firstSent + sentCount}
                <li
                  class={`is-${message.role}`}
                  class:is-sent={sent}
                  class:is-out={!isResponse && !sent}
                  class:is-newest={i === history.length - 1}
                >
                  <span class="role">{message.role}</span>
                  {#if !isResponse}
                    <span class="flag">{sent ? 'in this request' : 'left out'}</span>
                  {:else if i === history.length - 1}
                    <span class="flag">just added</span>
                  {/if}
                  <span class="content">{message.content}</span>
                </li>
              {/each}
            </ol>
          </section>
          <section class="panel" aria-label="The body on the wire">
            <h4>{isResponse ? 'Response body' : 'Request'} {turnIndex + 1}, as sent</h4>
            {#if isResponse}
              <WireBody
                label={`Response body ${turnIndex + 1}`}
                head={['200 OK']}
                lines={responseLines(turn.response)}
              />
            {:else}
              <WireBody
                label={`Request ${turnIndex + 1}`}
                head={headLines(wire)}
                lines={requestLines(turn.request)}
              />
            {/if}
          </section>
        </div>
      {:else}
        <p class="loading">Loading…</p>
      {/if}
    {/snippet}
    {#snippet caption()}
      {#if mode === 'resend'}
        <Step at={0}>
          The first request carries one message: your question. The request is real; the answers
          come from a script, and the token counts are an estimate.
        </Step>
        <Step at={1}>
          The reply comes back with its token counts. Your code appends it to the list.
        </Step>
        <Step at={2}>
          The second request repeats the first question and its answer, then adds the new one.
        </Step>
        <Step at={3}>
          The model can resolve “them” because the earlier turns are in the request.
        </Step>
        <Step at={4}>Five messages now. Every turn pays again for all the turns before it.</Step>
        <Step at={5}>The answer builds on two earlier turns the API never stored.</Step>
      {:else}
        <Step at={0}>The first request is the same as before.</Step>
        <Step at={1}>So is the first answer. Your list grows, but watch what gets sent next.</Step>
        <Step at={2}>Only the new question is sent. The request is small and cheap.</Step>
        <Step at={3}>The model has never seen the first turn, so “them” means nothing to it.</Step>
        <Step at={4}>Again one message. The list in your process is not part of the request.</Step>
        <Step at={5}>
          Nothing went wrong on the wire: 200 OK, a fluent reply, and no answer to your question.
        </Step>
      {/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="messages in request" value={String(sentCount)} kind="token" />
    <Readout
      label="input tokens, this request"
      value={String(turn?.inputTokens ?? 0)}
      kind="token"
    />
    <Readout
      label="input tokens so far"
      value={String(run ? inputTokensThrough(run, turnIndex) : 0)}
      kind="token"
      large
    />
    <Legend
      items={[
        { kind: 'token', label: 'what you send' },
        { kind: 'prob', label: 'what the model writes' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Each request carries"
      bind:value={mode}
      options={[
        { value: 'resend', label: 'The whole history' },
        { value: 'forget', label: 'Only the new message' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    grid-template-columns: minmax(0, 5fr) minmax(0, 7fr);
    gap: var(--sp-4);
    margin-top: var(--sp-3);
    /* Room for the longest request, so the transport does not move between steps. */
    min-height: 31rem;
    align-content: start;
  }
  @media (max-width: 760px) {
    .panels {
      grid-template-columns: minmax(0, 1fr);
      min-height: 54rem;
    }
    .panels .history {
      min-height: 0;
    }
  }
  .panel {
    min-width: 0;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text-2);
  }
  .history {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: var(--sp-2);
    min-height: 10rem;
    align-content: start;
  }
  .history li {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 2px var(--sp-2);
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-left: 3px solid var(--c);
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    font-size: var(--fs-0);
    line-height: 1.4;
  }
  .history li.is-user {
    --c: var(--c-token);
  }
  .history li.is-assistant {
    --c: var(--c-prob);
  }
  .role {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .content {
    grid-column: 1 / -1;
    font-family: var(--font-body);
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .flag {
    justify-self: start;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .history li.is-sent .flag {
    color: var(--text);
  }
  .history li.is-out {
    border-style: dashed;
    border-left-style: solid;
    background: transparent;
  }
  .history li.is-out .content {
    color: var(--text-2);
  }
  /* On a phone the older messages take one line each, so the wire stays near the controls. */
  @media (max-width: 760px) {
    .history li:not(.is-newest) .content {
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
  }
  .loading {
    margin: 0;
    min-height: 14rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
