<!--
  ContextOverTime: what one model call is sent, call by call, under four memory policies.

  The data is a recorded seven-turn conversation (Qwen3-1.7B, a 1,024-token teaching
  window). Each step of the scene is one model call. The bar on top is the context that
  was sent, block by block, against the limit. The rows below keep the whole conversation
  in view: a block that is still sent is filled, a tool result that was cleared is hollow,
  and a block that is no longer sent stays as a dashed ghost.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Segmented, Readout, LineChart, Timeline, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import {
    LESSON,
    TOTAL_CALLS,
    describe,
    factsInContext,
    frames,
    reply,
    rows,
    widestRow,
    type Block,
    type Cell,
    type ContextFile,
  } from './context';

  const START_POLICY = 'keep_everything';
  const START_STEP = 7; // call 8: the first one that does not fit
  const SECONDS_PER_CALL = 1.5;

  const POLICY_LABELS: Record<string, string> = {
    keep_everything: 'Keep everything',
    sliding_window: 'Sliding window',
    clear_tool_results: 'Clear tool results',
    compaction: 'Compaction',
  };
  const VERDICTS = {
    failed: 'never asked',
    forgot: 'forgot, then invented',
    remembered: 'remembered',
  } as const;
  const CELL_NAMES: Record<Cell['kind'], string> = {
    system: 'system prompt and tool list',
    summary: 'summary written by the model',
    user: 'user message',
    call: 'tool call written by the model',
    tool: 'tool result',
    answer: 'answer written by the model',
  };

  let file = $state<ContextFile | null>(null);
  let failed = $state('');
  let policy = $state(START_POLICY);
  let picked = $state<string | null>(null);
  let hovered = $state<string | null>(null);

  const tl = new Timeline({ duration: TOTAL_CALLS * SECONDS_PER_CALL, steps: TOTAL_CALLS });
  tl.goToStep(START_STEP);

  onMount(() => {
    loadData<ContextFile>(LESSON, 'context')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const run = $derived(file?.runs.find((r) => r.id === policy) ?? null);
  const all = $derived(run ? frames(run) : []);
  const frame = $derived(all[tl.step] ?? null);
  const table = $derived(run && frame && file ? rows(run, frame, file) : []);
  const widest = $derived(run && file ? widestRow(run, file) : 1);
  const hasFacts = $derived(run && frame && file ? factsInContext(run, frame, file) : false);
  const answer = $derived(run && frame ? reply(run, frame) : null);
  const isLast = $derived(tl.step === TOTAL_CALLS - 1);
  const story = $derived(run && file && frame ? describe(run, all, tl.step, file) : '');

  const cellsByKey = $derived(new Map(table.flatMap((row) => row.cells).map((c) => [c.key, c])));
  const shown = $derived(cellsByKey.get(hovered ?? picked ?? '') ?? null);

  const options = $derived(
    (file?.runs ?? []).map((r) => ({ value: r.id, label: POLICY_LABELS[r.id] ?? r.title })),
  );

  // Tokens sent per call. The chosen policy is the token line; the others are context.
  const series = $derived.by<LineSeries[]>(() => {
    if (!file) return [];
    const lines = file.runs.map((r) => ({
      name: POLICY_LABELS[r.id] ?? r.title,
      kind: r.id === policy ? ('token' as const) : ('neutral' as const),
      dashed: r.id !== policy,
      points: frames(r)
        .filter((f) => f.state !== 'ended')
        .map((f) => [f.call, f.tokens] as [number, number]),
    }));
    const limit = {
      name: 'limit',
      kind: 'neutral' as const,
      dashed: false,
      points: [
        [0.5, file.limit],
        [TOTAL_CALLS + 0.5, file.limit],
      ] as [number, number][],
    };
    return [
      limit,
      ...lines.sort((a, b) => Number(a.kind === 'token') - Number(b.kind === 'token')),
    ];
  });

  function blockClass(block: Block): string {
    return `is-${block.kind === 'assistant' ? 'answer' : block.kind}`;
  }

  function stateWord(cell: Cell): string {
    if (cell.state === 'sent') return `sent, ${cell.sentTokens} tokens`;
    if (cell.state === 'cleared') {
      return `cleared: ${cell.tokens} tokens became ${cell.sentTokens}`;
    }
    const summarized = table.some((row) => row.id === 'summary' && row.cells.length > 0);
    return summarized
      ? `no longer sent (${cell.tokens} tokens), replaced by the summary`
      : `no longer sent (${cell.tokens} tokens)`;
  }

  function where(cell: Cell): string {
    return cell.turn > 0 ? `turn ${cell.turn} · ${CELL_NAMES[cell.kind]}` : CELL_NAMES[cell.kind];
  }

  function reset() {
    policy = START_POLICY;
    picked = null;
    hovered = null;
    tl.goToStep(START_STEP);
  }
</script>

<Piece
  id="context-over-time"
  title="What one model call is sent, call by call"
  data="real"
  prompt="This conversation no longer fits at call 8. Pick a policy and step to call 13: does the model still know the budget and the helmet size?"
  source="lessons/m08_agents/l03_memory/record.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={file !== null}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !file || !run || !frame}
        <p class="status">Loading the recorded conversation…</p>
      {:else}
        <div class="layout">
          <section class="meter" aria-label="The context of this call against the limit">
            <p class="meter-head">
              <span>
                {frame.state === 'sent' ? 'Sent on' : 'Not sent:'} call {frame.call} of {TOTAL_CALLS}
              </span>
              <span class="meter-total" class:is-over={frame.tokens > file.limit}>
                {frame.tokens.toLocaleString('en-US')} of {file.limit} tokens
              </span>
            </p>
            <div class="bar" class:is-dead={frame.state === 'ended'} aria-hidden="true">
              <div class="bar-reserve" style:left={`${(file.limit / file.window) * 100}%`}></div>
              <div class="bar-blocks">
                {#each frame.blocks as block, i (i)}
                  <span
                    class={`seg ${blockClass(block)}`}
                    style:width={`${(block.tokens / file.window) * 100}%`}
                  ></span>
                {/each}
              </div>
              {#if frame.tokens > file.limit}
                <div
                  class="bar-over"
                  style:left={`${(file.limit / file.window) * 100}%`}
                  style:width={`${((frame.tokens - file.limit) / file.window) * 100}%`}
                ></div>
              {/if}
              <div class="bar-limit" style:left={`${(file.limit / file.window) * 100}%`}></div>
            </div>
            <p class="bar-scale" aria-hidden="true">
              <span>0</span>
              <span class="bar-scale-limit" style:left={`${(file.limit / file.window) * 100}%`}>
                limit {file.limit}
              </span>
              <span class="bar-scale-end">
                <span class="bar-scale-reply">reply</span>
                {file.window.toLocaleString('en-US')}
              </span>
            </p>
          </section>

          <p class="story" aria-live="polite">
            {story}
            {#if frame.state === 'sent' && isLast}
              The last question asks for the budget and the size. The answer: “{run.finalAnswer}”
            {/if}
          </p>

          <section class="rows" aria-label="Every message so far, and whether it is still sent">
            {#each table as row (row.id)}
              <div class="row" class:is-now={row.id === `turn-${frame.turn}`}>
                <span class="row-label">{row.label}</span>
                <div class="row-cells">
                  {#each row.cells as cell (cell.key)}
                    <button
                      type="button"
                      class={`cell is-${cell.kind} is-${cell.state}`}
                      class:has-facts={cell.facts}
                      class:is-picked={picked === cell.key}
                      style:width={`${(cell.tokens / widest) * 100}%`}
                      aria-label={`${where(cell)}: ${stateWord(cell)}${cell.facts ? '. Facts: it holds the budget and the size.' : ''}`}
                      aria-pressed={picked === cell.key}
                      onclick={() => (picked = picked === cell.key ? null : cell.key)}
                      onpointerenter={() => (hovered = cell.key)}
                      onpointerleave={() => (hovered = null)}
                      onfocus={() => (hovered = cell.key)}
                      onblur={() => (hovered = null)}
                    >
                      <span class="mark">
                        {#if cell.state === 'cleared'}
                          <span
                            class="rest"
                            style:width={`${(cell.sentTokens / cell.tokens) * 100}%`}
                          ></span>
                        {/if}
                        {#if cell.facts}<span class="tag">facts</span>{/if}
                      </span>
                    </button>
                  {/each}
                </div>
              </div>
            {/each}
          </section>

          <section class="detail" aria-live="polite">
            {#if shown}
              <p class="detail-head">{where(shown)} · {stateWord(shown)}</p>
              <div class="detail-text">{shown.text}</div>
            {:else if frame.state === 'sent' && answer}
              <p class="detail-head">
                The model's reply to call {frame.call}
                {answer.role === 'call' ? '(a tool call)' : '(an answer)'}
              </p>
              <div class="detail-text">{answer.text}</div>
            {:else}
              <p class="detail-head">
                The reply to call {all.find((f) => f.state === 'overflow')?.call}
              </p>
              <div class="detail-text">
                ContextOverflowError: {run.overflow?.tokens} tokens do not fit in {file.limit}
              </div>
            {/if}
            <p class="detail-hint">Hover or focus a block to read it. Click to keep it open.</p>
          </section>

          <section class="chart">
            <LineChart
              label="Tokens sent on each of the 13 model calls, for the four policies"
              {series}
              xLabel="model call"
              yLabel="tokens sent"
              xDomain={[0.5, TOTAL_CALLS + 0.5]}
              yDomain={[0, 1100]}
              height={160}
              legend="none"
              cursor={tl.step + 1}
              xFormat={(v) => String(Math.round(v))}
              oncursor={(x, dragging) => dragging && x !== null && tl.goToStep(Math.round(x) - 1)}
            />
            <p class="chart-note">
              <span><span class="key is-solid"></span>{POLICY_LABELS[policy]}</span>
              <span><span class="key is-dashed"></span>the other three</span>
              <span><span class="key is-flat"></span>the limit, {file.limit}</span>
            </p>
          </section>
        </div>

        <ul class="legend" aria-label="What the blocks mean">
          <li><span class="swatch is-system"></span>system and tools</li>
          <li><span class="swatch is-user"></span>user</li>
          <li><span class="swatch is-answer"></span>written by the model</li>
          <li><span class="swatch is-tool"></span>tool result</li>
          <li><span class="swatch is-summary"></span>summary</li>
          <li><span class="swatch is-tool is-cleared"></span>cleared</li>
          <li><span class="swatch is-gone"></span>no longer sent</li>
        </ul>
      {/if}
    {/snippet}

    {#snippet position()}
      <span class="where-n">call {tl.step + 1}/{TOTAL_CALLS}</span>
      {#if frame}<span class="where-label">turn {frame.turn}</span>{/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if run && frame && file}
      <Readout
        label="tokens"
        value={`${frame.tokens.toLocaleString('en-US')} / ${file.limit}`}
        kind={frame.tokens > file.limit ? 'grad' : 'token'}
        hint={frame.state === 'sent' ? 'sent' : 'did not fit'}
      />
      <Readout
        label="budget and size in the context"
        value={frame.state === 'sent' ? (hasFacts ? 'yes' : 'no') : 'nothing was sent'}
        kind={frame.state === 'sent' && hasFacts ? 'token' : 'grad'}
      />
      <Readout
        label="summary calls so far"
        value={String(
          table.some((r) => r.id === 'summary' && r.cells.length > 0) ? run.summaryCalls : 0,
        )}
        kind="prob"
      />
      <Readout
        label="last answer"
        value={run.verdict === 'failed' || isLast ? VERDICTS[run.verdict] : 'at call 13'}
        kind={run.verdict === 'remembered' ? 'prob' : 'grad'}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="When the context is full"
      bind:value={policy}
      {options}
      onchange={() => (picked = null)}
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    min-height: 20rem;
    display: grid;
    place-items: center;
    color: var(--text-2);
  }

  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr);
    grid-template-areas:
      'meter meter'
      'story story'
      'rows detail'
      'rows chart';
    gap: var(--sp-4) var(--sp-5);
    align-items: start;
  }
  .meter {
    grid-area: meter;
  }
  .rows {
    grid-area: rows;
  }
  .story {
    grid-area: story;
    margin: 0;
    min-height: 4.4em;
    max-width: 52rem;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text);
  }
  .detail {
    grid-area: detail;
  }
  .chart {
    grid-area: chart;
    min-width: 0;
  }
  @media (max-width: 820px) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      grid-template-areas: 'detail' 'chart' 'rows' 'meter' 'story';
    }
    .story {
      min-height: 7.4em;
    }
    .bar-scale-reply {
      display: none;
    }
    .detail-text {
      height: 5.5rem;
    }
  }

  /* ── the context of this call against the window ── */
  .meter-head {
    margin: 0 0 var(--sp-2);
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: var(--sp-1) var(--sp-3);
    color: var(--text-2);
  }
  .meter-total {
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .meter-total.is-over {
    text-decoration: underline;
    text-decoration-color: var(--c-grad);
    text-decoration-thickness: 2px;
    text-underline-offset: 3px;
  }
  .bar {
    position: relative;
    height: 1.75rem;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: var(--surface);
    overflow: hidden;
  }
  .bar.is-dead {
    opacity: 0.45;
  }
  .bar-blocks {
    position: absolute;
    inset: 0;
    display: flex;
  }
  .bar-reserve {
    position: absolute;
    top: 0;
    bottom: 0;
    right: 0;
    background: var(--surface-sunk);
  }
  /* The part that does not fit. */
  .bar-over {
    position: absolute;
    top: 0;
    bottom: 0;
    box-sizing: border-box;
    border: 3px solid var(--c-grad);
    border-left: 0;
    background: color-mix(in oklab, var(--c-grad) 35%, transparent);
  }
  .bar-limit {
    position: absolute;
    top: 0;
    bottom: 0;
    width: 2px;
    margin-left: -1px;
    background: var(--text);
  }
  .seg {
    flex: none;
    height: 100%;
    box-sizing: border-box;
    border-right: 2px solid var(--surface);
  }
  .bar-scale {
    position: relative;
    margin: var(--sp-1) 0 0;
    height: 1.2em;
    font-size: var(--fs-00);
    color: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .bar-scale-limit {
    position: absolute;
    transform: translateX(-100%);
    padding-right: var(--sp-2);
    color: var(--text-2);
    white-space: nowrap;
  }
  .bar-scale-end {
    position: absolute;
    right: 0;
  }

  /* ── fills shared by the bar, the rows and the legend ── */
  .is-system {
    --hue: var(--c-neutral);
  }
  .is-user {
    --hue: var(--c-token);
  }
  .is-answer,
  .is-call,
  .is-summary {
    --hue: var(--c-prob);
  }
  .is-tool,
  .is-cleared {
    --hue: var(--c-tool);
  }
  .seg,
  .swatch {
    background: color-mix(in oklab, var(--hue) 62%, var(--surface));
  }
  .seg.is-summary,
  .swatch.is-summary,
  .cell.is-summary.is-sent .mark {
    background: repeating-linear-gradient(
      135deg,
      color-mix(in oklab, var(--hue) 62%, var(--surface)) 0 4px,
      color-mix(in oklab, var(--hue) 22%, var(--surface)) 4px 8px
    );
  }
  .seg.is-cleared,
  .swatch.is-cleared {
    background: transparent;
    outline: 1.5px dashed var(--hue);
    outline-offset: -2px;
  }

  /* ── the conversation, one row per turn ── */
  .rows {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    min-width: 0;
  }
  .row {
    display: grid;
    grid-template-columns: 4.6rem minmax(0, 1fr);
    align-items: center;
    gap: var(--sp-2);
    min-height: 1.9rem;
  }
  .row-label {
    font-size: var(--fs-00);
    color: var(--text-3);
    white-space: nowrap;
  }
  .row.is-now .row-label {
    color: var(--text);
  }
  .row.is-now .row-label {
    font-weight: 600;
  }
  .row-cells {
    display: flex;
    min-width: 0;
    height: 1.9rem;
    border-bottom: 1px solid var(--grid);
  }
  .cell {
    flex: none;
    height: 100%;
    padding: 3px 2px 3px 0;
    border: 0;
    background: none;
    cursor: pointer;
    min-width: 6px;
  }
  .cell:focus-visible {
    outline: none;
  }
  .mark {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 100%;
    height: 100%;
    box-sizing: border-box;
    border-radius: 3px;
    border: 1.5px solid var(--hue);
    background: color-mix(in oklab, var(--hue) 62%, var(--surface));
    overflow: hidden;
  }
  .cell.is-cleared .mark {
    background: transparent;
    border-style: dashed;
    justify-content: flex-start;
  }
  .cell.is-gone .mark {
    background: transparent;
    border: 1.5px dashed color-mix(in oklab, var(--hue) 45%, var(--surface));
  }
  .rest {
    display: block;
    height: 100%;
    min-width: 3px;
    background: color-mix(in oklab, var(--hue) 62%, var(--surface));
  }
  .tag {
    position: relative;
    padding: 1px 5px;
    border-radius: 3px;
    background: var(--surface);
    font-size: var(--fs-00);
    line-height: 1.2;
    color: var(--text);
  }
  .cell.is-gone .tag {
    color: var(--text-3);
    text-decoration: line-through;
  }
  .cell.has-facts.is-sent .mark {
    box-shadow: 0 0 0 2px var(--text);
  }
  .cell:hover .mark,
  .cell:focus-visible .mark,
  .cell.is-picked .mark {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }

  /* ── the text of one block, or the model's reply ── */
  .detail {
    min-width: 0;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: var(--surface-raised);
  }
  .detail-head {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .detail-text {
    margin: 0;
    padding: 0;
    border: 0;
    border-radius: 0;
    background: none;
    height: 7.5rem;
    overflow: auto;
    font: inherit;
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .detail-hint {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-00);
    color: var(--text-3);
  }

  .chart-note {
    margin: var(--sp-1) 0 0;
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .chart-note > span {
    display: inline-flex;
    align-items: center;
    gap: 0.5em;
    white-space: nowrap;
  }
  .key {
    display: inline-block;
    width: 1.4rem;
    height: 0;
    border-top: 2px solid var(--c-token);
  }
  .key.is-dashed {
    border-top: 2px dashed var(--c-neutral);
  }
  .key.is-flat {
    border-top: 2px solid var(--c-neutral);
  }

  .legend {
    list-style: none;
    margin: var(--sp-4) 0 0;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-1) var(--sp-4);
    font-size: var(--fs-00);
    line-height: 1.6;
    color: var(--text-2);
  }
  .legend li {
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
    margin: 0;
    padding: 0;
  }
  .swatch {
    display: inline-block;
    width: 0.9rem;
    height: 0.9rem;
    border-radius: 3px;
  }
  .swatch.is-gone {
    background: transparent;
    outline: 1.5px dashed var(--text-3);
    outline-offset: -2px;
  }
</style>
