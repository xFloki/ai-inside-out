<!--
  ChatReplay: a real conversation with the app, one turn at a time, opened up. Each turn
  is a scene of five steps (message, rewrite, search, prompt, answer); the panel shows what
  the app held at that step.

    <ChatReplay client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { FlowDiagram, Piece, Scene, Segmented, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import {
    EDGES,
    LESSON,
    MESSAGES,
    NODES,
    STAGES,
    STAGE_SECONDS,
    sourceName,
    sourceNumber,
    splitCitations,
    wasRewritten,
    type Conversation,
  } from './chat';

  let data = $state<Conversation | null>(null);
  let failed = $state('');
  let turnIndex = $state(0);

  const tl = new Timeline({
    duration: STAGES.length * STAGE_SECONDS,
    steps: STAGES.map((s) => s.label),
  });

  onMount(() => {
    loadData<Conversation>(LESSON, 'conversation')
      .then((loaded) => (data = loaded))
      .catch((error: Error) => (failed = error.message));
    return () => tl.destroy();
  });

  const turn = $derived(data ? data.turns[turnIndex] : null);

  function selectTurn(index: number) {
    turnIndex = index;
    tl.reset();
  }

  function reset() {
    selectTurn(0);
  }
</script>

<Piece
  id="chat-replay"
  title="One conversation, opened up"
  data="real"
  prompt="Step through turn 1, then open turn 2: “And in winter?” cannot be searched as typed."
  source="lessons/m13_capstones/c01_chat_with_your_documents/chat.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !data || !turn}
    <p class="status">Loading…</p>
  {:else}
    {@const conv = data}
    <Scene autoplay timeline={tl} ready={data !== null}>
      {#snippet children(timeline)}
        {@const step = timeline.step}
        <div class="replay">
          <FlowDiagram
            label="The five stages of one turn of the app"
            nodes={NODES}
            edges={EDGES}
            messages={MESSAGES}
            t={timeline.t}
            active={[STAGES[step].id]}
            done={STAGES.slice(0, step).map((s) => s.id)}
          />

          <div class="panel">
            {#if turnIndex > 0}
              <p class="history">
                Earlier in this conversation:
                {#each conv.turns.slice(Math.max(0, turnIndex - 2), turnIndex) as earlier, i (i)}
                  <span class="earlier">“{earlier.message}”</span>
                {/each}
              </p>
            {/if}

            <div class="row">
              <p class="tag">1 · the user typed</p>
              <p class="bubble is-user">{turn.message}</p>
            </div>

            {#if step >= 1}
              <div class="row">
                <p class="tag">2 · the question that is searched</p>
                {#if turnIndex === 0}
                  <p class="bubble is-plain">
                    {turn.question}
                    <span class="aside">First message: used as typed, no model call.</span>
                  </p>
                {:else if wasRewritten(turn)}
                  <p class="bubble is-model">
                    {turn.question}
                    <span class="aside">Rewritten by the model from the conversation.</span>
                  </p>
                {:else}
                  <p class="bubble is-plain">
                    {turn.question}
                    <span class="aside">The model returned it unchanged.</span>
                  </p>
                {/if}
              </div>
            {/if}

            {#if step >= 2}
              <div class="row">
                <p class="tag">
                  3 · two rankings of the {conv.n_chunks} chunks, fused: the {turn.hits.length} best go
                  on
                </p>
                <div class="rankings">
                  {#each [{ name: 'by meaning (vectors)', ids: turn.dense }, { name: 'by words (BM25)', ids: turn.keyword }] as ranking (ranking.name)}
                    <div class="ranking">
                      <p class="ranking-title">{ranking.name}</p>
                      <ol>
                        {#each ranking.ids as id (id)}
                          {@const chunk = conv.chunks[String(id)]}
                          {@const n = sourceNumber(turn, id)}
                          <li class:is-kept={n !== null}>
                            <span class="place">{chunk.headings}</span>
                            {#if n !== null}<span class="kept">source {n}</span>{/if}
                          </li>
                        {:else}
                          <li class="none">No chunk shares a word with the question.</li>
                        {/each}
                      </ol>
                    </div>
                  {/each}
                </div>
              </div>
            {/if}

            {#if step >= 3}
              <div class="row">
                <p class="tag">
                  4 · the prompt: instructions, {turn.sources.length} numbered sources, the question (about
                  {turn.prompt_tokens} tokens)
                </p>
                <ol class="sources">
                  {#each turn.sources as id, i (id)}
                    {@const chunk = conv.chunks[String(id)]}
                    <li class:is-cited={step >= 4 && turn.cited.includes(i + 1)}>
                      <span class="n">[{i + 1}]</span>
                      <span>
                        <span class="place">{sourceName(chunk.source)} · {chunk.headings}</span>
                        <span class="source-text">{chunk.text}</span>
                      </span>
                    </li>
                  {/each}
                </ol>
              </div>
            {/if}

            {#if step >= 4}
              <div class="row">
                <p class="tag">5 · the model’s answer, and the citation check</p>
                <p class="bubble is-answer">
                  {#each splitCitations(turn.answer) as part, i (i)}
                    {#if 'cite' in part}<span class="cite">
                        [{part.cite}]
                      </span>{:else}{part.text}{/if}
                  {/each}
                </p>
                <p class="check">
                  {#if turn.cited.length}
                    Cites source{turn.cited.length > 1 ? 's' : ''}
                    {turn.cited.join(', ')}.
                  {:else}
                    Cites no source.
                  {/if}
                  {#if turn.uncited.length}
                    {turn.uncited.length} sentence{turn.uncited.length > 1 ? 's' : ''} without a citation.
                  {/if}
                </p>
              </div>
            {/if}
          </div>
        </div>
      {/snippet}
    </Scene>
  {/if}

  {#snippet controls()}
    {#if data}
      <Segmented
        label="Turn"
        value={turnIndex}
        onchange={selectTurn}
        options={data.turns.map((_, i) => ({ value: i, label: String(i + 1) }))}
      />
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
  .panel {
    display: grid;
    gap: var(--sp-3);
    min-width: 0;
    min-height: 16rem;
    align-content: start;
  }
  .history {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-3);
    display: flex;
    flex-wrap: wrap;
    gap: 0 var(--sp-2);
  }
  .earlier {
    color: var(--text-2);
  }
  .row {
    display: grid;
    gap: 2px;
    min-width: 0;
  }
  .tag {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .bubble {
    margin: 0;
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--c-token);
    background: color-mix(in oklab, var(--c-token) 10%, transparent);
    font-family: var(--font-body);
    line-height: 1.5;
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .bubble.is-model {
    border-left-color: var(--c-tool);
    background: color-mix(in oklab, var(--c-tool) 12%, transparent);
  }
  .bubble.is-plain {
    border-left-color: var(--line-strong);
    background: none;
  }
  .bubble.is-answer {
    border-left-color: var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 10%, transparent);
  }
  .aside {
    display: block;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .rankings {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: var(--sp-4);
  }
  .ranking-title {
    margin: 0 0 var(--sp-1);
    color: var(--text-2);
  }
  .ranking ol,
  .sources {
    margin: 0;
    padding: 0;
    list-style: none;
    display: grid;
    gap: 2px;
  }
  .ranking ol {
    counter-reset: rank;
  }
  .ranking li {
    counter-increment: rank;
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 0 var(--sp-2);
    padding: 2px var(--sp-2);
    border: 1px solid transparent;
    border-radius: var(--r-chip);
    color: var(--text-2);
    min-width: 0;
  }
  .ranking li::before {
    content: counter(rank);
    color: var(--text-3);
    min-width: 1.2em;
  }
  .ranking li.none::before {
    content: '';
  }
  .ranking li.is-kept {
    border-color: var(--c-attention);
    background: color-mix(in oklab, var(--c-attention) 8%, transparent);
    color: var(--text);
  }
  .place {
    overflow-wrap: anywhere;
    min-width: 0;
  }
  .kept {
    font-size: var(--fs-00);
    color: var(--text);
    font-weight: 600;
    white-space: nowrap;
  }
  .sources li {
    display: grid;
    grid-template-columns: 2.2em minmax(0, 1fr);
    padding: var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  .sources li.is-cited {
    border-color: var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 8%, transparent);
  }
  .sources .place {
    display: block;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .source-text {
    display: block;
    font-family: var(--font-body);
    line-height: 1.5;
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .n {
    color: var(--text-3);
  }
  .cite {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 600;
    padding: 0 0.25em;
    border-radius: 2px;
    background: color-mix(in oklab, var(--c-prob) 30%, transparent);
  }
  .check {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  @media (max-width: 40rem) {
    .rankings {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
