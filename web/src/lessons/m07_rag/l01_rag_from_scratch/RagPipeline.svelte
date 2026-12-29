<!--
  RagPipeline: one question followed through retrieval-augmented generation.

  Five views, one per stage: the question, its embedding, retrieval over the 100 chunks of
  the handbook, the prompt that is assembled, and the recorded answers with and without
  retrieval. The scene rests on a finished view at the start of every step; while a step
  plays, the next view builds up (see `sceneState` in pipeline.ts).

    <RagPipeline client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Button,
    Readout,
    Legend,
    ElementSize,
    kindMix,
    signMix,
    phase,
  } from '@kit';
  import { loadData, loadTensors, type Tensor } from '@core/data';
  import { clamp, easeInOut, easeOut } from '@core/math';
  import { fmt } from '@core/format';
  import { ArrivalTimeline } from './arrival-timeline';
  import {
    LESSON,
    VIEWS,
    OUTCOME_LABEL,
    excerpt,
    outcome,
    placeLabels,
    placeQuestionLabel,
    ranks,
    sceneState,
    splitPrompt,
    squash,
    wordCount,
    type ChunksFile,
    type Outcome,
    type QuestionsFile,
  } from './pipeline';

  const ID = 'rag-pipeline';
  const STEP_SECONDS = 3;
  const DEFAULT_QUESTION = 'q13';
  const OUTCOMES: Outcome[] = ['retrieved', 'missed', 'unanswerable'];

  let index = $state<ChunksFile | null>(null);
  let file = $state<QuestionsFile | null>(null);
  let tensors = $state<Record<string, Tensor> | null>(null);
  let failed = $state('');
  let questionId = $state(DEFAULT_QUESTION);
  let picked = $state<number | null>(null);
  let hovered = $state<number | null>(null);
  let tip = $state<{ x: number; y: number } | null>(null);

  const tl = new ArrivalTimeline({ duration: VIEWS.length * STEP_SECONDS, steps: VIEWS });
  const box = new ElementSize(900, 420);

  onMount(() => {
    Promise.all([
      loadData<ChunksFile>(LESSON, 'chunks'),
      loadData<QuestionsFile>(LESSON, 'questions'),
      loadTensors(LESSON, 'embeddings'),
    ])
      .then(([chunks, questions, embeddings]) => {
        index = chunks;
        file = questions;
        tensors = embeddings;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const ready = $derived(index !== null && file !== null && tensors !== null);
  const wide = $derived(box.width >= 700);
  const scene = $derived(sceneState(tl.position));
  const view = $derived(scene.view);
  const p = $derived(scene.progress);

  const traceIndex = $derived(
    file
      ? Math.max(
          0,
          file.questions.findIndex((q) => q.id === questionId),
        )
      : 0,
  );
  const trace = $derived(file ? file.questions[traceIndex] : null);
  const result = $derived(trace ? outcome(trace) : 'retrieved');
  const rankOf = $derived(trace ? ranks(trace.scores) : []);
  const relevant = $derived(new Set(trace?.relevant ?? []));
  const top = $derived(trace?.top ?? []);
  /** The best-ranked chunk that contains the evidence, when retrieval missed it. */
  const missedGold = $derived.by(() => {
    if (!trace || result !== 'missed') return null;
    return [...trace.relevant].sort((a, b) => rankOf[a] - rankOf[b])[0] ?? null;
  });
  const parts = $derived(trace ? splitPrompt(trace.prompt) : null);
  const promptWords = $derived(trace ? wordCount(trace.prompt) : 0);

  // ── Embed: the question's 384 numbers ────────────────────────────────
  const vector = $derived.by(() => {
    if (!tensors) return null;
    const dim = tensors.questions.shape[1];
    return tensors.questions.data.subarray(traceIndex * dim, (traceIndex + 1) * dim);
  });
  const vectorMax = $derived(vector ? Math.max(...Array.from(vector, Math.abs)) : 1);
  const cols = $derived(wide ? 48 : 24);
  const cell = $derived(clamp(Math.floor((box.width - 2) / cols), 8, 18));
  const rows = $derived(vector ? Math.ceil(vector.length / cols) : 0);
  const filled = $derived(
    vector ? (view > 1 ? vector.length : Math.floor(vector.length * phase(p, 0.08, 0.8))) : 0,
  );

  // ── Retrieve: the map ────────────────────────────────────────────────
  const PAD = 18;
  const mapW = $derived(wide ? Math.min(480, Math.floor(box.width * 0.5)) : box.width);
  const mapH = $derived(wide ? 300 : 210);
  const px = (x: number) => PAD + ((x + 1) / 2) * (mapW - 2 * PAD);
  const py = (y: number) => PAD + ((1 - y) / 2) * (mapH - 2 * PAD);
  const scoreRange = $derived.by(() => {
    if (!trace) return { lo: 0, hi: 1 };
    return { lo: Math.min(...trace.scores), hi: Math.max(...trace.scores) };
  });
  const strength = (score: number) =>
    Math.pow(clamp((score - scoreRange.lo) / (scoreRange.hi - scoreRange.lo || 1), 0, 1), 1.6);
  const queryIn = $derived(easeOut(phase(p, 0, 0.18)));
  const wash = $derived(phase(p, 0.12, 0.45));
  const linkAt = (i: number) => easeInOut(phase(p, 0.42 + i * 0.07, 0.62 + i * 0.07));
  const rowAt = (i: number) => phase(p, 0.5 + i * 0.07, 0.6 + i * 0.07);
  const goldIn = $derived(phase(p, 0.82, 0.95));
  const labels = $derived(
    trace && index
      ? placeLabels(
          top.map((id) => ({ x: px(index!.chunks[id].x), y: py(index!.chunks[id].y) })),
          { x: px(trace.x), y: py(trace.y) },
          { width: mapW, height: mapH },
        )
      : [],
  );
  /** The word "question" goes where it covers no rank, ring or link. */
  const questionLabel = $derived.by(() => {
    if (!trace || !index) return { x: 0, y: 0 };
    const at = (id: number) => ({ x: px(index!.chunks[id].x), y: py(index!.chunks[id].y) });
    return placeQuestionLabel(
      { x: px(trace.x), y: py(trace.y) },
      top.map(at),
      missedGold !== null ? [at(missedGold)] : [],
      { width: mapW, height: mapH },
      index.chunks.map((chunk) => at(chunk.id)),
      labels,
    );
  });
  const shown = $derived(picked ?? hovered ?? top[0] ?? null);
  const shownChunk = $derived(index && shown !== null ? index.chunks[shown] : null);
  const hoverDoc = $derived(index && hovered !== null ? index.chunks[hovered].doc : null);

  /** The last stage ends with the handbook's own words, so its button goes to the very end. */
  function goToStage(i: number) {
    if (i === VIEWS.length - 1) {
      tl.pause();
      tl.seek(tl.duration);
    } else tl.goToStep(i);
  }

  // ── Augment and generate ─────────────────────────────────────────────
  const excerptAt = (i: number) => easeOut(phase(p, 0.08 + i * 0.16, 0.26 + i * 0.16));
  const questionIn = $derived(easeOut(phase(p, 0.74, 0.86)));
  const typed = (text: string, from: number, to: number) =>
    text.slice(0, Math.floor(text.length * phase(p, from, to)));
  const checkIn = $derived(easeOut(phase(scene.check, 0.08, 0.4)));

  function choose(id: string) {
    questionId = id;
    picked = null;
    hovered = null;
  }

  /** Jump to the next question with this outcome and show its retrieval. */
  function jumpTo(kind: Outcome) {
    if (!file) return;
    const list = file.questions.filter((q) => outcome(q) === kind);
    const at = list.findIndex((q) => q.id === questionId);
    choose(list[(at + 1) % list.length].id);
    if (tl.step < 2) tl.goToStep(2);
  }

  function reset() {
    choose(DEFAULT_QUESTION);
    tl.reset();
  }

  function overDot(event: PointerEvent, id: number) {
    hovered = id;
    const frame = (event.currentTarget as SVGElement).ownerSVGElement!.getBoundingClientRect();
    tip = { x: event.clientX - frame.left, y: event.clientY - frame.top };
  }
</script>

<Piece
  id={ID}
  title="One question through the pipeline"
  data="real"
  prompt="Press play and follow the question to its answer. Then press “Show a miss” and step to 5, Generate: what does the model say when retrieval fails?"
  source="lessons/m07_rag/l01_rag_from_scratch/export.py"
  onreset={reset}
>
  <Scene timeline={tl} {ready}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !trace || !index || !file || !parts}
        <p class="status">Loading the handbook index…</p>
      {:else}
        <div class="rag" use:box.observe>
          <ol class="trail" aria-label="Stages of the pipeline">
            {#each VIEWS as name, i (name)}
              <li>
                <button
                  type="button"
                  class="stage-key"
                  class:is-done={i < view}
                  class:is-current={i === view}
                  aria-current={i === view ? 'step' : undefined}
                  onclick={() => goToStage(i)}
                >
                  <span class="stage-n">{i + 1}</span><span class="stage-name">{name}</span>
                </button>
              </li>
            {/each}
          </ol>

          <p class="question">
            <span class="tag">question · {trace.kind}</span>
            <span class="question-text">{trace.question}</span>
          </p>

          <div class="view" style:min-height={wide ? '396px' : '704px'}>
            {#if view === 0}
              <div class="index">
                <svg
                  class="index-map"
                  width={box.width}
                  height={wide ? 120 : 150}
                  role="img"
                  aria-label={`The ${index.chunks.length} chunks of the handbook as dots, before any question`}
                >
                  {#each index.chunks as c (c.id)}
                    <circle
                      cx={PAD + ((c.x + 1) / 2) * (box.width - 2 * PAD)}
                      cy={PAD + ((1 - c.y) / 2) * ((wide ? 120 : 150) - 2 * PAD)}
                      r="4"
                      fill={kindMix('vector', 0.55)}
                    />
                  {/each}
                </svg>
                <p class="lead">Before any question was asked, the handbook was indexed once:</p>
                <ol class="index-steps">
                  <li>
                    <span class="big">{index.documents.length}</span>
                    <span class="what"><span class="sw sw-token"></span>handbook pages</span>
                  </li>
                  <li>
                    <span class="big">{index.chunks.length}</span>
                    <span class="what">
                      <span class="sw sw-token"></span>chunks of {index.settings.chunk_size} words,
                      {index.settings.chunk_overlap} shared with the next
                    </span>
                  </li>
                  <li>
                    <span class="big">{index.chunks.length} × {index.embedder.dim}</span>
                    <span class="what">
                      <span class="sw sw-vector"></span>numbers: one vector per chunk
                    </span>
                  </li>
                </ol>
                <p class="lead">
                  The language model that will answer, {file.generator.model.split('/')[1]}, has
                  never seen this handbook. Skerra Station does not exist.
                </p>
              </div>
            {:else if view === 1}
              <div class="embed">
                <p class="lead">
                  <span class="chip-token">{trace.question}</span>
                  <span class="arrow" aria-hidden="true">→</span>
                  <span class="model">{index.embedder.model.split('/')[1]}</span>
                  <span class="arrow" aria-hidden="true">→</span>
                  <span>{filled} of {vector?.length ?? 0} numbers</span>
                </p>
                {#if vector}
                  <svg
                    class="strip"
                    width={cols * cell}
                    height={rows * cell}
                    role="img"
                    aria-label={`The question as a vector of ${vector.length} numbers, drawn as colored cells`}
                  >
                    {#each vector as value, i (i)}
                      <rect
                        x={(i % cols) * cell + 1}
                        y={Math.floor(i / cols) * cell + 1}
                        width={cell - 2}
                        height={cell - 2}
                        rx="2"
                        fill={i < filled ? signMix(value / vectorMax) : 'var(--surface-raised)'}
                      >
                        <title>dimension {i}: {fmt(value, 3)}</title>
                      </rect>
                    {/each}
                  </svg>
                  <p class="numbers">
                    [{Array.from(vector.subarray(0, wide ? 8 : 4), (v) => fmt(v, 3)).join(', ')}, …]
                  </p>
                  <p class="fine">
                    Each cell is one number: blue below zero, orange above. The vector has length 1,
                    and every chunk was turned into a vector of the same kind.
                  </p>
                {/if}
              </div>
            {:else if view === 2}
              <div class="retrieve" class:is-wide={wide}>
                <div class="map" style:width={`${mapW}px`}>
                  <svg
                    width={mapW}
                    height={mapH}
                    role="img"
                    aria-label={`Map of the ${index.chunks.length} chunks. The question is linked to the ${top.length} chunks with the highest similarity.`}
                    onpointerleave={() => {
                      hovered = null;
                      tip = null;
                    }}
                  >
                    {#each top as id, i (id)}
                      {@const c = index.chunks[id]}
                      {@const t = linkAt(i)}
                      <line
                        x1={px(trace.x)}
                        y1={py(trace.y)}
                        x2={px(trace.x + (c.x - trace.x) * t)}
                        y2={py(trace.y + (c.y - trace.y) * t)}
                        stroke="var(--c-attention)"
                        stroke-width="2"
                        stroke-linecap="round"
                        opacity={t > 0 ? 1 : 0}
                      />
                    {/each}
                    {#each index.chunks as c (c.id)}
                      {@const s = 0.35 + (0.2 + 0.8 * strength(trace.scores[c.id]) - 0.35) * wash}
                      <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
                      <circle
                        class="dot"
                        class:is-same-doc={hoverDoc === c.doc}
                        class:is-shown={shown === c.id}
                        cx={px(c.x)}
                        cy={py(c.y)}
                        r="4.5"
                        fill={kindMix('vector', s)}
                        onpointerenter={(event) => overDot(event, c.id)}
                        onpointermove={(event) => overDot(event, c.id)}
                        onclick={() => (picked = picked === c.id ? null : c.id)}
                      />
                    {/each}
                    {#each top as id, i (id)}
                      {@const c = index.chunks[id]}
                      {#if linkAt(i) >= 1}
                        <circle
                          class="ring"
                          cx={px(c.x)}
                          cy={py(c.y)}
                          r="7.5"
                          stroke="var(--c-attention)"
                        />
                      {/if}
                    {/each}
                    {#each trace.relevant as id (id)}
                      {@const c = index.chunks[id]}
                      <circle
                        class="ring is-gold"
                        cx={px(c.x)}
                        cy={py(c.y)}
                        r="11"
                        stroke="var(--text)"
                        opacity={goldIn}
                      />
                    {/each}
                    <g
                      transform={`translate(${px(trace.x)} ${py(trace.y)}) scale(${0.4 + 0.6 * queryIn})`}
                      opacity={queryIn}
                    >
                      <path
                        d="M0-9 9 0 0 9-9 0Z"
                        fill="var(--c-vector)"
                        stroke="var(--surface)"
                        stroke-width="2"
                      />
                    </g>
                    {#each top as id, i (id)}
                      {#if linkAt(i) >= 1}
                        <text
                          class="badge-n"
                          x={labels[i].x}
                          y={labels[i].y}
                          text-anchor="middle"
                          dominant-baseline="central"
                        >
                          {i + 1}
                        </text>
                      {/if}
                    {/each}
                    <text
                      class="q-label"
                      x={questionLabel.x}
                      y={questionLabel.y + 4}
                      text-anchor="middle"
                      opacity={queryIn}
                    >
                      question
                    </text>
                  </svg>
                  <p class="fine map-key">
                    <span class="key-ring"></span>retrieved
                    {#if trace.relevant.length > 0}
                      <span class="key-ring is-gold"></span>contains the answer
                    {/if}
                  </p>
                  <p class="fine">
                    The map squeezes 384 numbers into 2, so distances on it are approximate. The
                    ranking uses all 384.
                  </p>
                  {#if tip && hovered !== null}
                    {@const c = index.chunks[hovered]}
                    <div
                      class="tip"
                      style:left={`${clamp(tip.x + 12, 0, mapW - 190)}px`}
                      style:top={`${Math.max(0, tip.y - 44)}px`}
                    >
                      <strong>{c.title}</strong><br />
                      chunk {c.id} · score {fmt(trace.scores[c.id], 3)} · rank {rankOf[c.id]}
                    </div>
                  {/if}
                </div>

                <div class="ranked">
                  <p class="col-head">
                    {top.length} of {index.chunks.length} chunks, by cosine similarity
                  </p>
                  <ol class="rows">
                    {#each top as id, i (id)}
                      {@const c = index.chunks[id]}
                      <li style:opacity={rowAt(i)}>
                        <button
                          type="button"
                          class="row"
                          class:is-shown={shown === id}
                          onclick={() => (picked = picked === id ? null : id)}
                          onpointerenter={() => (hovered = id)}
                          onpointerleave={() => (hovered = null)}
                          onfocus={() => (hovered = id)}
                          onblur={() => (hovered = null)}
                        >
                          <span class="rank">{i + 1}</span>
                          <span class="row-head">
                            <span class="row-title">{c.title}</span>
                            {#if relevant.has(id)}<span class="evidence-tag">evidence</span>{/if}
                          </span>
                          <span class="bar">
                            <span style:width={`${clamp(trace.scores[id], 0, 1) * 100}%`}></span>
                          </span>
                          <span class="score">{fmt(trace.scores[id], 3)}</span>
                        </button>
                      </li>
                    {/each}
                    {#if missedGold !== null}
                      {@const c = index.chunks[missedGold]}
                      <li class="gap" style:opacity={goldIn} aria-hidden="true">⋮</li>
                      <li style:opacity={goldIn}>
                        <button
                          type="button"
                          class="row is-missed"
                          class:is-shown={shown === missedGold}
                          onclick={() => (picked = picked === missedGold ? null : missedGold)}
                        >
                          <span class="rank is-out">{rankOf[missedGold]}</span>
                          <span class="row-head">
                            <span class="row-title">{c.title}</span>
                            <span class="evidence-tag">evidence, not retrieved</span>
                          </span>
                          <span class="bar">
                            <span style:width={`${clamp(trace.scores[missedGold], 0, 1) * 100}%`}
                            ></span>
                          </span>
                          <span class="score">{fmt(trace.scores[missedGold], 3)}</span>
                        </button>
                      </li>
                    {/if}
                  </ol>
                  {#if result === 'unanswerable'}
                    <p class="fine" style:opacity={goldIn}>
                      No chunk answers this question. Retrieval returns its {top.length} nearest chunks
                      anyway: it ranks, it does not judge.
                    </p>
                  {/if}
                  {#if shownChunk}
                    {@const ex = excerpt(shownChunk.text, trace.evidence, wide ? 200 : 110)}
                    <p class="chunk-text" style:opacity={rowAt(0)}>
                      <span class="tag">chunk {shownChunk.id} · rank {rankOf[shownChunk.id]}</span>
                      {ex.clippedStart ? '… ' : ''}{ex.before}{#if ex.hit}<mark>
                          {ex.hit}
                        </mark>{/if}{ex.after}{ex.clippedEnd ? ' …' : ''}
                    </p>
                  {/if}
                </div>
              </div>
            {:else if view === 3}
              <div class="prompt-doc">
                <p class="sys"><span class="tag">system</span> {file.generator.system}</p>
                <p class="line">{parts.header}</p>
                {#each parts.excerpts as part, i (part.number)}
                  {@const ex = excerpt(part.text, trace.evidence, wide ? 200 : 80)}
                  {@const t = excerptAt(i)}
                  <p
                    class="slot"
                    style:opacity={t}
                    style:transform={`translateY(${(1 - t) * 14}px)`}
                  >
                    <span class="rank">{part.number}</span>
                    <span>
                      <strong>{part.title}:</strong>
                      {ex.clippedStart ? '… ' : ''}{ex.before}{#if ex.hit}<mark>
                          {ex.hit}
                        </mark>{/if}{ex.after}{ex.clippedEnd ? ' …' : ''}
                      <span class="fine-inline">({wordCount(part.text)} words)</span>
                    </span>
                  </p>
                {/each}
                <p class="line" style:opacity={questionIn}>
                  {parts.question}<br />{parts.instruction}
                </p>
              </div>
            {:else}
              <div class="answers" class:is-wide={wide}>
                <section class="card">
                  <h4><span class="sw sw-prob"></span>Without retrieval</h4>
                  <p class="how">
                    the same model, no excerpts. Its system prompt: “{file.generator
                      .closed_book_system}”
                  </p>
                  <p class="said">{typed(trace.answer_closed_book, 0.04, 0.5)}</p>
                </section>
                <section class="card">
                  <h4><span class="sw sw-prob"></span>With retrieval</h4>
                  <p class="how">the same model, given the prompt of stage 4</p>
                  <p class="said">{typed(trace.answer_rag, 0.4, 0.92)}</p>
                </section>
                <section class="card is-reference" style:opacity={checkIn}>
                  <h4><span class="sw sw-token"></span>What the handbook says</h4>
                  {#if trace.reference}
                    <p class="said">{trace.reference}</p>
                    <p class="how">
                      {#if result === 'missed'}
                        The chunk with this sentence was ranked {trace.gold_rank}, so the model
                        never saw it.
                      {:else}
                        The chunk with this sentence was retrieved at rank {trace.gold_rank}.
                      {/if}
                    </p>
                  {:else}
                    <p class="said">Nothing. The handbook does not contain this.</p>
                    <p class="how">The honest answer is to say so.</p>
                  {/if}
                </section>
              </div>
            {/if}
          </div>
        </div>
      {/if}
    {/snippet}
    {#snippet caption()}
      {#if trace && index && file}
        {#if view === 0}
          <p class="note">
            A question arrives. The handbook is already cut into chunks, and every chunk is stored
            as a vector.
          </p>
        {:else if view === 1}
          <p class="note">
            The embedding model that indexed the chunks turns the question into
            {index.embedder.dim} numbers. Text with a similar meaning gets a similar vector.
          </p>
        {:else if view === 2}
          <p class="note">
            A chunk's score is the dot product of its vector with the question's. The
            {top.length} highest scores are retrieved.
            {#if result === 'retrieved'}
              {#if trace.relevant.length > 1}
                {trace.relevant.length} chunks contain the answer; the best is ranked {trace.gold_rank}.
              {:else}
                The chunk with the answer is ranked {trace.gold_rank}.
              {/if}
            {:else if result === 'missed'}
              The chunk with the answer is ranked {trace.gold_rank}, so it is left out.
            {:else}
              Nothing in the handbook answers this question, and retrieval cannot tell.
            {/if}
          </p>
        {:else if view === 3}
          <p class="note">
            The {top.length} chunks are pasted above the question. These {promptWords} words are all the
            model will see of the handbook (excerpts are shortened here).
          </p>
        {:else}
          <p class="note">
            {file.generator.model.split('/')[1]} answers twice, at temperature 0. Its words are shown
            as recorded.
            {#if scene.check > 0}Compare both with the handbook.{/if}
          </p>
        {/if}
      {/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if trace}
      <Readout
        label="evidence"
        value={view < 2
          ? '–'
          : result === 'unanswerable'
            ? 'none exists'
            : result === 'missed'
              ? `rank ${trace.gold_rank}, missed`
              : `rank ${trace.gold_rank}`}
        kind="attention"
      />
      <Readout
        label="top score"
        value={view < 2 ? '–' : fmt(trace.scores[top[0]], 3)}
        kind="attention"
      />
      <Readout label="prompt" value={view < 3 ? '–' : `${promptWords} words`} kind="token" />
      <Legend
        items={[
          { kind: 'token', label: 'text' },
          { kind: 'vector', label: 'vectors' },
          { kind: 'attention', label: 'retrieved', mark: 'line' },
          { kind: 'prob', label: 'generated' },
        ]}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if file}
      <label class="picker">
        <span class="picker-label">Question</span>
        <select value={questionId} onchange={(event) => choose(event.currentTarget.value)}>
          {#each OUTCOMES as kind (kind)}
            <optgroup label={OUTCOME_LABEL[kind]}>
              {#each file.questions.filter((q) => outcome(q) === kind) as q (q.id)}
                <option value={q.id}>{q.question}</option>
              {/each}
            </optgroup>
          {/each}
        </select>
      </label>
      <Button variant="quiet" onclick={() => jumpTo('missed')}>Show a miss</Button>
      <Button variant="quiet" onclick={() => jumpTo('unanswerable')}>Not in the handbook</Button>
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .rag {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    min-width: 0;
  }
  /* The page's prose styles reach into the piece; these win over them. */
  .rag p,
  .rag li,
  .rag h4 {
    margin: 0;
  }

  /* The five stages. */
  .trail {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: var(--sp-1);
  }
  .stage-key {
    width: 100%;
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    padding: var(--sp-1) var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: transparent;
    color: var(--text-3);
    font: inherit;
    font-size: var(--fs-00);
    cursor: pointer;
    min-width: 0;
  }
  .stage-key:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .stage-key.is-done {
    color: var(--text-2);
    border-color: var(--line-strong);
  }
  .stage-key.is-current {
    color: var(--text);
    border-color: var(--text);
    background: var(--surface-raised);
  }
  .stage-n {
    flex: none;
    font-variant-numeric: tabular-nums;
  }
  .stage-name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .question {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--c-token);
    background: var(--surface-raised);
    border-radius: 0 var(--r-ctl) var(--r-ctl) 0;
  }
  .question-text {
    font-family: var(--font-body);
    font-size: var(--fs-2);
    line-height: 1.3;
    color: var(--text);
  }
  .tag {
    font-size: var(--fs-00);
    color: var(--text-3);
  }

  .view {
    min-width: 0;
    display: flex;
    flex-direction: column;
  }
  .lead {
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text-2);
    line-height: 1.5;
  }
  .fine {
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
    line-height: 1.45;
  }
  .sw {
    display: inline-block;
    width: 0.7em;
    height: 0.7em;
    border-radius: 2px;
    margin-right: 0.5em;
  }
  .sw-token {
    background: var(--c-token);
  }
  .sw-vector {
    background: var(--c-vector);
  }
  .sw-prob {
    background: var(--c-prob);
  }

  /* View 1: what was prepared. */
  .index {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
  }
  .index-steps {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr));
    gap: var(--sp-3);
  }
  .index-steps li {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
  }
  .big {
    font-size: var(--fs-4);
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  .what {
    color: var(--text-2);
  }

  /* View 2: the question as a vector. */
  .embed {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
  }
  .embed .lead {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
  }
  .chip-token {
    padding: 2px var(--sp-2);
    border: 1px solid var(--c-token);
    border-radius: var(--r-chip);
    color: var(--text);
  }
  .model {
    padding: 2px var(--sp-2);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    color: var(--text);
  }
  .arrow {
    color: var(--text-3);
  }
  .strip {
    display: block;
    max-width: 100%;
  }
  .numbers {
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
    overflow-wrap: anywhere;
  }

  /* View 3: the map and the ranked list. */
  .retrieve {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    min-width: 0;
  }
  .retrieve.is-wide {
    flex-direction: row;
    gap: var(--sp-5);
    align-items: flex-start;
  }
  .map {
    position: relative;
    flex: none;
    max-width: 100%;
  }
  .map svg {
    display: block;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
  }
  .dot {
    stroke: var(--surface);
    stroke-width: 1.5;
    cursor: pointer;
  }
  .dot.is-same-doc {
    stroke: var(--text-2);
  }
  .dot.is-shown {
    stroke: var(--text);
    stroke-width: 2;
  }
  .ring {
    fill: none;
    stroke-width: 2;
    pointer-events: none;
  }
  .ring.is-gold {
    stroke-width: 1.5;
    stroke-dasharray: 3 3;
  }
  .badge-n,
  .q-label {
    font-size: var(--fs-00);
    fill: var(--text);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 3px;
    pointer-events: none;
  }
  .rag .map-key {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-2);
    margin-top: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .key-ring {
    width: 11px;
    height: 11px;
    border-radius: 50%;
    border: 2px solid var(--c-attention);
  }
  .key-ring.is-gold {
    border: 1.5px dashed var(--text);
    margin-left: var(--sp-2);
  }
  .tip {
    position: absolute;
    width: 190px;
    padding: var(--sp-1) var(--sp-2);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    color: var(--text);
    font-size: var(--fs-00);
    line-height: 1.35;
    pointer-events: none;
  }
  .ranked {
    flex: 1 1 0;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
  }
  .col-head {
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .rows {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 3px;
  }
  .gap {
    color: var(--text-3);
    padding-left: var(--sp-2);
    line-height: 1;
  }
  .row {
    width: 100%;
    display: grid;
    grid-template-columns: 1.6rem minmax(0, 1fr) auto;
    grid-template-rows: auto auto;
    column-gap: var(--sp-2);
    row-gap: 2px;
    align-items: center;
    padding: var(--sp-1) var(--sp-2);
    border: 1px solid transparent;
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font: inherit;
    text-align: left;
    cursor: pointer;
  }
  .row:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .row.is-shown {
    border-color: var(--line-strong);
  }
  .row.is-missed {
    background: transparent;
    border: 1px dashed var(--line-strong);
  }
  .rank {
    grid-row: 1 / span 2;
    display: inline-grid;
    place-items: center;
    width: 1.5rem;
    height: 1.5rem;
    border-radius: 50%;
    border: 2px solid var(--c-attention);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    color: var(--text);
    flex: none;
  }
  .rank.is-out {
    border-color: var(--text-3);
    border-style: dashed;
  }
  .row-title {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .evidence-tag {
    font-size: var(--fs-00);
    color: var(--text);
    border: 1px dashed var(--text);
    border-radius: var(--r-chip);
    padding: 0 var(--sp-1);
    white-space: nowrap;
  }
  .row .bar {
    grid-column: 2;
    grid-row: 2;
    height: 6px;
    border-radius: 3px;
    background: var(--grid-strong);
    overflow: hidden;
  }
  .row .bar span {
    display: block;
    height: 100%;
    border-radius: 3px;
    background: var(--c-attention);
  }
  .score {
    grid-column: 3;
    grid-row: 2;
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
    font-size: var(--fs-00);
  }
  .row-head {
    grid-column: 2 / 4;
    grid-row: 1;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-2);
    min-width: 0;
  }
  .chunk-text {
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.45;
    color: var(--text-2);
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--c-token);
  }
  .chunk-text .tag {
    display: block;
    font-family: var(--font-mono);
  }
  mark {
    background: color-mix(in oklab, var(--c-token) 30%, transparent);
    color: var(--text);
    border-radius: 2px;
    padding: 0 1px;
  }

  /* View 4: the prompt. */
  .prompt-doc {
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    padding: var(--sp-3) var(--sp-4);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    font-size: var(--fs-0);
    line-height: 1.45;
    color: var(--text);
  }
  .sys {
    color: var(--text-2);
  }
  .slot {
    display: grid;
    grid-template-columns: 1.6rem minmax(0, 1fr);
    column-gap: var(--sp-2);
    padding: var(--sp-1) var(--sp-2);
    border-left: 3px solid var(--c-token);
    background: var(--surface-raised);
    color: var(--text-2);
  }
  .slot strong {
    color: var(--text);
    font-weight: 600;
  }
  .slot .rank {
    grid-row: auto;
  }
  .fine-inline {
    color: var(--text-3);
    white-space: nowrap;
  }

  /* View 5: the answers. */
  .answers {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-3);
  }
  .answers.is-wide {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .answers.is-wide .is-reference {
    grid-column: 1 / -1;
  }
  .card {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    min-height: 7.5rem;
  }
  .card.is-reference {
    min-height: 0;
    background: transparent;
    border-style: dashed;
    border-color: var(--line-strong);
  }
  .card h4 {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  .how {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .said {
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text);
  }

  .note {
    margin: 0;
  }

  /* Controls. */
  .picker {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    min-width: 0;
    flex: 1 1 16rem;
    max-width: 30rem;
  }
  .picker-label {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .picker select {
    width: 100%;
    min-width: 0;
    height: 2rem;
    padding: 0 var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font: inherit;
    text-overflow: ellipsis;
  }
  .picker select:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }

  @media (max-width: 520px) {
    .stage-key {
      justify-content: center;
      padding: var(--sp-1);
    }
    .trail {
      display: flex;
    }
    .trail li {
      flex: 1 1 2rem;
    }
    .trail li:has(.is-current) {
      flex: 1 0 auto;
    }
    .stage-key:not(.is-current) .stage-name {
      display: none;
    }
    .row-head {
      flex-wrap: wrap;
    }
    .question-text {
      font-size: var(--fs-1);
    }
  }
</style>
