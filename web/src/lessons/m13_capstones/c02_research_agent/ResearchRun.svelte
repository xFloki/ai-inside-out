<!--
  ResearchRun: replay of one recorded run of the research agent. Every step is one tool call:
  the diagram shows where it travels, the left panel what came back, the right one the
  notebook. The last step is the answer, with each citation next to the quote it points at.

    <ResearchRun client:load />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { FlowDiagram, Piece, Scene, Select, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import {
    EDGES,
    LESSON,
    NODES,
    STEP_SECONDS,
    aroundQuote,
    documentOf,
    groupOf,
    messagesOf,
    noteSavedBy,
    notesAfter,
    sceneLabels,
    serverOf,
    splitCitations,
    type RunsData,
  } from './research';

  const FIRST = 'tortoise';

  let data = $state<RunsData | null>(null);
  let failed = $state('');
  let runId = $state(FIRST);

  onMount(() => {
    loadData<RunsData>(LESSON, 'runs')
      .then((loaded) => (data = loaded))
      .catch((error: Error) => (failed = error.message));
  });

  const run = $derived(data?.runs.find((r) => r.id === runId) ?? null);
  const ids = $derived(data ? Object.keys(data.documents) : []);
  const timeline = $derived(
    run &&
      new Timeline({
        duration: (run.steps.length + 1) * STEP_SECONDS,
        steps: sceneLabels(run),
      }),
  );
  const messages = $derived(run ? messagesOf(run) : []);
  const options = $derived(
    data
      ? [1, 2, 0].flatMap((hops) =>
          data!.runs
            .filter((r) => r.hops === hops)
            .map((r) => ({ value: r.id, label: r.question, group: groupOf(hops) })),
        )
      : [],
  );
</script>

<Piece
  id="research-run"
  title="A research run, step by step"
  data="real"
  grid={false}
  prompt="Step through the run and watch the notebook. Then pick “Which instrument does the person who added the goose play?”"
  source="lessons/m13_capstones/c02_research_agent/agent.py"
  onreset={() => {
    runId = FIRST;
    timeline?.reset();
  }}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !data || !run || !timeline}
    <p class="status">Loading…</p>
  {:else}
    {@const docs = data.documents}
    {#key runId}
      <Scene {timeline}>
        {#snippet children(tl)}
          {@const index = Math.min(tl.step, run.steps.length)}
          {@const step = run.steps[index]}
          {@const server = step ? serverOf(step) : null}
          {@const saved = notesAfter(run, index)}
          {@const opened = step && step.tool === 'read_document' ? documentOf(step, ids) : null}
          <div class="replay">
            <p class="question">{run.question}</p>
            <FlowDiagram
              label="The model asks for a tool, the loop runs it on one of two servers, and the result goes back"
              nodes={NODES}
              edges={EDGES}
              {messages}
              t={tl.t}
              active={step ? ['model', 'loop', ...(server ? [server] : [])] : []}
            />
            <div class="panels">
              <section class="panel" aria-label="This step">
                {#if step}
                  <p class="tag">
                    {step.tool === 'done' ? 'the model says it is finished' : 'the model asks for'}
                  </p>
                  <p class="call">
                    {#if step.tool === 'done'}
                      DONE
                    {:else}
                      {step.tool}(<span class="argument">
                        {Object.values(step.arguments).join(', ') || '…'}
                      </span>)
                    {/if}
                  </p>
                  {#if step.hits}
                    <p class="tag">the archive answers</p>
                    <ul class="hits">
                      {#each step.hits as hit (hit.id)}
                        <li>
                          <strong>{hit.id}</strong>
                          <span>{hit.match}</span>
                        </li>
                      {:else}
                        <li><span>{step.result}</span></li>
                      {/each}
                    </ul>
                  {:else if opened && step.status === 'ok'}
                    <p class="tag">
                      {docs[opened].title} · {docs[opened].kind}, {docs[opened].date}
                    </p>
                    <p class="text">{docs[opened].text}</p>
                  {:else if step.tool === 'done'}
                    {#if step.status === 'back'}
                      <p class="tag">the loop does not accept it</p>
                      <p class="text is-refused">{step.result}</p>
                    {:else}
                      <p class="tag">the loop stops here</p>
                    {/if}
                  {:else}
                    <p class="tag">
                      {step.status === 'repeat'
                        ? 'the loop refuses'
                        : step.status === 'error'
                          ? 'the server refuses'
                          : 'the notebook answers'}
                    </p>
                    <p class="text" class:is-refused={step.status !== 'ok'}>{step.result}</p>
                  {/if}
                {:else}
                  <p class="tag">
                    the answer, written from the notes and the paragraphs around them
                  </p>
                  <p class="text is-answer">
                    {#each splitCitations(run.answer) as part, i (i)}
                      {#if 'cite' in part}<span class="cite">
                          [{part.cite}]
                        </span>{:else}{part.text}{/if}
                    {/each}
                  </p>
                  <p class="verdict" class:is-wrong={!run.correct}>
                    {run.correct ? '✓ right' : '✗ wrong'}
                    {#if run.hops === 0}(the archive has no answer){/if}
                  </p>
                {/if}
              </section>
              <section class="panel" aria-label="Notebook">
                <p class="tag">notebook: {saved} of {run.notes.length} notes</p>
                <ol class="notes">
                  {#each run.notes.slice(0, saved) as note, i (i)}
                    <li
                      class:is-new={noteSavedBy(run, index) === i}
                      class:is-cited={!step && run.cited.includes(i + 1)}
                    >
                      <span class="source">[{i + 1}] {docs[note.id].title}</span>
                      {#if step}
                        <span class="quote">“{note.quote}”</span>
                      {:else}
                        {@const parts = aroundQuote(note)}
                        <span class="quote">
                          {#if parts}{parts[0]}<mark>
                              {parts[1]}
                            </mark>{parts[2]}{:else}{note.passage}{/if}
                        </span>
                      {/if}
                    </li>
                  {:else}
                    <li class="empty">Nothing saved{step ? ' yet' : ''}.</li>
                  {/each}
                </ol>
              </section>
            </div>
          </div>
        {/snippet}
      </Scene>
    {/key}
  {/if}

  {#snippet controls()}
    {#if data}
      <Select label="Question" bind:value={runId} {options} width="38rem" />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
  .replay {
    display: grid;
    gap: var(--sp-4);
    min-width: 0;
  }
  .question {
    margin: 0;
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--c-token);
    background: color-mix(in oklab, var(--c-token) 10%, transparent);
    font-family: var(--font-body);
    line-height: 1.5;
    color: var(--text);
  }
  .panels {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: var(--sp-5);
    min-height: 25.5rem;
  }
  .panel {
    display: grid;
    align-content: start;
    gap: var(--sp-2);
    min-width: 0;
  }
  .tag {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .call {
    margin: 0;
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--c-prob);
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--c-prob) 10%, transparent);
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .argument {
    font-family: var(--font-body);
  }
  .text {
    margin: 0;
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--c-attention);
    font-family: var(--font-body);
    line-height: 1.5;
    white-space: pre-line;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  .text.is-refused {
    border-left-color: var(--c-grad);
    background: color-mix(in oklab, var(--c-grad) 10%, transparent);
  }
  .text.is-answer {
    border-left-color: var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 10%, transparent);
  }
  .hits,
  .notes {
    display: grid;
    gap: var(--sp-2);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  .hits li {
    display: grid;
    padding: var(--sp-1) var(--sp-3);
    border-left: 3px solid var(--c-attention);
  }
  .hits strong {
    color: var(--text);
  }
  .hits span,
  .quote {
    font-family: var(--font-body);
    line-height: 1.45;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  .notes li {
    display: grid;
    gap: 2px;
    padding: var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  .notes .is-new {
    border-color: var(--c-attention);
    background: color-mix(in oklab, var(--c-attention) 8%, transparent);
  }
  .notes .is-cited {
    border-color: var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 10%, transparent);
  }
  .notes .empty {
    border-style: dashed;
    color: var(--text-2);
  }
  mark {
    color: inherit;
    background: color-mix(in oklab, var(--c-attention) 25%, transparent);
  }
  .source {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .cite {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 600;
    padding: 0 0.25em;
    border-radius: 2px;
    background: color-mix(in oklab, var(--c-prob) 30%, transparent);
  }
  .verdict {
    margin: 0;
    color: var(--text);
  }
  .verdict.is-wrong {
    font-weight: 600;
  }
  @media (max-width: 40rem) {
    .panels {
      grid-template-columns: minmax(0, 1fr);
      min-height: 40.5rem;
      align-content: start;
    }
  }
</style>
