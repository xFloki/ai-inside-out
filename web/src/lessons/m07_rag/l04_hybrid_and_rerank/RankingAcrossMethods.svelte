<!--
  RankingAcrossMethods: one question, four rankings of the same chunks, side by side.

  Columns are BM25, dense retrieval, reciprocal rank fusion and the cross-encoder rerank. A line
  follows each chunk from one column to the next; the gold chunk (the paragraph that holds the
  answer) is starred and its path is drawn in the attention color. Selecting a chunk shows its
  text and why BM25 and RRF scored it the way they did.

    <RankingAcrossMethods client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Button, Readout, Legend, BarList, ElementSize } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import {
    COLUMNS,
    DEFAULT_QUESTION,
    LESSON,
    buildBoard,
    longLabel,
    rrfPart,
    shortLabel,
    type BoardCell,
    type Chunk,
    type ChunksFile,
    type QuestionKind,
    type RankedQuestion,
    type RankingsFile,
  } from './ranking';

  type Filter = 'all' | QuestionKind;

  const ROWS = 10;
  const ROW = 28;
  const HEAD = 24;
  const PARK_GAP = 14;
  const FILTERS: { value: Filter; label: string }[] = [
    { value: 'all', label: 'All' },
    { value: 'keyword', label: 'Keyword' },
    { value: 'paraphrase', label: 'Paraphrase' },
    { value: 'plain', label: 'Plain' },
    { value: 'unanswerable', label: 'No answer' },
  ];

  let rankings = $state<RankingsFile | null>(null);
  let chunks = $state<Chunk[]>([]);
  let failed = $state('');
  let filter = $state<Filter>('all');
  let questionId = $state(DEFAULT_QUESTION);
  /** Chunk the learner selected; null means "follow the gold chunk". */
  let picked = $state<number | null>(null);
  let board: HTMLDivElement | undefined = $state();

  const box = new ElementSize(880, 320);

  onMount(() => {
    Promise.all([
      loadData<RankingsFile>(LESSON, 'rankings'),
      loadData<ChunksFile>(LESSON, 'chunks'),
    ])
      .then(([r, c]) => {
        rankings = r;
        chunks = c.chunks;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const listed = $derived(
    rankings ? rankings.questions.filter((q) => filter === 'all' || q.kind === filter) : [],
  );
  const question = $derived<RankedQuestion | null>(
    rankings ? (rankings.questions.find((q) => q.id === questionId) ?? null) : null,
  );
  const layout = $derived(question ? buildBoard(question, ROWS) : { cells: [], links: [] });
  const selected = $derived(picked ?? question?.gold ?? layout.cells[0]?.chunk ?? null);
  const selectedChunk = $derived(selected !== null ? (chunks[selected] ?? null) : null);

  // Geometry in real pixels, so labels never scale with the drawing.
  const narrow = $derived(box.width < 620);
  const gap = $derived(narrow ? 18 : box.width < 860 ? 36 : 56);
  /** On a phone the cells have no room for the rank, so it stands once, in a gutter. */
  const gutter = $derived(narrow ? 20 : 0);
  const colW = $derived(
    Math.max(40, (box.width - gutter - gap * (COLUMNS.length - 1)) / COLUMNS.length),
  );
  const showScore = $derived(colW >= 170);
  const height = HEAD + (ROWS + 1) * ROW + PARK_GAP;
  const left = (column: number) => gutter + column * (colW + gap);
  const top = (slot: number) => HEAD + slot * ROW + (slot >= ROWS ? PARK_GAP : 0);
  const mid = (slot: number) => top(slot) + (ROW - 4) / 2;

  function linkPath(fromColumn: number, fromSlot: number, toSlot: number): string {
    const x0 = left(fromColumn) + colW;
    const x1 = left(fromColumn + 1);
    const bend = (x1 - x0) / 2;
    return `M${x0},${mid(fromSlot)} C${x0 + bend},${mid(fromSlot)} ${x1 - bend},${mid(toSlot)} ${x1},${mid(toSlot)}`;
  }

  /** Rank and score of a chunk in one method, as far as the export knows them. */
  function standing(q: RankedQuestion, column: (typeof COLUMNS)[number], chunk: number) {
    const position = q.top[column.id].findIndex(([c]) => c === chunk);
    if (position >= 0) return { rank: position + 1, score: q.top[column.id][position][1] };
    if (chunk === q.gold) return { rank: q.gold_rank[column.id], score: null };
    return { rank: null, score: null };
  }

  function rankText(rank: number | null, isGold: boolean, column: string): string {
    if (rank !== null) return `rank ${rank}`;
    if (!isGold) return 'not in the top 10';
    return column === 'rerank' || column === 'rrf' ? 'not in the fused list' : 'not in its top 20';
  }

  function scoreText(column: string, score: number): string {
    return column === 'rrf' ? fmt(score, 4) : fmt(score, column === 'dense' ? 3 : 2);
  }

  function cellLabel(cell: BoardCell): string {
    const chunk = chunks[cell.chunk];
    if (!chunk) return '';
    if (cell.parked) {
      if (cell.rank === null) {
        if (narrow) return 'none';
        return cell.column < 2 ? 'gold: not in its top 20' : 'gold: not in the fused list';
      }
      return narrow ? `# ${cell.rank}` : `gold: rank ${cell.rank}`;
    }
    return narrow ? shortLabel(chunk) : chunk.title;
  }

  function describe(cell: BoardCell): string {
    const chunk = chunks[cell.chunk];
    const where =
      cell.rank === null ? 'not returned' : `rank ${cell.rank} in ${COLUMNS[cell.column].label}`;
    const gold = cell.chunk === question?.gold ? ', the gold chunk' : '';
    return `${chunk ? longLabel(chunk) : 'chunk'}: ${where}${gold}`;
  }

  const breakdown = $derived.by(() => {
    if (!question || selected === null) return null;
    const row = question.top.bm25.findIndex(([chunk]) => chunk === selected);
    if (row < 0) return null;
    return question.bm25_terms.map((term, j) => ({
      label: term.term,
      value: question.bm25_contributions[row][j],
      note: term.df === 0 ? 'in no chunk' : `in ${term.df} of ${chunks.length} chunks`,
    }));
  });

  const fusion = $derived.by(() => {
    if (!question || !rankings || selected === null) return null;
    const row = question.top.rrf.findIndex(([chunk]) => chunk === selected);
    if (row < 0) return null;
    const [lexical, dense] = question.rrf_ranks[row];
    const k = rankings.rrf_k;
    return {
      lexical,
      dense,
      k,
      a: rrfPart(lexical, k),
      b: rrfPart(dense, k),
      rank: row + 1,
      score: question.top.rrf[row][1],
    };
  });

  function choose(id: string) {
    questionId = id;
    picked = null;
  }

  function setFilter(value: Filter) {
    filter = value;
    const first = rankings?.questions.find((q) => value === 'all' || q.kind === value);
    if (first && question && value !== 'all' && question.kind !== value) choose(first.id);
  }

  function move(delta: number) {
    if (listed.length === 0) return;
    const at = listed.findIndex((q) => q.id === questionId);
    choose(listed[(Math.max(0, at) + delta + listed.length) % listed.length].id);
  }

  // Arrow keys walk the board: up and down inside a column, left and right across columns.
  function onkeydown(event: KeyboardEvent, cell: BoardCell) {
    const step: Record<string, [number, number]> = {
      ArrowUp: [0, -1],
      ArrowDown: [0, 1],
      ArrowLeft: [-1, 0],
      ArrowRight: [1, 0],
    };
    const delta = step[event.key];
    if (!delta) return;
    event.preventDefault();
    const column = cell.column + delta[0];
    const inColumn = layout.cells.filter((c) => c.column === column);
    if (inColumn.length === 0) return;
    const order = inColumn.map((c) => c.slot);
    const at = delta[0] === 0 ? order.indexOf(cell.slot) + delta[1] : order.indexOf(cell.slot);
    const target = inColumn[Math.min(inColumn.length - 1, Math.max(0, at < 0 ? 0 : at))];
    picked = target.chunk;
    board
      ?.querySelector<HTMLButtonElement>(`[data-cell="${target.column}-${target.slot}"]`)
      ?.focus();
  }

  /** One tab stop for the whole board: the selected chunk's first cell. */
  const tabStop = $derived(
    layout.cells.find((cell) => cell.chunk === selected) ?? layout.cells[0] ?? null,
  );

  function reset() {
    filter = 'all';
    questionId = DEFAULT_QUESTION;
    picked = null;
  }
</script>

<Piece
  id="ranking-across-methods"
  title="One question, four rankings"
  data="real"
  prompt="Follow the starred chunk from left to right. Then switch the filter to Keyword and step through the questions: which of the two retrievers, BM25 or Dense, is already right?"
  source="lessons/m07_rag/l04_hybrid_and_rerank/export.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !rankings || !question}
    <p class="status">Loading the rankings…</p>
  {:else}
    <!-- Above the board: what is below it changes height with the question. -->
    <div class="pick">
      <Segmented label="Kind of question" value={filter} options={FILTERS} onchange={setFilter} />
      <label class="picker">
        <span class="picker-label">Question ({listed.length})</span>
        <select value={questionId} onchange={(event) => choose(event.currentTarget.value)}>
          {#if !listed.some((q) => q.id === questionId)}
            <option value={questionId}>{question.question}</option>
          {/if}
          {#each listed as q (q.id)}
            <option value={q.id}>{q.question}</option>
          {/each}
        </select>
      </label>
      <div class="stepper">
        <Button variant="quiet" onclick={() => move(-1)}>Previous</Button>
        <Button variant="quiet" onclick={() => move(1)}>Next</Button>
      </div>
    </div>

    <div class="ask">
      <p class="question">
        <span class="kind">{question.kind === 'unanswerable' ? 'no answer' : question.kind}</span>
        {question.question}
      </p>
      <p class="answer">
        {#if question.answer}
          Reference answer: {question.answer}
        {:else}
          The handbook does not say. Every method still returns its ten best chunks.
        {/if}
      </p>
    </div>

    {#if narrow}
      <p class="cell-key">
        Rows are ranks. A cell names page·paragraph: 06·2 is paragraph 2 of handbook page 6. Tap one
        to read it.
      </p>
    {/if}
    <div class="board" bind:this={board} use:box.observe style:height={`${height}px`}>
      <svg width={box.width} {height} aria-hidden="true">
        <line
          x1="0"
          x2={box.width}
          y1={top(ROWS) - PARK_GAP / 2 - 2}
          y2={top(ROWS) - PARK_GAP / 2 - 2}
          stroke="var(--grid-strong)"
          stroke-dasharray="2 4"
        />
        {#if narrow}
          {#each { length: ROWS } as _, slot (slot)}
            <text class="gutter" x={gutter - 6} y={mid(slot) + 4} text-anchor="end">
              {slot + 1}
            </text>
          {/each}
        {/if}
        {#each layout.links as link (`${link.fromColumn}-${link.chunk}`)}
          {@const isGold = link.chunk === question.gold}
          {@const isOn = link.chunk === selected}
          <path
            d={linkPath(link.fromColumn, link.fromSlot, link.toSlot)}
            fill="none"
            stroke={isGold ? 'var(--c-attention)' : isOn ? 'var(--text)' : 'var(--c-neutral)'}
            stroke-width={isGold || isOn ? 2 : 1.5}
            stroke-opacity={isGold || isOn ? 1 : 0.4}
            stroke-dasharray={link.parked ? '5 4' : undefined}
            stroke-linecap="round"
          />
        {/each}
      </svg>

      {#each COLUMNS as column, c (column.id)}
        <p class="col-head" style:left={`${left(c)}px`} style:width={`${colW}px`}>
          {narrow ? column.short : column.label}
        </p>
      {/each}

      {#each layout.cells as cell (`${cell.column}-${cell.slot}`)}
        {@const isGold = cell.chunk === question.gold}
        <button
          type="button"
          class="cell"
          class:is-gold={isGold}
          class:is-on={cell.chunk === selected}
          class:is-parked={cell.parked}
          class:is-narrow={narrow}
          style:left={`${left(cell.column)}px`}
          style:top={`${top(cell.slot)}px`}
          style:width={`${colW}px`}
          style:height={`${ROW - 4}px`}
          data-cell={`${cell.column}-${cell.slot}`}
          tabindex={tabStop && tabStop.column === cell.column && tabStop.slot === cell.slot
            ? 0
            : -1}
          aria-pressed={cell.chunk === selected}
          aria-label={describe(cell)}
          title={chunks[cell.chunk] ? longLabel(chunks[cell.chunk]) : undefined}
          onclick={() => (picked = cell.chunk)}
          onkeydown={(event) => onkeydown(event, cell)}
        >
          {#if !cell.parked}<span class="rank">{cell.rank}</span>{/if}
          {#if isGold}<span class="star" aria-hidden="true">★</span>{/if}
          <span class="name">{cellLabel(cell)}</span>
          {#if !narrow && !cell.parked && chunks[cell.chunk]}
            <span class="para">¶{chunks[cell.chunk].id.split('#')[1]}</span>
          {/if}
          {#if showScore && cell.score !== null && !cell.parked}
            <span class="score">{scoreText(COLUMNS[cell.column].id, cell.score)}</span>
          {/if}
        </button>
      {/each}
    </div>

    <p class="scale-note">
      {#if !narrow}¶2 is paragraph 2 of that handbook page, counted from 0.{/if}
      Below the dotted line: where the gold chunk is when a column's top {ROWS} does not show it. Scores
      in different columns are on different scales; only the order compares.
    </p>

    {#if selectedChunk && selected !== null}
      <div class="detail">
        <div class="text">
          <p class="where">
            {#if selected === question.gold}<span class="star" aria-hidden="true">★</span>{/if}
            {selectedChunk.title}{selectedChunk.heading ? ` › ${selectedChunk.heading}` : ''}
            <span class="id">
              ¶{selectedChunk.id.split('#')[1]}{narrow ? ` (${shortLabel(selectedChunk)})` : ''}
            </span>
            {#if selected === question.gold}<span class="tag">holds the answer</span>{/if}
          </p>
          <p class="body">{selectedChunk.text}</p>
        </div>

        <div class="why">
          <ul class="standings">
            {#each COLUMNS as column (column.id)}
              {@const s = standing(question, column, selected)}
              <li>
                <span class="m">{column.label}</span>
                <span class="r" class:is-missing={s.rank === null}>
                  {rankText(s.rank, selected === question.gold, column.id)}
                </span>
                <span class="s">{s.score !== null ? scoreText(column.id, s.score) : ''}</span>
              </li>
            {/each}
          </ul>

          {#if breakdown}
            <p class="sub">BM25: what each question word adds to this chunk's score</p>
            <BarList
              label="BM25 contribution of each query term for the selected chunk"
              items={breakdown}
              kind="token"
              max={Math.max(0.5, ...question.bm25_contributions.flat())}
              format={(v) => fmt(v, 2)}
              labelWidth="6.5rem"
            />
          {:else}
            <p class="sub">
              BM25 does not have this chunk in its top {ROWS}, so there is no word-by-word breakdown
              to show.
            </p>
          {/if}

          {#if fusion}
            <p class="sub">RRF: one share per list, from the rank alone</p>
            <p class="sum">
              <span class="frac">
                {#if fusion.lexical !== null}1 / ({fusion.k} + {fusion.lexical}){:else}0{/if}
              </span>
              +
              <span class="frac">
                {#if fusion.dense !== null}1 / ({fusion.k} + {fusion.dense}){:else}0{/if}
              </span>
              = {fmt(fusion.a, 4)} + {fmt(fusion.b, 4)} =
              <strong>{fmt(fusion.score, 4)}</strong>
            </p>
            <p class="sum-note">
              BM25 rank {fusion.lexical ?? 'none (not in its top 20)'}, dense rank
              {fusion.dense ?? 'none (not in its top 20)'}: fused rank {fusion.rank}.
            </p>
          {/if}
        </div>
      </div>
    {/if}
  {/if}

  {#snippet readout()}
    {#if question}
      {#if question.gold !== null}
        {#each COLUMNS as column (column.id)}
          <Readout
            label={`gold in ${column.short}`}
            value={question.gold_rank[column.id] === null
              ? 'missing'
              : `rank ${question.gold_rank[column.id]}`}
            kind="attention"
          />
        {/each}
      {:else}
        <Readout label="gold chunk" value="none exists" kind="attention" />
      {/if}
      <Legend
        items={question.gold !== null
          ? [
              { kind: 'attention', label: 'path of the gold chunk ★', mark: 'line' },
              { kind: 'neutral', label: 'other chunks', mark: 'line' },
            ]
          : [
              {
                kind: 'neutral',
                label: 'path of a chunk (bright: the selected one)',
                mark: 'line',
              },
            ]}
      />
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
  .ask {
    margin-bottom: var(--sp-4);
  }
  .question {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-2);
    line-height: var(--lh-tight);
    color: var(--text);
  }
  .kind {
    display: inline-block;
    margin-right: var(--sp-2);
    padding: 0.15em 0.5em;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
    vertical-align: 0.15em;
  }
  .answer {
    margin: var(--sp-1) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }

  .board {
    position: relative;
    width: 100%;
  }
  .board svg {
    position: absolute;
    inset: 0;
    display: block;
  }
  .gutter {
    fill: var(--text-2);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
  }
  .col-head {
    position: absolute;
    top: 0;
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-2);
    white-space: nowrap;
  }
  .cell {
    position: absolute;
    display: flex;
    align-items: center;
    gap: 0.4em;
    padding: 0 0.5em;
    font: inherit;
    font-size: var(--fs-00);
    line-height: 1;
    text-align: left;
    color: var(--text);
    background: color-mix(in oklab, var(--c-token) 12%, var(--surface));
    border: 1px solid transparent;
    border-radius: var(--r-chip);
    cursor: pointer;
    overflow: hidden;
  }
  .cell.is-narrow {
    padding: 0 0.3em;
    gap: 0.25em;
  }
  .cell:hover {
    border-color: var(--c-token);
  }
  .cell:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
    z-index: 1;
  }
  .cell.is-on {
    border-color: var(--text);
    background: color-mix(in oklab, var(--c-token) 30%, var(--surface));
  }
  .cell.is-gold {
    border-color: var(--c-attention);
  }
  .cell.is-gold.is-on {
    box-shadow: 0 0 0 1px var(--c-attention);
  }
  .cell.is-parked {
    background: transparent;
    border-style: dashed;
    color: var(--text-2);
  }
  .rank {
    flex: none;
    min-width: 1.3em;
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
    text-align: right;
  }
  .cell.is-narrow .rank {
    display: none;
  }
  .star {
    flex: none;
    color: var(--c-attention);
  }
  .name {
    flex: 0 1 auto;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .para {
    flex: none;
    color: var(--text-2);
  }
  .score {
    flex: none;
    margin-left: auto;
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
  }
  .cell.is-on .rank,
  .cell.is-on .score,
  .cell.is-on .para {
    color: var(--text);
  }
  .pick {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    gap: var(--sp-3);
    margin-bottom: var(--sp-4);
  }
  .stepper {
    display: flex;
    gap: var(--sp-2);
  }
  .cell-key {
    margin: 0 0 var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--text-2);
  }
  .scale-note {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-3);
  }

  .detail {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: var(--sp-5);
    margin-top: var(--sp-4);
    padding-top: var(--sp-4);
    border-top: 1px solid var(--line);
  }
  .where {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  .id {
    color: var(--text-3);
    font-weight: 400;
  }
  .tag {
    display: inline-block;
    margin-left: var(--sp-2);
    padding: 0.1em 0.45em;
    border: 1px solid var(--c-attention);
    border-radius: var(--r-chip);
    font-size: var(--fs-00);
    font-weight: 400;
    color: var(--text);
  }
  .body {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.55;
    color: var(--text);
  }
  .standings {
    list-style: none;
    margin: 0 0 var(--sp-3);
    padding: 0;
    font-size: var(--fs-00);
  }
  .standings li {
    display: grid;
    grid-template-columns: 6.5rem 1fr auto;
    gap: var(--sp-2);
    margin: 0;
    padding: 0.2em 0;
    border-bottom: 1px solid var(--grid);
  }
  .m {
    color: var(--text-2);
  }
  .r {
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .r.is-missing {
    color: var(--text-3);
  }
  .s {
    color: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .sub {
    margin: var(--sp-3) 0 var(--sp-2);
    font-family: var(--font-body);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-2);
  }
  .sum {
    margin: 0;
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  .frac {
    white-space: nowrap;
  }
  .sum-note {
    margin: var(--sp-1) 0 0;
    font-size: var(--fs-00);
    color: var(--text-3);
  }

  .picker {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    flex: 1 1 16rem;
    min-width: 0;
    max-width: 30rem;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .picker select {
    width: 100%;
    height: 2rem;
    padding: 0 var(--sp-2);
    font: inherit;
    color: var(--text);
    background: var(--surface-raised);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    text-overflow: ellipsis;
  }
  .picker select:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }

  @media (max-width: 44rem) {
    .detail {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
