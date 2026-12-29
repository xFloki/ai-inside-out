<script module lang="ts">
  export const meta = {
    name: 'FlowDiagram',
    group: 'Data views',
    summary:
      'Boxes, arrows and messages that travel along the arrows: pipelines, agent loops and protocols. A Scene lights up the current stage and moves the messages from its timeline.',
    usage: `const ids = ['question', 'embed', 'store', 'answer'];
const nodes = placeNodes(defs, rowLayout(ids, { compact: 2 }));   // or loopLayout(ids), or x / y by hand
const edges = [...chainEdges(ids), { from: 'question', to: 'answer', dashed: true }];

<FlowDiagram label="A RAG pipeline" {nodes} {edges}
             messages={[{ edge: ['embed', 'store'], at: 2.7, duration: 1.5, label: 'query vector' }]}
             t={tl.t} active={['store']} done={['question', 'embed']} bind:selected />

// node: { id, label, sub?, kind?, shape?: 'box' | 'pill' | 'store' | 'actor', x, y, w?, cx?, cy? }
// edge: { from, to, label?, kind?, dashed?, curve?, fromSide?, toSide? }   (from === to draws a loop)`,
  };
</script>

<script lang="ts">
  import { Piece, Scene, Step, Segmented, Readout, Legend, Timeline } from '@kit';
  import type { ColorKind } from '@kit';
  import FlowDiagram from '../FlowDiagram.svelte';
  import {
    chainEdges,
    placeNodes,
    rowLayout,
    type FlowEdge,
    type FlowMessage,
    type FlowNode,
  } from '../flow-layout';

  type Mode = 'rag' | 'agent';

  /** One step of a scene: what travels, and which node is working once it has arrived. */
  interface Stage {
    name: string;
    sends: { edge: [string, string]; label: string; kind?: ColorKind }[];
    from: string;
    to: string;
  }

  interface Diagram {
    title: string;
    nodes: FlowNode[];
    edges: FlowEdge[];
    stages: Stage[];
    /** Order of the nodes along the pipeline, for the "done" marks. Empty for a loop. */
    order: string[];
    tl: Timeline;
  }

  const STEP_SECONDS = 2.5;
  /** Inside a step the message leaves at this fraction and arrives at the next. */
  const LEAVE = 0.1;
  const ARRIVE = 0.72;

  const RAG_IDS = ['question', 'embed', 'store', 'chunks', 'prompt', 'llm', 'answer'];
  const ragStages: Stage[] = [
    {
      name: 'Embed',
      from: 'question',
      to: 'embed',
      sends: [{ edge: ['question', 'embed'], label: 'text' }],
    },
    {
      name: 'Search',
      from: 'embed',
      to: 'store',
      sends: [{ edge: ['embed', 'store'], label: 'query vector' }],
    },
    {
      name: 'Retrieve',
      from: 'store',
      to: 'chunks',
      sends: [{ edge: ['store', 'chunks'], label: 'nearest 3' }],
    },
    {
      name: 'Augment',
      from: 'chunks',
      to: 'prompt',
      sends: [
        { edge: ['chunks', 'prompt'], label: 'context' },
        { edge: ['question', 'prompt'], label: 'question' },
      ],
    },
    {
      name: 'Generate',
      from: 'prompt',
      to: 'llm',
      sends: [{ edge: ['prompt', 'llm'], label: 'prompt' }],
    },
    {
      name: 'Answer',
      from: 'llm',
      to: 'answer',
      sends: [{ edge: ['llm', 'answer'], label: 'tokens', kind: 'prob' }],
    },
  ];

  const agentStages: Stage[] = [
    {
      name: 'Task',
      from: 'user',
      to: 'model',
      sends: [{ edge: ['user', 'model'], label: 'task' }],
    },
    {
      name: 'Think',
      from: 'model',
      to: 'model',
      sends: [{ edge: ['model', 'model'], label: 'think' }],
    },
    {
      name: 'Act',
      from: 'model',
      to: 'tools',
      sends: [{ edge: ['model', 'tools'], label: 'tool call', kind: 'tool' }],
    },
    {
      name: 'Observe',
      from: 'tools',
      to: 'model',
      sends: [{ edge: ['tools', 'model'], label: 'result', kind: 'token' }],
    },
    {
      name: 'Think',
      from: 'model',
      to: 'model',
      sends: [{ edge: ['model', 'model'], label: 'think' }],
    },
    {
      name: 'Answer',
      from: 'model',
      to: 'user',
      sends: [{ edge: ['model', 'user'], label: 'answer', kind: 'prob' }],
    },
  ];

  const timeline = (stages: Stage[]) =>
    new Timeline({ duration: stages.length * STEP_SECONDS, steps: stages.map((s) => s.name) });

  const DIAGRAMS: Record<Mode, Diagram> = {
    rag: {
      title: 'Retrieval-augmented generation: a question on its way to an answer',
      nodes: placeNodes(
        [
          { id: 'question', label: 'question', kind: 'token', shape: 'pill' },
          { id: 'embed', label: 'embed', sub: 'text → vector', kind: 'vector' },
          {
            id: 'store',
            label: 'vector store',
            sub: '10k chunks',
            kind: 'attention',
            shape: 'store',
          },
          { id: 'chunks', label: 'top-k chunks', sub: 'k = 3', kind: 'token' },
          { id: 'prompt', label: 'prompt', sub: 'augmented', kind: 'token' },
          { id: 'llm', label: 'LLM', sub: 'generates', kind: 'param' },
          { id: 'answer', label: 'answer', kind: 'prob', shape: 'pill' },
        ],
        rowLayout(RAG_IDS, { compact: 2 }),
      ),
      edges: [...chainEdges(RAG_IDS), { from: 'question', to: 'prompt', dashed: true }],
      stages: ragStages,
      order: RAG_IDS,
      tl: timeline(ragStages),
    },
    agent: {
      title: 'An agent loop: the model thinks, calls a tool, reads the result and thinks again',
      nodes: placeNodes(
        [
          { id: 'user', label: 'user', kind: 'token', shape: 'actor' },
          { id: 'model', label: 'model', sub: 'decides what to do', kind: 'param' },
          { id: 'tools', label: 'tools', sub: 'search, run code', kind: 'tool' },
        ],
        // Placed by hand: the compact layout leaves more room between model and tools for the loop.
        {
          user: { x: 0, y: 0, cx: 0, cy: 0 },
          model: { x: 1.5, y: 0, cx: 0, cy: 1 },
          tools: { x: 3, y: 0, cx: 0, cy: 2.5 },
        },
      ),
      edges: [
        { from: 'user', to: 'model' },
        { from: 'model', to: 'user' },
        { from: 'model', to: 'tools', curve: 0.16, label: 'act' },
        { from: 'tools', to: 'model', curve: 0.16, label: 'observe' },
        { from: 'model', to: 'model' },
      ],
      stages: agentStages,
      order: [],
      tl: timeline(agentStages),
    },
  };

  let mode = $state<Mode>('rag');
  let selected = $state<string | null>(null);

  const diagram = $derived(DIAGRAMS[mode]);
  const tl = $derived(diagram.tl);
  const stage = $derived(diagram.stages[tl.step]);

  // Every stage's messages, timed inside its step: the diagram shows the ones that are on their way.
  const messages = $derived<FlowMessage[]>(
    diagram.stages.flatMap((s, i) =>
      s.sends.map((send) => ({
        ...send,
        at: (i + LEAVE) * STEP_SECONDS,
        duration: (ARRIVE - LEAVE) * STEP_SECONDS,
      })),
    ),
  );

  // The sender is lit until the message arrives, then the receiver.
  const working = $derived(tl.stepT >= ARRIVE ? stage.to : stage.from);
  const done = $derived(diagram.order.slice(0, Math.max(0, diagram.order.indexOf(working))));
  const selectedLabel = $derived(diagram.nodes.find((n) => n.id === selected)?.label ?? 'none');

  function switchMode() {
    selected = null;
    DIAGRAMS.rag.tl.reset();
    DIAGRAMS.agent.tl.reset();
  }

  function reset() {
    mode = 'rag';
    switchMode();
  }
</script>

<Piece
  id="kit-flow-diagram"
  title={mode === 'rag' ? 'A RAG pipeline, stage by stage' : 'An agent loop, turn by turn'}
  data="illustrative"
  prompt="Press play and follow the message. Hover a box to see what it is connected to, then switch to the agent loop."
  source="web/src/kit/demos/31-flow-diagram.demo.svelte"
  onreset={reset}
>
  {#key mode}
    <Scene timeline={tl}>
      {#snippet children()}
        <FlowDiagram
          label={diagram.title}
          nodes={diagram.nodes}
          edges={diagram.edges}
          {messages}
          t={tl.t}
          active={[working]}
          {done}
          bind:selected
        />
      {/snippet}
      {#snippet caption()}
        {#if mode === 'rag'}
          <Step at={0}>The question is plain text. An embedding model turns it into a vector.</Step>
          <Step at={1}>
            The vector store looks for the chunks whose vectors lie closest to the query vector.
          </Step>
          <Step at={2}>The three nearest chunks come back as text.</Step>
          <Step at={3}>The chunks and the original question are written into one prompt.</Step>
          <Step at={4}>
            The model reads the whole prompt: it has never seen these chunks before.
          </Step>
          <Step at={5}>It writes the answer token by token, grounded in what was retrieved.</Step>
        {:else}
          <Step at={0}>The user hands the model a task.</Step>
          <Step at={1}>
            The model reasons about what it needs. It cannot answer from memory alone.
          </Step>
          <Step at={2}>
            It acts: it writes a tool call, and the program around it runs the tool.
          </Step>
          <Step at={3}>It observes: the tool's result is added to the conversation as text.</Step>
          <Step at={4}>
            With the result in view it thinks again. The loop repeats until nothing is missing.
          </Step>
          <Step at={5}>Then it answers the user.</Step>
        {/if}
      {/snippet}
    </Scene>
  {/key}

  {#snippet readout()}
    <Readout label="stage" value={stage.name} />
    <Readout label="selected" value={selectedLabel} />
    <Legend
      items={mode === 'rag'
        ? [
            { kind: 'token', label: 'text' },
            { kind: 'vector', label: 'embedding' },
            { kind: 'attention', label: 'retrieval' },
            { kind: 'param', label: 'model' },
            { kind: 'prob', label: 'output' },
          ]
        : [
            { kind: 'token', label: 'text' },
            { kind: 'param', label: 'model' },
            { kind: 'tool', label: 'tools' },
            { kind: 'prob', label: 'output' },
          ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Diagram"
      bind:value={mode}
      options={[
        { value: 'rag', label: 'RAG pipeline' },
        { value: 'agent', label: 'Agent loop' },
      ]}
      onchange={switchMode}
    />
  {/snippet}
</Piece>
