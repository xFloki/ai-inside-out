<!--
  GraphWalk: the walk of one question, step by step. Things on the left, paragraphs on the
  right, and a line wherever a paragraph mentions a thing. The bars are the share of the time
  the walker spends on each.

    <GraphWalk client:visible />

  Everything comes from walks.json and methods.json (export.py). Only the corner of the graph
  around the answer is drawn; the numbers are those of the whole graph.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Scene, Select, Step, kindMix } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import {
    KIND_LABEL,
    LESSON,
    SOURCE_DIR,
    markQuote,
    place,
    visitsAt,
    type MethodsData,
    type WalksData,
  } from './graph';

  const FIRST = 'l04';
  const STEP_LABELS = ['Start', 'Step 1', 'Step 2', 'Step 3', 'Settled'];

  let methods = $state<MethodsData | null>(null);
  let walks = $state<WalksData | null>(null);
  let failed = $state('');
  let id = $state(FIRST);
  /** The paragraph being read, as a position in the drawing, or -1 for the first choice. */
  let reading = $state(-1);

  onMount(() => {
    Promise.all([loadData<MethodsData>(LESSON, 'methods'), loadData<WalksData>(LESSON, 'walks')])
      .then(([m, w]) => {
        methods = m;
        walks = w;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const question = $derived(methods?.questions.find((q) => q.id === id) ?? null);
  const walk = $derived(walks?.walks[id] ?? null);
  const options = $derived(
    (methods?.questions ?? [])
      .filter((q) => q.kind !== 'one')
      .sort((a, b) => (a.kind === b.kind ? 0 : a.kind === 'list' ? -1 : 1))
      .map((q) => ({ value: q.id, label: q.question, group: KIND_LABEL[q.kind] })),
  );

  let width = $state(960);
  /** On a phone the share goes under the name, so the rows are taller. */
  const narrow = $derived(width < 520);
  const ROW = $derived(narrow ? 62 : 46);

  const nThings = $derived(walk?.things.length ?? 0);
  const nChunks = $derived(walk?.chunks.length ?? 0);
  const rows = $derived(Math.max(nThings, nChunks));
  const topOf = (i: number, n: number) => ((rows - n) / 2 + i) * ROW;
  const middle = (node: number) =>
    node < nThings
      ? topOf(node, nThings) + (ROW - 6) / 2
      : topOf(node - nThings, nChunks) + (ROW - 6) / 2;

  /** One scale per column (named in its heading), fixed for the question, so the bars can be compared across steps. */
  const thingMax = $derived(
    walk ? Math.max(...walk.visits.flatMap((v) => v.slice(0, nThings))) : 1,
  );
  const chunkMax = $derived(walk ? Math.max(...walk.visits.flatMap((v) => v.slice(nThings))) : 1);

  const holds = (chunk: number) => question?.evidence.includes(chunk) ?? false;
  /** Read first: the last drawn paragraph that holds a fact, the hardest one to get. */
  const shown = $derived.by(() => {
    if (!walk || reading >= 0) return reading;
    const last = walk.chunks.findLastIndex((chunk) => holds(chunk));
    return Math.max(0, last);
  });
  const readChunk = $derived(walk && methods ? methods.chunks[walk.chunks[shown]] : null);
  const parts = $derived(readChunk && question ? markQuote(readChunk.text, question.quotes) : null);
  const foundBy = (method: 'graph' | 'hybrid' | 'rerank') =>
    question ? question.evidence.filter((c) => question.top[method].includes(c)).length : 0;
  /** Whether a drawn paragraph is still at zero after the first step. */
  const late = $derived(walk?.visits[1].slice(nThings).some((v) => v === 0) ?? false);
  const depth = $derived(question && methods ? methods.depth[question.kind] : 5);

  function reset() {
    id = FIRST;
    reading = -1;
  }
</script>

<Piece
  id="graph-walk"
  title="A walk from thing to paragraph"
  data="real"
  prompt={id === FIRST
    ? 'Press play. The walk reaches the last paragraph on the right, although it never names the boat.'
    : 'Press play and see which paragraphs the walk reaches. ✓ marks the ones that hold part of the answer.'}
  source={`${SOURCE_DIR}/graph_rag.py`}
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !walk || !question || !walks || !methods}
    <p class="status">Loading…</p>
  {:else}
    <p class="tag key">
      Lines join what is linked; the thick ones lead to the paragraph printed below. ✓ holds part of
      the answer.
    </p>
    <div class="facts">
      <p class="tag">The five facts closest to the question</p>
      <ul>
        {#each walk.facts as fact, i (i)}
          <li>
            <span class="thing">{fact.text[0]}</span>
            <span class="relation">{fact.text[1]}</span>
            <span class="thing">{fact.text[2]}</span>
          </li>
        {/each}
      </ul>
    </div>
    {#key id}
      <Scene duration={10} steps={STEP_LABELS}>
        {#snippet children(tl)}
          {@const now = visitsAt(walk.visits, tl.step, tl.stepT)}
          <div class="heads">
            <span class="tag">Things (full bar: {fmt(thingMax * 100, 0)}%)</span>
            <span class="tag">Paragraphs (full bar: {fmt(chunkMax * 100, 0)}%)</span>
          </div>
          <div
            class="stage"
            class:is-narrow={narrow}
            style:height="{rows * ROW}px"
            bind:clientWidth={width}
          >
            <svg
              class="arcs"
              style:height="{rows * ROW}px"
              viewBox={`0 0 24 ${rows * ROW}`}
              aria-hidden="true"
            >
              {#each walk.links.filter(([, b]) => b < nThings) as [a, b] (`${a}-${b}`)}
                <path
                  d={`M24 ${middle(a)}C${18 - 5 * Math.abs(a - b)} ${middle(a)} ${18 - 5 * Math.abs(a - b)} ${middle(b)} 24 ${middle(b)}`}
                  style:opacity={0.25 + 0.75 * Math.sqrt(Math.min(now[a], now[b]) / thingMax)}
                />
              {/each}
            </svg>
            <div class="column">
              {#each walk.things as thing, i (thing)}
                <div class="node" style:top="{topOf(i, nThings)}px" style:height="{ROW - 6}px">
                  <span
                    class="bar"
                    style:width="{(100 * now[i]) / thingMax}%"
                    style:background={kindMix('token', 0.35)}
                  ></span>
                  <span class="name" title={thing}>{thing}</span>
                  <span class="share">{fmt(now[i] * 100, 1)}%</span>
                </div>
              {/each}
            </div>
            <svg
              class="links"
              style:height="{rows * ROW}px"
              viewBox={`0 0 100 ${rows * ROW}`}
              preserveAspectRatio="none"
              aria-hidden="true"
            >
              {#each walk.links.filter(([a, b]) => a < nThings && b >= nThings) as [a, b] (`${a}-${b}`)}
                <path
                  d={`M0 ${middle(a)}C50 ${middle(a)} 50 ${middle(b)} 100 ${middle(b)}`}
                  class:is-read={b - nThings === shown}
                  style:opacity={0.2 + 0.8 * Math.sqrt(now[b] / chunkMax)}
                />
              {/each}
            </svg>
            <div class="column">
              {#each walk.chunks as chunk, i (chunk)}
                <button
                  type="button"
                  class="node is-chunk"
                  class:is-read={i === shown}
                  style:top="{topOf(i, nChunks)}px"
                  style:height="{ROW - 6}px"
                  aria-pressed={i === shown}
                  onclick={() => (reading = i)}
                >
                  <span
                    class="bar"
                    style:width="{(100 * now[nThings + i]) / chunkMax}%"
                    style:background={kindMix('prob', 0.35)}
                  ></span>
                  <span class="name">
                    {#if holds(chunk)}<span class="mark" title="Holds part of the answer">
                        ✓
                      </span>{/if}
                    {methods!.chunks[chunk].heading || methods!.chunks[chunk].title}
                  </span>
                  <span class="share">
                    {now[nThings + i] > 0 && now[nThings + i] < 0.0005
                      ? '<0.1'
                      : fmt(now[nThings + i] * 100, 1)}%
                  </span>
                </button>
              {/each}
            </div>
          </div>
        {/snippet}
        {#snippet caption()}
          <Step at={0}>
            The walker starts on the things of those five facts. No paragraph has been visited.
          </Step>
          <Step at={1}>
            Half of the time it jumps back to the start. The other half it follows a link, and every
            link of a thing is equally likely.
          </Step>
          <Step from={2} to={3}>
            {#if late}
              Each step reaches one link further. A paragraph that names none of the starting things
              can only be reached from here on.
            {:else}
              Every paragraph drawn here was reached at step 1. From now on the shares only shift a
              little.
            {/if}
          </Step>
          <Step at={4}>
            After 50 steps the shares no longer move. Paragraphs are ranked by them, and ✓ marks the
            ones that hold part of the answer.
          </Step>
        {/snippet}
      </Scene>
    {/key}
    {#if readChunk && parts}
      <div class="read">
        <p class="tag">
          {place(readChunk)}{walk.places[shown] ? ` · rank ${walk.places[shown]} once settled` : ''}
        </p>
        <p class="text">
          {parts.before}{#if parts.quote}<mark>{parts.quote}</mark>{/if}{parts.after}
        </p>
      </div>
    {/if}
  {/if}

  {#snippet readout()}
    {#if question}
      <Readout
        label={`found by the walk, first ${depth}`}
        value={`${foundBy('graph')} of ${question.evidence.length}`}
        kind="prob"
        large
      />
      <Readout
        label="hybrid search, reranked"
        value={`${foundBy('rerank')} of ${question.evidence.length}`}
      />
      <Readout
        label="hybrid search"
        value={`${foundBy('hybrid')} of ${question.evidence.length}`}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Select
      label="Question"
      bind:value={id}
      {options}
      width="34rem"
      onchange={() => (reading = -1)}
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    min-height: 20rem;
    display: grid;
    place-items: center;
    color: var(--inst-ink-3);
  }
  .tag {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--inst-ink-3);
  }
  .key {
    margin-bottom: var(--sp-3);
    font-family: var(--font-body);
  }
  .facts {
    margin-bottom: var(--sp-4);
  }
  .facts ul {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: var(--sp-1) 0 0;
    padding: 0;
    list-style: none;
    font-size: var(--fs-0);
  }
  .thing {
    color: var(--c-token);
  }
  .relation {
    color: var(--inst-ink-2);
  }
  .heads {
    display: grid;
    grid-template-columns: 24px minmax(0, 1fr) clamp(36px, 14%, 140px) minmax(0, 1fr);
    margin-bottom: var(--sp-1);
  }
  .heads span:first-child {
    grid-column: 2;
  }
  .heads span:last-child {
    grid-column: 4;
  }
  .stage {
    display: grid;
    grid-template-columns: 24px minmax(0, 1fr) clamp(36px, 14%, 140px) minmax(0, 1fr);
  }
  .arcs,
  .links {
    display: block;
    width: 100%;
    overflow: visible;
  }
  path {
    fill: none;
    stroke: var(--c-attention);
    stroke-width: 1.5;
    vector-effect: non-scaling-stroke;
  }
  path.is-read {
    stroke-width: 3;
  }
  .column {
    position: relative;
  }
  .node {
    position: absolute;
    left: 0;
    right: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-1);
    padding: 0 var(--sp-2);
    border: 1px solid var(--inst-edge);
    border-radius: var(--r-chip);
    background: none;
    color: var(--inst-ink);
    font-family: var(--font-body);
    font-size: var(--fs-00);
    line-height: 1.15;
    text-align: left;
    overflow: hidden;
  }
  .is-narrow .node {
    flex-direction: column;
    align-items: flex-start;
    justify-content: center;
    gap: 2px;
    padding: 0 6px;
  }
  .is-narrow .name {
    font-size: 12px;
  }
  .is-chunk {
    cursor: pointer;
  }
  .is-chunk.is-read {
    border-color: var(--inst-ink);
  }
  .bar {
    position: absolute;
    inset: 0 auto 0 0;
  }
  .name {
    position: relative;
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    overflow: hidden;
    overflow-wrap: anywhere;
  }
  .mark {
    color: var(--c-prob);
    font-weight: 700;
  }
  .share {
    position: relative;
    flex: none;
    font-family: var(--font-mono);
    font-size: 11px;
    font-variant-numeric: tabular-nums;
    color: var(--inst-ink-2);
  }
  .read {
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--inst-edge);
  }
  .text {
    font-family: var(--font-body);
    margin: var(--sp-1) 0 0;
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--inst-ink-2);
  }
  mark {
    background: none;
    color: var(--c-prob);
  }
</style>
