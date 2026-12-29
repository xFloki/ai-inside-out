<!--
  One turn, as messages between the Keeper (the referee program), one agent and the table.
  The point to see: the reply splits in two. One word goes to everyone, the rest goes back
  into the agent's own context and nowhere else.
-->
<script lang="ts">
  import {
    FlowDiagram,
    Legend,
    Piece,
    Scene,
    Step,
    Timeline,
    type FlowEdge,
    type FlowNode,
  } from '@kit';

  const tl = new Timeline({
    duration: 7.5,
    steps: ['View', 'Prompt', 'Reply', 'Private', 'Public'],
  });

  const nodes: FlowNode[] = [
    {
      id: 'keeper',
      label: 'Keeper',
      sub: 'word, roles, votes',
      shape: 'store',
      x: 0,
      y: 0,
      cx: 0,
      cy: 0,
    },
    {
      id: 'context',
      label: 'Pip’s context',
      sub: 'its messages',
      kind: 'token',
      x: 1.35,
      y: 0,
      cx: 1,
      cy: 0,
    },
    {
      id: 'model',
      label: 'Model',
      sub: 'one completion',
      kind: 'prob',
      x: 2.7,
      y: 0,
      cx: 1,
      cy: 1,
    },
    { id: 'check', label: 'Check', sub: 'is it legal?', kind: 'tool', x: 2.7, y: 1, cx: 1, cy: 2 },
    {
      id: 'table',
      label: 'Table',
      sub: 'what all heard',
      shape: 'store',
      kind: 'token',
      x: 0,
      y: 1,
      cx: 0,
      cy: 2,
    },
  ];
  const edges: FlowEdge[] = [
    { from: 'keeper', to: 'context', kind: 'token' },
    { from: 'context', to: 'model', kind: 'token' },
    { from: 'model', to: 'check', kind: 'prob' },
    { from: 'check', to: 'table', kind: 'token' },
    { from: 'model', to: 'context', kind: 'prob', dashed: true, curve: -0.28 },
    { from: 'table', to: 'keeper', kind: 'token' },
  ];
  const messages = [
    { edge: 0, at: 0.2, duration: 1.3, label: 'view' },
    { edge: 1, at: 1.7, duration: 1.2, label: 'all messages' },
    { edge: 2, at: 3.2, duration: 1.2, label: 'reply' },
    { edge: 4, at: 4.7, duration: 1.2, label: 'note: private' },
    { edge: 3, at: 6.2, duration: 1.2, label: 'steam' },
  ];
  const active = [['context'], ['model'], ['check'], ['context'], ['table']];
</script>

<Piece
  id="unlit-turn"
  title="One turn, message by message"
  data="illustrative"
  prompt="Step through a turn and look for the one word that leaves Pip’s context."
  source="lessons/m13_capstones/c05_secret_word/agents.py"
  onreset={() => tl.reset()}
>
  <Scene timeline={tl}>
    {#snippet children()}
      <FlowDiagram
        label="One turn of the game as messages between the Keeper, Pip’s context, the model, the legality check and the table"
        {nodes}
        {edges}
        {messages}
        t={tl.t}
        active={active[tl.step]}
      />
    {/snippet}
    {#snippet caption()}
      <Step at={0}>
        The Keeper builds Pip’s view: the topic, the table, the clues so far. The secret goes in
        only because Pip is lit.
      </Step>
      <Step at={1}>The model reads Pip’s whole list of messages. It has no other memory.</Step>
      <Step at={2}>
        It answers with a note, a suspect and a clue. Plain code checks that the clue is legal.
      </Step>
      <Step at={3}>
        The full reply returns to Pip’s context, so Pip remembers its own plan. No one else gets it.
      </Step>
      <Step at={4}>
        Only the clue reaches the table. The next agent will read “Pip said: steam”.
      </Step>
    {/snippet}
  </Scene>
  {#snippet readout()}
    <Legend
      items={[
        { kind: 'token', label: 'text read' },
        { kind: 'prob', label: 'model output' },
        { kind: 'tool', label: 'plain code' },
      ]}
    />
  {/snippet}
</Piece>
