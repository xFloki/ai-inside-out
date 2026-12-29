<!--
  The star piece of the lesson: the context window, call by call.

  One recorded support conversation is replayed under four strategies. Every step
  of the scene is one model call: the bar shows the prompt of that call, block by
  block, inside a window of 2,048 tokens. When the prompt no longer fits, the
  chosen strategy acts and the blocks it removes shrink away. Below the bar: what
  the model answers, which early facts are still in the context, and the bill.

  Everything drawn comes from replay.json (context.py and cost.py, with token
  counts and summaries recorded from Qwen3-1.7B).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    Toggle,
    Readout,
    Legend,
    LineChart,
    Tooltip,
    Timeline,
    ElementSize,
    phase,
    kindMix,
    kindVar,
    type LineSeries,
    type LineMarker,
  } from '@kit';
  import { loadData } from '@core/data';
  import { easeInOut } from '@core/math';
  import { fmt, fmtPct } from '@core/format';
  import {
    layout,
    runningCost,
    runningTokens,
    type BlockKind,
    type Call,
    type Replay,
    type Segment,
  } from './replay';

  const LESSON = 'm06_working_with_llms/l03_context_engineering';
  const CALLS = 19;
  const SECONDS_PER_CALL = 0.9;
  const ROW_H = 46;
  const NOTE_H = 24;
  const OVER_H = 18;
  const DEFAULT_PRICES = 'Claude Sonnet 5.6';

  const KIND_LABEL: Record<BlockKind, string> = {
    system: 'system prompt',
    tools: 'tool definitions',
    user: 'customer message',
    assistant: 'model answer',
    tool_call: 'tool call',
    tool_result: 'tool result',
    summary: 'summary',
  };
  const KIND_FILL: Record<BlockKind, string> = {
    system: kindMix('neutral', 0.5),
    tools: kindMix('tool', 0.38),
    user: kindVar('token'),
    assistant: kindVar('prob'),
    tool_call: kindMix('tool', 0.68),
    tool_result: kindVar('tool'),
    summary: kindMix('prob', 0.55),
  };

  /** The two blocks at the start of every prompt say what they are. */
  const PINNED: Partial<Record<BlockKind, string>> = { system: 'system', tools: 'tools' };

  // Kinds drawn with a muted fill, where a label needs light ink instead of dark.
  const DIM = new Set<BlockKind>(['system', 'tools', 'tool_call', 'summary']);

  let replay = $state<Replay | null>(null);
  let strategy = $state('keep_everything');
  let caching = $state(false);
  let priceList = $state(DEFAULT_PRICES);
  let hover = $state<{ segment: Segment; x: number; y: number } | null>(null);

  const tl = new Timeline({ duration: CALLS * SECONDS_PER_CALL, steps: CALLS });
  const box = new ElementSize(720, 120);

  onMount(async () => {
    replay = await loadData<Replay>(LESSON, 'replay');
  });

  const ready = $derived(replay !== null);
  const calls = $derived<Call[]>(replay?.strategies[strategy]?.calls ?? []);
  const window_ = $derived(replay?.window ?? 2048);
  const reserve = $derived(replay?.reserve ?? 256);
  const prices = $derived(replay?.prices[priceList] ?? null);

  // ── Where the scene is ──
  // State 0 is the context before the first message; state i is the prompt of call i.
  // During a step the bar moves from one state to the next.
  const moving = $derived(!tl.atEnd && tl.stepT > 0.001);
  const state_ = $derived(tl.atEnd ? CALLS : tl.step + (moving ? 1 : 0));
  const progress = $derived(moving ? easeInOut(phase(tl.stepT, 0, 0.6)) : 1);
  const call = $derived<Call | null>(state_ > 0 ? (calls[state_ - 1] ?? null) : null);

  const pinned = $derived<[string, number][]>(calls[0]?.blocks.slice(0, 2) ?? []);
  const blocksAt = (index: number): [string, number][] =>
    index <= 0 ? pinned : (calls[index - 1]?.blocks ?? pinned);
  const segments = $derived(
    replay ? layout(blocksAt(state_ - 1), blocksAt(state_), progress, replay.blocks) : [],
  );
  const tokenCount = (n: number) => Math.round(n).toLocaleString('en-US');
  const promptNow = $derived(segments.reduce((total, s) => total + s.tokens, 0));

  // ── Geometry: the tall row is the window; tokens past its end go on a thin second row.
  // The height is the same for every strategy, so the controls do not move. ──
  const TOP = 18;
  const barH = TOP + ROW_H + NOTE_H + OVER_H + 2;
  const rowY = (row: number) => (row === 0 ? TOP : TOP + ROW_H + NOTE_H);
  const tokenPx = $derived(box.width / window_);
  const limit = $derived(window_ - reserve);

  interface Part {
    key: string;
    segment: Segment;
    x: number;
    y: number;
    width: number;
    height: number;
  }
  const parts = $derived.by(() => {
    const out: Part[] = [];
    for (const segment of segments) {
      if (segment.tokens <= 0) continue;
      const end = segment.start + segment.tokens;
      for (let row = Math.floor(segment.start / window_); row * window_ < end; row++) {
        const from = Math.max(segment.start, row * window_);
        const to = Math.min(end, (row + 1) * window_);
        if (to <= from) continue;
        out.push({
          key: `${segment.id}:${row}`,
          segment,
          x: (from - row * window_) * tokenPx,
          y: rowY(row),
          width: (to - from) * tokenPx,
          height: row === 0 ? ROW_H : OVER_H,
        });
      }
    }
    return out;
  });

  // The label of a block that crosses the limit sits in the part before the limit.
  const labelRoom = (part: Part) =>
    rejected && part.x < limit * tokenPx
      ? Math.min(part.width, limit * tokenPx - part.x)
      : part.width;

  const kindOf = (id: string): BlockKind => replay?.blocks[id]?.kind ?? 'user';
  // Numbers and words belong to the call; only the bar moves between two calls.
  const promptSize = $derived(call?.prompt ?? promptNow);
  const rejected = $derived(call !== null && !call.fits);
  // The first call that could not be made. Everything after it is what would have happened.
  const stoppedAt = $derived(calls.findIndex((c) => !c.fits) + 1);

  // ── The bill ──
  const cents = (dollars: number) => `${fmt(dollars * 100, 2)}¢`;
  const billed = $derived(prices ? runningCost(calls, prices, caching) : []);
  const sent = $derived(runningTokens(calls));
  const unlimited = $derived(
    replay && prices
      ? runningCost(replay.strategies.keep_everything.calls, prices, caching, true)
      : [],
  );
  const billedNow = $derived(state_ > 0 ? (billed[state_ - 1] ?? 0) : 0);
  const sentNow = $derived(state_ > 0 ? (sent[state_ - 1] ?? 0) : 0);
  // Tokens of the conversation itself up to this call: what a person would call its length.
  const saidNow = $derived(
    replay && call
      ? replay.events
          .slice(0, call.event)
          .reduce((total, _, i) => total + (replay!.blocks[blockId(i)]?.tokens ?? 0), 0)
      : 0,
  );
  function blockId(event: number): string {
    return `e${String(event).padStart(2, '0')}`;
  }

  const series = $derived<LineSeries[]>([
    {
      name: 'everything, in a window with no limit',
      kind: 'neutral',
      dashed: true,
      points: unlimited.map((value, i) => [i + 1, value * 100] as [number, number]),
    },
    {
      name: replay?.strategies[strategy]?.label ?? '',
      kind: 'neutral',
      points: billed.map((value, i) => [i + 1, value * 100] as [number, number]),
    },
  ]);
  // A marker is labeled only when the word fits before the next marker (or the end).
  const markers = $derived.by<LineMarker[]>(() => {
    const out: LineMarker[] = [];
    const perCall = (box.width - 50) / (CALLS - 1);
    calls.forEach((c, i) => {
      const firstRejection = !c.fits && (i === 0 || calls[i - 1].fits);
      const word = firstRejection ? 'too long' : c.note ? c.note.split(' ')[0] : '';
      if (!word) return;
      out.push({ x: i + 1, label: word, kind: 'neutral' });
    });
    return out.map((marker, i) => {
      const room = ((out[i + 1]?.x ?? CALLS) - marker.x) * perCall;
      const width = marker.label.length * 7.2 + 9;
      const underCursor = state_ > marker.x && (state_ - marker.x) * perCall < width;
      return room >= width && !underCursor ? marker : { ...marker, label: '' };
    });
  });

  // ── Words ──
  const trigger = $derived(replay && call ? (replay.events[call.event - 1] ?? null) : null);
  const answer = $derived(replay && call ? replay.events[call.event] : null);
  const blindFacts = $derived(replay && call ? call.blind.map((i) => replay!.facts[i]) : []);

  function list(items: string[]): string {
    return items.length <= 1
      ? items.join('')
      : `${items.slice(0, -1).join(', ')} and ${items.at(-1)}`;
  }

  function onHover(event: PointerEvent, segment: Segment) {
    const frame = (event.currentTarget as SVGElement).ownerSVGElement!.getBoundingClientRect();
    hover = { segment, x: event.clientX - frame.left, y: event.clientY - frame.top };
  }

  function reset() {
    strategy = 'keep_everything';
    caching = false;
    priceList = DEFAULT_PRICES;
    tl.reset();
  }

  const strategyOptions = $derived(
    Object.entries(replay?.strategies ?? {}).map(([value, s]) => ({ value, label: s.label })),
  );
  const priceOptions = $derived(
    Object.keys(replay?.prices ?? {}).map((name) => ({
      value: name,
      label: name.replace('Claude ', ''),
    })),
  );
  const barLabel = $derived(
    call
      ? `Prompt of call ${state_}: ${tokenCount(call.prompt)} tokens in a window of ${tokenCount(window_)}, ${call.fits ? 'it fits' : 'too long'}.`
      : `Before the first message: ${tokenCount(promptNow)} tokens of system prompt and tool definitions.`,
  );
</script>

{#snippet costs(place: string)}
  {#if ready && prices}
    <div class={`chart ${place}`}>
      <LineChart
        label={`Cents billed so far after each call, for ${replay?.strategies[strategy].label} and for keeping everything in a window with no limit`}
        {series}
        xLabel="call"
        yLabel="cents billed so far"
        xDomain={[1, CALLS]}
        height={150}
        cursor={state_ > 0 ? state_ : null}
        {markers}
        xFormat={(value) => String(Math.round(value))}
        yFormat={(value) => `${fmt(value, 1)}¢`}
        legend="legend"
      />
    </div>
  {/if}
{/snippet}

<Piece
  id="context-window"
  title="The context window, call by call"
  data="real"
  prompt="Press play and watch the window fill until a prompt is too long. Then pick Sliding window and step to call 15."
  source="lessons/m06_working_with_llms/l03_context_engineering/context.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready} autoplay speeds>
    {#snippet children()}
      <div class="stage">
        <header class="head">
          <h4>{state_ === 0 ? 'Before the first message' : `The prompt of call ${state_}`}</h4>
          <p class="sum" class:is-rejected={rejected}>
            <b>{tokenCount(promptSize)}</b> prompt + {reserve} reserved
            {rejected ? '>' : '≤'}
            {tokenCount(window_)}
            {#if rejected}<span class="verdict">too long</span>{/if}
          </p>
        </header>

        <div class="bar" use:box.observe>
          <svg
            width={box.width}
            height={barH}
            role="img"
            aria-label={barLabel}
            onpointerleave={() => (hover = null)}
          >
            <rect
              class="track"
              x="0.5"
              y={TOP + 0.5}
              width={Math.max(0, box.width - 1)}
              height={ROW_H - 1}
              rx="4"
            />
            <rect
              class="reserve"
              x={limit * tokenPx}
              y="18.5"
              width={Math.max(0, reserve * tokenPx - 0.5)}
              height={ROW_H - 1}
              rx="4"
            />
            {#each parts as part (part.key)}
              <rect
                class="block"
                class:is-summary={kindOf(part.segment.id) === 'summary'}
                class:is-cleared={part.segment.cleared}
                x={part.x + 1}
                y={part.y + 1}
                width={Math.max(1, part.width - 2)}
                height={part.height - 2}
                rx="3"
                fill={KIND_FILL[kindOf(part.segment.id)]}
                opacity={part.segment.change === 'leaving' ? 1 - progress * 0.6 : 1}
                onpointermove={(event) => onHover(event, part.segment)}
              />
              {#if labelRoom(part) >= 46 && part.height === ROW_H && part.segment.change !== 'leaving'}
                <text
                  class="in-block"
                  class:is-dim={DIM.has(kindOf(part.segment.id))}
                  x={part.x + labelRoom(part) / 2}
                  y={part.y + ROW_H / 2 + 4}
                >
                  {PINNED[kindOf(part.segment.id)] && labelRoom(part) >= 92
                    ? PINNED[kindOf(part.segment.id)]
                    : ''}
                  {tokenCount(Math.round(part.segment.tokens))}
                </text>
              {/if}
            {/each}
            {#if rejected}
              <rect
                class="excess"
                x={limit * tokenPx}
                y={TOP + 1}
                width={Math.max(0, Math.min(promptNow, window_) - limit) * tokenPx}
                height={ROW_H - 2}
              />
            {/if}
            <line
              class="limit"
              x1={limit * tokenPx}
              x2={limit * tokenPx}
              y1="12"
              y2={TOP + ROW_H + 4}
            />
            {#if reserve * tokenPx >= 84}
              <text class="note" x={box.width} y="11" text-anchor="end">reserved {reserve}</text>
            {/if}
            <text class="note" x="0" y="11">0</text>
            <text class="note is-end" x={limit * tokenPx - 5} y="11" text-anchor="end">
              {tokenCount(limit)}
            </text>
            {#if rejected}
              <text class="note is-end" x="0" y={TOP + ROW_H + 17}>
                {box.width < 480
                  ? `the answer loses its room${promptNow > window_ ? '; past the end:' : ''}`
                  : `past ${tokenCount(limit)} the answer loses its room${promptNow > window_ ? '; below, the part past the end of the window' : ''}`}
              </text>
            {:else if caching && call}
              <line
                class="cached"
                x1="1"
                x2={Math.max(1, call.cached * tokenPx * progress)}
                y1={TOP + ROW_H + 4}
                y2={TOP + ROW_H + 4}
              />
              <text class="note" x="0" y={TOP + ROW_H + 19}>
                read from the cache: {tokenCount(call.cached)} of {tokenCount(call.prompt)}
              </text>
            {/if}
          </svg>
          <Tooltip x={hover?.x ?? 0} y={hover?.y ?? 0} visible={hover !== null} bound={box.width}>
            {#if hover && replay}
              {@const info = replay.blocks[hover.segment.id]}
              <strong>{KIND_LABEL[info.kind]}</strong>
              · {tokenCount(Math.round(hover.segment.tokens))} tokens{hover.segment.cleared
                ? ` (cleared, was ${tokenCount(info.tokens)})`
                : ''}
              <span class="tip-text">{info.text}</span>
            {/if}
          </Tooltip>
        </div>

        <div class="below">
          <section class="turn" aria-label="What the model answers in this call">
            {#if call && answer}
              {#if trigger}
                <p class="line">
                  <span class="who">{KIND_LABEL[trigger.kind as BlockKind] ?? trigger.kind}</span>
                  <span class="said">{trigger.text}</span>
                </p>
              {/if}
              <p class="line is-answer">
                <span class="who">
                  {rejected ? 'no answer' : KIND_LABEL[answer.kind as BlockKind]}
                </span>
                <span class="said">
                  {rejected
                    ? call!.prompt <= window_
                      ? `The application stops here: only ${window_ - call!.prompt} tokens are left for the answer.`
                      : 'The prompt alone is longer than the window.'
                    : answer.text}
                </span>
              </p>
              {#if blindFacts.length && !rejected}
                <p class="blind">
                  <span class="mark" aria-hidden="true"></span>
                  The recorded answer gives {list(blindFacts.map((f) => `the ${f}`))}. This prompt
                  no longer says {blindFacts.length === 1 ? 'that' : 'either'} in full, so a model that
                  sees only this prompt has to guess.
                </p>
              {/if}
            {:else}
              <p class="line">
                <span class="who">nothing yet</span>
                <span class="said">
                  The customer has not written. The system prompt and three tool definitions are
                  already in every prompt.
                </span>
              </p>
            {/if}
          </section>

          <section
            class="facts"
            aria-label="Facts said earlier, and whether the context still holds them"
          >
            <h4>Said earlier, still in the context?</h4>
            <ul>
              {#each replay?.facts ?? [] as fact, i (fact)}
                {@const status = call?.facts[i] ?? 'unsaid'}
                <li class={`is-${status}`}>
                  <span class="dot" aria-hidden="true"></span>
                  <span class="fact">{fact}</span>
                  <span class="status">
                    {status === 'kept' ? 'yes' : status === 'lost' ? 'gone' : 'not said yet'}
                  </span>
                </li>
              {/each}
            </ul>
          </section>
        </div>

        {@render costs('in-stage')}
      </div>
    {/snippet}

    {#snippet caption()}
      {#if !ready}
        Loading the recorded conversation…
      {:else if !call}
        Before anyone has written, {tokenCount(Math.round(promptNow))} tokens are already taken: the system
        prompt and the definitions of three tools. They are sent again with every call.
      {:else if rejected && state_ === stoppedAt}
        Call {state_}. The prompt is {tokenCount(call.prompt)} tokens. With {reserve} reserved for the
        answer it no longer fits in {tokenCount(window_)}, and nothing is ever removed, so the
        conversation ends here.
      {:else if rejected}
        Call {state_}. Still too long: {tokenCount(call.prompt)} tokens. The conversation ended at call
        {stoppedAt}, and this is how it would have grown.
      {:else if call.note.startsWith('dropped')}
        Call {state_}. The prompt would not fit, so the oldest
        {call.note.startsWith('dropped 1 ') ? 'round is' : 'rounds are'} dropped.
        {#if caching}
          Everything after the system prompt shifts, so none of it is read from the cache.
        {/if}
      {:else if call.note.startsWith('cleared')}
        Call {state_}. The prompt would not fit, so the oldest tool result is replaced by a short
        placeholder. The dialogue around it stays.
      {:else if call.note.startsWith('compacted') && call.summary}
        Call {state_}. The prompt would not fit, so the model first writes a summary of the old
        rounds: {call.note}. That is one extra call of {tokenCount(call.summary[0])} tokens.
      {:else if trigger?.kind === 'tool_result'}
        Call {state_}. A tool result of {tokenCount(
          replay?.blocks[blockId(call.event - 1)]?.tokens ?? 0,
        )}
        tokens joins the context, and the whole prompt is sent again:
        {tokenCount(call.prompt)} tokens.
      {:else}
        Call {state_}. The customer writes, and the whole prompt is sent: {tokenCount(call.prompt)}
        tokens to produce {tokenCount(call.output)}.
      {/if}
    {/snippet}

    {#snippet position()}
      call {state_}/{CALLS}
    {/snippet}
  </Scene>
  {@render costs('after-stage')}

  {#snippet readout()}
    <Readout label="this prompt" value={tokenCount(promptSize)} />
    <Readout label="said so far" hint="tokens" value={tokenCount(saidNow)} />
    <Readout label="sent so far" hint="tokens" value={tokenCount(sentNow)} />
    <Readout
      label="read from cache"
      value={!caching ? 'off' : call?.fits ? fmtPct(call.cached / call.prompt, 0) : '–'}
    />
    <Readout label="billed so far" value={cents(billedNow)} />
    <Legend
      items={[
        { kind: 'token', label: 'customer' },
        {
          kind: 'prob',
          label: strategy === 'compact' ? 'model (dashed outline: its summary)' : 'model',
        },
        { kind: 'tool', label: 'tools: definitions, calls, results' },
        { kind: 'neutral', label: 'system prompt' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented label="When the window is full" bind:value={strategy} options={strategyOptions} />
    <Toggle label="Prompt caching" bind:checked={caching} />
    <Segmented label="Price list" bind:value={priceList} options={priceOptions} />
  {/snippet}
</Piece>

<style>
  .stage {
    display: grid;
    gap: var(--sp-3);
    min-width: 0;
  }
  .head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: baseline;
    gap: 0 var(--sp-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  h4 {
    margin: 0;
    font: inherit;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    letter-spacing: 0;
    color: var(--text-2);
    font-variation-settings: normal;
  }
  .sum {
    margin: 0;
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
  }
  .sum b {
    color: var(--text);
    font-weight: 600;
  }
  .verdict {
    display: inline-block;
    white-space: nowrap;
    margin-left: var(--sp-2);
    padding: 0 var(--sp-2);
    border: 1px solid var(--c-grad);
    border-radius: var(--r-chip);
    color: var(--text);
  }

  .bar {
    position: relative;
    min-width: 0;
  }
  svg {
    display: block;
  }
  .track {
    fill: var(--surface-sunk);
    stroke: var(--line);
  }
  .reserve {
    fill: none;
    stroke: var(--text-3);
    stroke-dasharray: 3 3;
  }
  .block {
    stroke: var(--surface);
    stroke-width: 1;
  }
  .block.is-summary {
    stroke: var(--text);
    stroke-dasharray: 4 3;
    stroke-width: 1.5;
  }
  .block.is-cleared {
    fill-opacity: 0.35;
    stroke: var(--c-tool);
  }
  .excess {
    fill: var(--c-grad);
    fill-opacity: 0.45;
    stroke: var(--c-grad);
    stroke-width: 1.5;
    pointer-events: none;
  }
  .in-block {
    font-family: var(--font-mono);
    font-size: 11px;
    font-variant-numeric: tabular-nums;
    text-anchor: middle;
    fill: var(--surface);
    font-weight: 600;
    pointer-events: none;
  }
  .in-block.is-dim {
    fill: var(--text);
  }
  .limit {
    stroke: var(--text-2);
    stroke-width: 1.5;
  }
  .cached {
    stroke: var(--text-2);
    stroke-width: 3;
    stroke-linecap: round;
  }
  .note {
    font-family: var(--font-mono);
    font-size: 11px;
    fill: var(--text-3);
  }
  .note.is-end {
    fill: var(--text-2);
  }
  .tip-text {
    display: block;
    width: min(18rem, 60vw);
    margin-top: 0.25rem;
    white-space: normal;
    color: var(--text-2);
  }

  .below {
    display: grid;
    grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr);
    gap: var(--sp-4) var(--sp-5);
    align-items: start;
  }
  .turn {
    display: grid;
    gap: var(--sp-2);
    min-height: 7.5rem;
    align-content: start;
  }
  .line {
    margin: 0;
    display: grid;
    grid-template-columns: 8.5rem minmax(0, 1fr);
    gap: var(--sp-3);
    font-size: var(--fs-0);
    line-height: 1.45;
  }
  .who {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
    padding-top: 0.1rem;
  }
  .said {
    font-family: var(--font-body);
    color: var(--text-2);
    overflow-wrap: anywhere;
  }
  .is-answer .said {
    color: var(--text);
  }
  .blind {
    margin: 0;
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: var(--sp-2);
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--c-grad);
    border-radius: var(--r-chip);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.45;
    color: var(--text);
  }
  .mark {
    width: 0.6rem;
    height: 0.6rem;
    margin-top: 0.35rem;
    border-radius: 2px;
    background: var(--c-grad);
  }

  .facts ul {
    list-style: none;
    margin: var(--sp-2) 0 0;
    padding: 0;
    display: grid;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .facts li {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto;
    align-items: center;
    gap: var(--sp-2);
    margin: 0;
    line-height: 1.4;
    color: var(--text-2);
  }
  .dot {
    width: 0.6rem;
    height: 0.6rem;
    border-radius: 50%;
    border: 1.5px solid var(--text-3);
  }
  .is-kept .dot {
    background: var(--text-2);
    border-color: var(--text-2);
  }
  .is-lost .dot {
    border-radius: 2px;
    background: var(--c-grad);
    border-color: var(--c-grad);
  }
  .is-unsaid {
    color: var(--text-3);
  }
  .is-lost .status,
  .is-lost .fact {
    color: var(--text);
  }
  .is-lost .fact {
    text-decoration: line-through;
    text-decoration-color: var(--c-grad);
  }
  .status {
    font-variant-numeric: tabular-nums;
  }
  .chart {
    min-width: 0;
  }
  .after-stage {
    display: none;
  }

  @media (max-width: 640px) {
    .below {
      grid-template-columns: minmax(0, 1fr);
    }
    .line {
      grid-template-columns: minmax(0, 1fr);
      gap: 0;
    }
    .turn {
      min-height: 7rem;
    }
    /* On a phone the bar and the play controls must be on screen together. */
    .in-stage {
      display: none;
    }
    .after-stage {
      display: block;
      margin-top: var(--sp-5);
    }
  }
  /* The film is about the window. Without the chart, the readouts and the legend fit the frame. */
  :global(html.is-capture) .chart {
    display: none;
  }
</style>
