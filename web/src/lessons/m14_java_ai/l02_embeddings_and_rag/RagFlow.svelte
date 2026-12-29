<!--
  RagFlow: what moves between the parts of a RAG pipeline, for one question.

  Five steps over a flow diagram. Under it, the real thing that is moving: a chunk, the first
  numbers of a vector, three scores, the prompt, the reply.

  Data: web/public/data/m14_java_ai/l02_embeddings_and_rag/retrieval.json, written by Export.java.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    FlowDiagram,
    Piece,
    Scene,
    Step,
    Timeline,
    type FlowEdge,
    type FlowMessage,
    type FlowNode,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON, type Retrieval } from './retrieval';

  const SECONDS = 3;
  const STEPS = ['Index', 'Ask', 'Search', 'Augment', 'Answer'];
  const tl = new Timeline({ duration: STEPS.length * SECONDS, steps: STEPS });
  let data = $state<Retrieval | null>(null);

  onMount(() => {
    loadData<Retrieval>(LESSON, 'retrieval').then((d) => (data = d));
    return () => tl.destroy();
  });

  const question = $derived(data ? data.questions[data.vectors.question] : null);
  const search = $derived(question?.search.minilm ?? null);
  const best = $derived(data && search ? data.chunks[search.ranking[0].id] : null);

  const nodes: FlowNode[] = [
    { id: 'runbook', label: 'Runbook', sub: '13 chunks', kind: 'token', x: 0, y: 0, cx: 0, cy: 0 },
    { id: 'question', label: 'Question', kind: 'token', x: 0, y: 1, cx: 1, cy: 0 },
    {
      id: 'embed',
      label: 'Embedder',
      sub: 'text to float[]',
      kind: 'param',
      x: 1,
      y: 0.5,
      cx: 0.5,
      cy: 1,
    },
    {
      id: 'store',
      label: 'Vector store',
      sub: 'List<Entry>',
      kind: 'vector',
      x: 2,
      y: 0.5,
      cx: 0.5,
      cy: 2,
    },
    {
      id: 'prompt',
      label: 'Prompt',
      sub: 'excerpts, question',
      kind: 'token',
      x: 3,
      y: 0.5,
      cx: 0.5,
      cy: 3,
    },
    { id: 'model', label: 'Chat model', kind: 'prob', x: 4, y: 0.5, cx: 0.5, cy: 4 },
  ];
  const edges: FlowEdge[] = [
    { from: 'runbook', to: 'embed' },
    { from: 'question', to: 'embed' },
    { from: 'embed', to: 'store' },
    { from: 'store', to: 'prompt' },
    { from: 'prompt', to: 'model' },
  ];
  const at = (step: number, from: number) => (step + from) * SECONDS;
  const messages: FlowMessage[] = [
    { edge: 0, at: at(0, 0.05), duration: 0.4 * SECONDS, label: 'chunks', kind: 'token' },
    { edge: 2, at: at(0, 0.5), duration: 0.45 * SECONDS, label: '13 vectors', kind: 'vector' },
    { edge: 1, at: at(1, 0.05), duration: 0.4 * SECONDS, label: 'question', kind: 'token' },
    { edge: 2, at: at(1, 0.5), duration: 0.45 * SECONDS, label: '1 vector', kind: 'vector' },
    { edge: 3, at: at(2, 0.5), duration: 0.45 * SECONDS, label: 'best chunk', kind: 'token' },
    { edge: 4, at: at(3, 0.5), duration: 0.45 * SECONDS, label: 'prompt', kind: 'token' },
  ];
  const ACTIVE = [['runbook', 'embed'], ['question', 'embed'], ['store'], ['prompt'], ['model']];

  const numbers = (v: readonly number[]) => v.map((x) => fmt(x, 3)).join(', ');
</script>

<Piece
  id="rag-flow"
  title="One question through the pipeline"
  data="scripted"
  prompt="Press play, and for each thing that travels along an arrow say its type: String or float[]?"
  source="lessons/m14_java_ai/l02_embeddings_and_rag/src/main/java/aiinsideout/m14_java_ai/l02_embeddings_and_rag/Export.java"
  grid={false}
  onreset={() => tl.reset()}
>
  <Scene timeline={tl} ready={data !== null}>
    {#snippet children()}
      {#if data && question && search && best}
        <FlowDiagram
          label={`The parts of a RAG pipeline. Now: ${STEPS[tl.step]}.`}
          {nodes}
          {edges}
          {messages}
          t={tl.t}
          active={ACTIVE[tl.step]}
        />
        <div class="thing">
          {#if tl.step === 0}
            <h4>Chunk: {best.title}</h4>
            <p>{best.text}</p>
            <p class="code">
              float[{data.vectors.length}] {`{${numbers(data.vectors.chunkStart)}, …}`}
            </p>
          {:else if tl.step === 1}
            <h4>Question</h4>
            <p>{question.text}</p>
            <p class="code">
              float[{data.vectors.length}] {`{${numbers(data.vectors.questionStart)}, …}`}
            </p>
          {:else if tl.step === 2}
            <h4>Dot products, best three of {data.chunks.length}</h4>
            <ol>
              {#each search.ranking.slice(0, 3) as r, i (r.id)}
                <li class:is-best={i === 0}>
                  <span class="code">{fmt(r.score, 3)}</span>
                  {data.chunks[r.id].title}
                </li>
              {/each}
            </ol>
          {:else if tl.step === 3}
            <h4>Prompt: {search.asked[1].inputTokens} tokens with the system prompt</h4>
            <p class="code">{`<excerpt title="${best.title}">`}</p>
            <p>{best.text}</p>
            <p class="code">{'</excerpt>'}</p>
            <p>Question: {question.text}</p>
          {:else}
            <h4>Reply (scripted)</h4>
            <p>{search.asked[1].answer}</p>
          {/if}
        </div>
      {:else}
        <p class="loading">Loading…</p>
      {/if}
    {/snippet}
    {#snippet caption()}
      <Step at={0}>Once, at startup: every chunk becomes a vector, and the store keeps both.</Step>
      <Step at={1}>For each question: the same embedder turns it into a vector too.</Step>
      <Step at={2}>
        One dot product per chunk. The highest score wins, and its text comes back.
      </Step>
      <Step at={3}>The text of the chunk goes into the prompt. The vectors stay behind.</Step>
      <Step at={4}>The model reads the answer off the page it was given.</Step>
    {/snippet}
  </Scene>
</Piece>

<style>
  .thing {
    margin-top: var(--sp-3);
    min-height: 11.5rem;
    padding: var(--sp-3);
    background: var(--surface-sunk);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.5;
  }
  @media (max-width: 600px) {
    .thing {
      min-height: 17rem;
    }
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text-2);
  }
  .thing p {
    margin: 0 0 var(--sp-2);
    overflow-wrap: anywhere;
  }
  .thing .code {
    font-family: var(--font-mono);
    font-variant-ligatures: none;
    color: var(--text-2);
  }
  ol {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  li {
    display: grid;
    grid-template-columns: 3.5rem 1fr;
    margin: 0;
    padding: 2px var(--sp-2);
    border-left: 3px solid transparent;
    color: var(--text-2);
  }
  li.is-best {
    border-left-color: var(--c-vector);
    color: var(--text);
  }
  .loading {
    margin: 0;
    min-height: 20rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
