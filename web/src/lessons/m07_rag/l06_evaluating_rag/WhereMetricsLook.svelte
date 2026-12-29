<!--
  WhereMetricsLook: the RAG pipeline on top, and under it the three measurements with an
  arrow from every part each one reads. A still diagram for a Figure.

    <Figure width="wide" caption="…"><WhereMetricsLook client:visible /></Figure>
-->
<script lang="ts">
  import { FlowDiagram, type FlowEdge, type FlowNode } from '@kit';

  const nodes: FlowNode[] = [
    { id: 'question', label: 'question', kind: 'token', shape: 'pill', x: 0, y: 0, cx: 0, cy: 0 },
    { id: 'search', label: 'search', kind: 'attention', x: 1, y: 0, cx: 0, cy: 1 },
    {
      id: 'prompt',
      label: 'prompt',
      sub: 'the top k chunks',
      kind: 'token',
      x: 2,
      y: 0,
      cx: 0,
      cy: 2,
    },
    { id: 'model', label: 'model', kind: 'param', x: 3, y: 0, cx: 0, cy: 3 },
    { id: 'answer', label: 'answer', kind: 'prob', shape: 'pill', x: 4, y: 0, cx: 0, cy: 4 },
    {
      id: 'recall',
      label: 'recall@k, MRR',
      sub: 'where is the evidence?',
      x: 1,
      y: 1.25,
      cx: 1,
      cy: 1,
    },
    {
      id: 'faithfulness',
      label: 'faithfulness',
      sub: 'does the prompt say it?',
      x: 3,
      y: 1.25,
      cx: 1,
      cy: 3,
    },
    {
      id: 'correct',
      label: 'correctness',
      sub: 'same as the reference?',
      x: 4,
      y: 1.25,
      cx: 1,
      cy: 4,
    },
  ];
  const edges: FlowEdge[] = [
    { from: 'question', to: 'search' },
    { from: 'search', to: 'prompt' },
    { from: 'prompt', to: 'model' },
    { from: 'model', to: 'answer' },
    { from: 'search', to: 'recall', dashed: true },
    { from: 'prompt', to: 'faithfulness', dashed: true },
    { from: 'answer', to: 'faithfulness', dashed: true },
    { from: 'answer', to: 'correct', dashed: true },
  ];
</script>

<!-- Until the island wakes up, the diagram has its server-side width, wider than a phone. -->
<div class="fit">
  <FlowDiagram
    label="A RAG pipeline and the parts each metric reads: recall and MRR read the ranking that the search returns, faithfulness reads the prompt and the answer, correctness reads the answer"
    {nodes}
    {edges}
  />
</div>

<style>
  .fit {
    width: 100%;
    overflow-x: clip;
  }
</style>
