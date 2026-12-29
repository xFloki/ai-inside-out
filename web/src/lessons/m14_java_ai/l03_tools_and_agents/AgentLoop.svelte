<!--
  AgentLoop: one agent run, message by message.

  Above, the four parties and what travels between them. Below, the conversation the loop keeps:
  it grows with every call and result, and every request to the model carries all of it.

  Data: web/public/data/m14_java_ai/l03_tools_and_agents/agent.json, written by Export.java.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    FlowDiagram,
    Piece,
    Readout,
    Scene,
    Segmented,
    Step,
    Timeline,
    type FlowEdge,
    type FlowMessage,
    type FlowNode,
  } from '@kit';
  import { loadData } from '@core/data';
  import { conversation, LESSON, stages, type AgentData, type Stage } from './agent';

  const SECONDS = 2;
  let data = $state<AgentData | null>(null);
  let choice = $state('0');
  let timelines = $state.raw<Timeline[]>([
    new Timeline({ duration: SECONDS, steps: ['Question'] }),
  ]);

  onMount(() => {
    loadData<AgentData>(LESSON, 'agent').then((d) => {
      timelines = d.runs.map((run) => {
        const steps = stages(run).map((s) => s.label);
        return new Timeline({ duration: steps.length * SECONDS, steps });
      });
      data = d;
    });
    return () => timelines.forEach((t) => t.destroy());
  });

  const index = $derived(data ? Number(choice) : 0);
  const tl = $derived(timelines[index]);
  const run = $derived(data?.runs[index] ?? null);
  const plan = $derived(run ? stages(run) : []);
  const lines = $derived(run ? conversation(run) : []);
  const now = $derived(plan[Math.min(tl.step, plan.length - 1)]);

  /** Both runs get the height of the longer one, so the controls stay where they are. */
  const longest = $derived(Math.max(0, ...(data?.runs ?? []).map((r) => conversation(r).length)));

  /** A line appears when the message that brings it has reached the loop. */
  const ARRIVES = { ask: 0, model: 0.95, tools: 0.95, answer: 0 };
  const shown = (stage: number) => tl.t >= (stage + ARRIVES[plan[stage].kind]) * SECONDS - 1e-6;
  const requests = $derived(
    plan.filter((s, i) => s.kind === 'model' && i <= tl.step).map((s) => s.request),
  );
  const billed = $derived(requests.reduce((sum, r) => sum + (run?.steps[r].inputTokens ?? 0), 0));

  const nodes: FlowNode[] = [
    { id: 'you', label: 'You', kind: 'token', shape: 'actor', x: 1, y: 0, cx: 1, cy: 1 },
    {
      id: 'loop',
      label: 'Agent.run',
      sub: 'your loop',
      kind: 'neutral',
      x: 1,
      y: 1,
      cx: 0,
      cy: 1,
    },
    { id: 'model', label: 'Model', sub: 'decides', kind: 'prob', x: 0, y: 1, cx: 0, cy: 0 },
    { id: 'tools', label: 'Toolbox', sub: 'your code', kind: 'tool', x: 2, y: 1, cx: 0, cy: 2 },
  ];
  const edges: FlowEdge[] = [
    { from: 'you', to: 'loop', curve: 0.18 },
    { from: 'loop', to: 'you', curve: 0.18 },
    { from: 'loop', to: 'model', curve: 0.18 },
    { from: 'model', to: 'loop', curve: 0.18 },
    { from: 'loop', to: 'tools', curve: 0.18 },
    { from: 'tools', to: 'loop', curve: 0.18 },
  ];
  const count = (n: number, one: string) => (n === 1 ? `1 ${one}` : `${n} ${one}s`);
  const messages = $derived(
    plan.flatMap((s, i): FlowMessage[] => {
      const send = (edge: number, from: number, label: string, kind: FlowMessage['kind']) => ({
        edge,
        at: (i + from) * SECONDS,
        duration: 0.42 * SECONDS,
        label,
        kind,
      });
      const at = run!.steps[s.request];
      if (s.kind === 'ask') return [send(0, 0.05, 'question', 'token')];
      if (s.kind === 'answer') return [send(1, 0.05, '', 'prob')];
      if (s.kind === 'model')
        return [
          send(2, 0.03, count(at.messages, 'message'), 'token'),
          send(3, 0.52, at.calls.length ? count(at.calls.length, 'call') : 'text', 'prob'),
        ];
      const results = run!.steps[s.request + 1].results;
      const failed = results.some((r) => r.isError);
      return [
        send(4, 0.03, count(at.calls.length, 'call'), 'prob'),
        send(5, 0.52, failed ? 'error' : count(results.length, 'result'), failed ? 'grad' : 'tool'),
      ];
    }),
  );
  const ACTIVE = {
    ask: ['you', 'loop'],
    model: ['model', 'loop'],
    tools: ['tools', 'loop'],
    answer: ['loop', 'you'],
  };

  /** What happens at one stop. */
  function say(at: Stage): string {
    if (!run) return '';
    const step = run.steps[at.request];
    if (at.kind === 'ask') return 'The conversation starts with one message: the question.';
    if (at.kind === 'answer') return 'No tool call in the reply, so the loop ends.';
    if (at.kind === 'tools') {
      if (run.steps[at.request + 1].results.some((r) => r.isError))
        return 'The method refuses the name. The loop sends its message back as an error.';
      return step.calls.length > 1
        ? 'Two calls in one reply: your code runs them at the same time.'
        : 'Your code runs the method and writes down what it returned.';
    }
    if (step.results.some((r) => r.isError))
      return 'The model reads the error, finds the right name in it, and asks again.';
    if (step.text) return 'Now everything needed is in the conversation. The model answers.';
    if (step.calls.length > 1)
      return 'The recipe names two materials, so the model asks for both counts at once.';
    return at.request === 0
      ? 'The model reads the question and the list of tools. It asks for a call.'
      : `The model reads all ${step.messages} messages again and asks for the next call.`;
  }
  const LABEL = { text: '', call: 'call', result: 'result', error: 'error' };
</script>

<Piece
  id="agent-loop"
  title="One question, several trips"
  data="scripted"
  prompt="Press play and count how often the model is asked. Then switch to the question that goes wrong."
  source="lessons/m14_java_ai/l03_tools_and_agents/src/main/java/aiinsideout/m14_java_ai/l03_tools_and_agents/Agent.java"
  grid={false}
  onreset={() => {
    choice = '0';
    timelines.forEach((t) => t.reset());
  }}
>
  {#key tl}
    <Scene timeline={tl} ready={data !== null}>
      {#snippet children()}
        {#if run}
          <FlowDiagram
            label={`An agent. Now: ${now.label}.`}
            {nodes}
            {edges}
            {messages}
            t={tl.t}
            active={ACTIVE[now.kind]}
          />
          <ol class="talk" aria-label="The conversation so far">
            {#each lines as line, i (i)}
              <li
                class={line.kind}
                class:is-hidden={!shown(line.stage)}
                class:is-sent={now.kind === 'model' && line.stage < tl.step}
                aria-hidden={!shown(line.stage)}
              >
                <span class="n">
                  {i === 0 || lines[i - 1].message !== line.message ? line.message : ''}
                </span>
                <span class="role">{line.role}</span>
                <span class="tag">{LABEL[line.kind]}</span>
                <span class="text">{line.text}</span>
              </li>
            {/each}
            {#each { length: longest - lines.length } as _, i (i)}
              <li class="is-hidden" aria-hidden="true"><span class="text">&nbsp;</span></li>
            {/each}
          </ol>
        {:else}
          <p class="loading">Loading…</p>
        {/if}
      {/snippet}
      {#snippet caption()}
        {#each plan as stage, i (i)}
          <Step at={i}>{say(stage)}</Step>
        {/each}
      {/snippet}
    </Scene>
  {/key}
  {#snippet readout()}
    <Readout label="requests to the model" value={String(requests.length)} kind="prob" />
    <Readout
      label="messages in the last one"
      value={requests.length ? String(run!.steps[requests.length - 1].messages) : '0'}
      kind="token"
    />
    <Readout
      label="input tokens, all requests"
      value={billed.toLocaleString('en-US')}
      kind="token"
    />
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="Question"
      bind:value={choice}
      options={[
        { value: '0', label: 'Gold for a Frostblade' },
        { value: '1', label: 'A wrong name' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .talk {
    list-style: none;
    margin: var(--sp-3) 0 0;
    padding: var(--sp-2);
    background: var(--surface-sunk);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    font-size: var(--fs-0);
    line-height: 1.45;
  }
  li {
    display: grid;
    grid-template-columns: 1.25rem 5.5rem 3.75rem 1fr;
    gap: 0 var(--sp-2);
    margin: 0;
    padding: 2px var(--sp-2);
    border-left: 3px solid transparent;
    color: var(--text);
  }
  li.is-hidden {
    visibility: hidden;
  }
  li.is-sent {
    border-left-color: var(--c-prob);
  }
  .n,
  .role,
  .tag,
  .call .text,
  .result .text {
    font-family: var(--font-mono);
    font-variant-ligatures: none;
  }
  .n,
  .role {
    color: var(--text-3);
  }
  .tag {
    color: var(--c-tool);
  }
  .call .tag {
    color: var(--c-prob);
  }
  .error .tag {
    color: var(--c-grad);
  }
  .text {
    overflow-wrap: anywhere;
  }
  @media (max-width: 600px) {
    li {
      grid-template-columns: 1rem 1fr auto;
    }
    .text {
      grid-column: 2 / -1;
    }
  }
  .loading {
    margin: 0;
    min-height: 24rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
