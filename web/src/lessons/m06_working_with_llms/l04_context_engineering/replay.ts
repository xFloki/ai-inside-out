/**
 * Browser side of the context engineering lesson.
 *
 * The replay itself (which blocks are in the prompt at every call, under every
 * strategy) is computed in Python and loaded from replay.json. This file turns
 * it into what the piece draws: the blocks of a call laid out in token space,
 * the in-between frames of a transition, and the bill.
 *
 * Python: lessons/m06_working_with_llms/l04_context_engineering/{context,cost}.py
 */

export type BlockKind =
  'system' | 'tools' | 'user' | 'assistant' | 'tool_call' | 'tool_result' | 'summary';

export interface BlockInfo {
  kind: BlockKind;
  round: number;
  /** Tokens of the block as it was first sent (before any clearing). */
  tokens: number;
  text: string;
}

export interface Call {
  /** Index of the conversation event this call produced. */
  event: number;
  round: number;
  /** The prompt, in order: [block id, tokens in this call]. */
  blocks: [string, number][];
  prompt: number;
  output: number;
  fits: boolean;
  /** Tokens at the start of the prompt that the previous call also sent. */
  cached: number;
  /** [input, output] tokens of the extra call a compaction makes. */
  summary: [number, number] | null;
  note: string;
  facts: FactStatus[];
  /** Indexes of facts the recorded answer repeats but the context no longer holds. */
  blind: number[];
}

export type FactStatus = 'unsaid' | 'kept' | 'lost';

export interface Prices {
  input: number;
  output: number;
  cache_write: number;
  cache_read: number;
}

export interface StrategyReplay {
  label: string;
  calls: Call[];
  totals: {
    accepted: number;
    prompt_tokens: number;
    cached_tokens: number;
    dollars: number;
    dollars_cached: number;
    blind_calls: number;
  };
}

export interface Replay {
  model: string;
  window: number;
  reserve: number;
  keep_rounds: number;
  events: { kind: string; text: string }[];
  facts: string[];
  blocks: Record<string, BlockInfo>;
  strategies: Record<string, StrategyReplay>;
  prices: Record<string, Prices>;
  prices_read_on: string;
}

/** A block as drawn: where it starts and how wide it is, in tokens. */
export interface Segment {
  id: string;
  start: number;
  tokens: number;
  /** What is happening to it in this transition. */
  change: 'same' | 'entering' | 'leaving' | 'resized';
  /** True when a tool result has been replaced by its short placeholder. */
  cleared: boolean;
}

/**
 * The prompt of `current` laid out in token space, `progress` (0..1) of the way from
 * the prompt of `previous`. Blocks only in `previous` shrink to nothing where they
 * stood; blocks only in `current` grow from nothing; a block whose size changed
 * (a cleared tool result) slides between its two sizes.
 */
export function layout(
  previous: [string, number][],
  current: [string, number][],
  progress: number,
  original: Record<string, { tokens: number }> = {},
): Segment[] {
  const before = new Map(previous);
  const after = new Map(current);
  const order: string[] = [];
  let next = 0;
  for (const [id] of previous) {
    if (after.has(id)) {
      // Blocks that are new in `current` and come before this one go first.
      while (current[next][0] !== id) order.push(current[next++][0]);
      next++;
    }
    order.push(id);
  }
  while (next < current.length) order.push(current[next++][0]);

  const segments: Segment[] = [];
  let start = 0;
  for (const id of order) {
    const from = before.get(id) ?? 0;
    const to = after.get(id) ?? 0;
    const tokens = from + (to - from) * progress;
    const change = !before.has(id)
      ? 'entering'
      : !after.has(id)
        ? 'leaving'
        : from !== to
          ? 'resized'
          : 'same';
    const full = original[id]?.tokens ?? Math.max(from, to);
    const shown = progress < 1 ? from || to : to;
    segments.push({
      id,
      start,
      tokens,
      change,
      cleared: after.has(id) && shown < full && to < full,
    });
    start += tokens;
  }
  return segments;
}

const MILLION = 1_000_000;

/** Dollars for one call. Mirrors `cost` in cost.py. */
export function callCost(call: Call, prices: Prices, caching: boolean): number {
  const [summaryIn, summaryOut] = call.summary ?? [0, 0];
  const extra = summaryIn * prices.input + summaryOut * prices.output;
  const writes = call.output * prices.output;
  const reads = caching
    ? call.cached * prices.cache_read + (call.prompt - call.cached) * prices.cache_write
    : call.prompt * prices.input;
  return (reads + writes + extra) / MILLION;
}

/**
 * Running total after each call. A rejected call adds nothing, unless
 * `billRejected` asks what it would have cost in a window large enough to take it.
 */
export function runningCost(
  calls: Call[],
  prices: Prices,
  caching: boolean,
  billRejected = false,
): number[] {
  let total = 0;
  return calls.map((call) => {
    if (call.fits || billRejected) total += callCost(call, prices, caching);
    return total;
  });
}

/** Tokens sent so far, prompts of summary calls included, after each call (accepted calls only unless `billRejected`). */
export function runningTokens(calls: Call[], billRejected = false): number[] {
  let total = 0;
  return calls.map((call) => {
    if (call.fits || billRejected) total += call.prompt + (call.summary?.[0] ?? 0);
    return total;
  });
}
