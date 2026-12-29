/**
 * What the "Memory" pieces draw, computed from the Python export
 * (web/public/data/m08_agents/l03_memory/context.json). No DOM in here, so
 * every picture is a pure function of the run and the step, and Vitest can
 * check it against the exported numbers.
 */

export const LESSON = 'm08_agents/l03_memory';

/** Every policy is drawn on the same axis: the 13 model calls of the seven-turn task. */
export const TOTAL_CALLS = 13;

export type BlockKind = 'system' | 'user' | 'assistant' | 'tool' | 'cleared' | 'summary';

/** One message of a context that was sent, with its real size in tokens. */
export interface Block {
  kind: BlockKind;
  tokens: number;
  /** Index into the run's `messages`. The system block and summaries have none. */
  ref?: number;
  /** Only on summaries: the text the model wrote. */
  text?: string;
}

export interface Call {
  turn: number;
  blocks: Block[];
  inputTokens: number;
}

export interface Message {
  role: 'user' | 'call' | 'tool' | 'assistant';
  turn: number;
  text: string;
}

export interface Run {
  id: string;
  title: string;
  takeaway: string;
  outcome: 'finished' | 'overflow';
  verdict: 'remembered' | 'forgot' | 'failed';
  finalAnswer: string;
  summaryCalls: number;
  messages: Message[];
  calls: Call[];
  overflow: { turn: number; blocks: Block[]; tokens: number } | null;
}

export interface Visit {
  system: string;
  messages: Message[];
  answer: string;
  memoryAfter: string;
  remembers: { budget: boolean; size: boolean };
}

export interface ContextFile {
  model: string;
  hardware: string;
  window: number;
  reserve: number;
  limit: number;
  system: string;
  summaryPrompt: string;
  clearedText: string;
  userTurns: string[];
  facts: { budget: string; size: string };
  runs: Run[];
  visits: { withoutMemory: Visit; first: Visit; second: Visit };
}

/** The state of the conversation at one position of the 13-call axis. */
export interface Frame {
  /** "sent": a real call. "overflow": the call that did not fit. "ended": after it. */
  state: 'sent' | 'overflow' | 'ended';
  /** 1-based number of the call on the shared axis. */
  call: number;
  turn: number;
  blocks: Block[];
  tokens: number;
}

/** One frame per call of the shared axis. A run that overflowed repeats its last picture. */
export function frames(run: Run): Frame[] {
  const out: Frame[] = run.calls.map((call, index) => ({
    state: 'sent',
    call: index + 1,
    turn: call.turn,
    blocks: call.blocks,
    tokens: call.inputTokens,
  }));
  if (run.overflow) {
    const { turn, blocks, tokens } = run.overflow;
    out.push({ state: 'overflow', call: out.length + 1, turn, blocks, tokens });
    while (out.length < TOTAL_CALLS) {
      out.push({ state: 'ended', call: out.length + 1, turn, blocks, tokens });
    }
  }
  return out;
}

/** Does this text carry both facts of the first message (the budget and the helmet size)? */
export function holdsFacts(text: string, facts: ContextFile['facts']): boolean {
  return text.includes(facts.budget) && new RegExp(`size ${facts.size}\\b`).test(text);
}

export type CellKind = 'system' | 'user' | 'call' | 'answer' | 'tool' | 'summary';

/** One block of the picture: a message of the conversation and what became of it. */
export interface Cell {
  key: string;
  kind: CellKind;
  /** "sent": in the context. "cleared": its content was blanked. "gone": no longer sent. */
  state: 'sent' | 'cleared' | 'gone';
  /** Size when it was first sent. Sets the width. */
  tokens: number;
  /** Size in this context: smaller when cleared, 0 when gone. */
  sentTokens: number;
  text: string;
  turn: number;
  /** True when the text holds the budget and the size. */
  facts: boolean;
}

export interface Row {
  id: string;
  label: string;
  cells: Cell[];
}

function cellKind(message: Message): CellKind {
  if (message.role === 'call') return 'call';
  if (message.role === 'assistant') return 'answer';
  return message.role;
}

/** The size each message had when it was first sent whole, by index in `messages`. */
export function originalTokens(run: Run): Map<number, number> {
  const sizes = new Map<number, number>();
  const all = [
    ...run.calls.map((call) => call.blocks),
    ...(run.overflow ? [run.overflow.blocks] : []),
  ];
  for (const blocks of all) {
    for (const block of blocks) {
      if (block.ref !== undefined && block.kind !== 'cleared' && !sizes.has(block.ref)) {
        sizes.set(block.ref, block.tokens);
      }
    }
  }
  return sizes;
}

/**
 * The picture for one frame: a row for the system block, a row for the summary
 * (when the run has one) and a row per turn. Messages that were said before this
 * call but are not in its context are kept in their row as "gone".
 */
export function rows(run: Run, frame: Frame, file: ContextFile): Row[] {
  const sizes = originalTokens(run);
  const byRef = new Map<number, Block>();
  let last = -1;
  for (const block of frame.blocks) {
    if (block.ref !== undefined) {
      byRef.set(block.ref, block);
      last = Math.max(last, block.ref);
    }
  }

  const system = frame.blocks.find((block) => block.kind === 'system');
  const out: Row[] = [
    {
      id: 'system',
      label: 'system',
      cells: system
        ? [
            {
              key: 'system',
              kind: 'system',
              state: 'sent',
              tokens: system.tokens,
              sentTokens: system.tokens,
              text: `${file.system}\n\n(plus the description of the read_file tool)`,
              turn: 0,
              facts: false,
            },
          ]
        : [],
    },
  ];

  if (run.summaryCalls > 0) {
    const summary = frame.blocks.find((block) => block.kind === 'summary');
    out.push({
      id: 'summary',
      label: 'summary',
      cells: summary
        ? [
            {
              key: 'summary',
              kind: 'summary',
              state: 'sent',
              tokens: summary.tokens,
              sentTokens: summary.tokens,
              text: summary.text ?? '',
              turn: 0,
              facts: holdsFacts(summary.text ?? '', file.facts),
            },
          ]
        : [],
    });
  }

  const turns = file.userTurns.length;
  for (let turn = 1; turn <= turns; turn++) {
    const cells: Cell[] = [];
    run.messages.forEach((message, ref) => {
      if (message.turn !== turn || ref > last) return;
      const tokens = sizes.get(ref);
      if (tokens === undefined) return;
      const block = byRef.get(ref);
      const state = !block ? 'gone' : block.kind === 'cleared' ? 'cleared' : 'sent';
      cells.push({
        key: `m${ref}`,
        kind: cellKind(message),
        state,
        tokens,
        sentTokens: block ? block.tokens : 0,
        text: message.text,
        turn,
        facts: message.role === 'user' && holdsFacts(message.text, file.facts),
      });
    });
    out.push({ id: `turn-${turn}`, label: `turn ${turn}`, cells });
  }
  return out;
}

/** The widest row of the whole run, in tokens: the scale shared by every frame. */
export function widestRow(run: Run, file: ContextFile): number {
  const sizes = originalTokens(run);
  const perTurn = new Map<number, number>();
  run.messages.forEach((message, ref) => {
    perTurn.set(message.turn, (perTurn.get(message.turn) ?? 0) + (sizes.get(ref) ?? 0));
  });
  const system = run.calls[0]?.blocks[0]?.tokens ?? 0;
  void file;
  return Math.max(system, ...perTurn.values());
}

/** Are the budget and the size somewhere in what this frame sends? */
export function factsInContext(run: Run, frame: Frame, file: ContextFile): boolean {
  return rows(run, frame, file).some((row) =>
    row.cells.some((cell) => cell.facts && cell.state === 'sent'),
  );
}

/** What the model wrote in reply to a sent call: a tool call or an answer. */
export function reply(run: Run, frame: Frame): Message | null {
  if (frame.state !== 'sent') return null;
  const last = Math.max(-1, ...frame.blocks.map((block) => block.ref ?? -1));
  return run.messages[last + 1] ?? null;
}

const list = (turns: number[]): string =>
  turns.length === 1
    ? `turn ${turns[0]}`
    : `turns ${turns.slice(0, -1).join(', ')} and ${turns[turns.length - 1]}`;

/** One or two sentences that say what changed between the previous call and this one. */
export function describe(run: Run, all: Frame[], index: number, file: ContextFile): string {
  const frame = all[index];
  const n = frame.tokens.toLocaleString('en-US');
  if (frame.state === 'overflow') {
    return `This call was never sent. Its context is ${n} tokens and the limit is ${file.limit}, so the request fails. With no policy, the conversation ends here, in turn ${frame.turn} of ${file.userTurns.length}.`;
  }
  if (frame.state === 'ended') {
    const failed = all.find((f) => f.state === 'overflow');
    return `There is no call ${frame.call}: the conversation ended at call ${failed?.call ?? 0}. Pick a policy to see what would have kept it going.`;
  }
  if (index === 0) {
    return `Turn 1. The system prompt, the tool list and the first question: ${n} tokens. The question also states the budget and the helmet size.`;
  }

  const before = rows(run, all[index - 1], file).flatMap((row) => row.cells);
  const now = rows(run, frame, file).flatMap((row) => row.cells);
  const was = new Map(before.map((cell) => [cell.key, cell]));
  const changed = (state: Cell['state']) =>
    now.filter((cell) => cell.state === state && was.get(cell.key)?.state === 'sent');
  const factsLost = (cells: Cell[]) => cells.some((cell) => cell.facts);

  const summary = now.find((cell) => cell.kind === 'summary');
  const summaryBefore = was.get('summary');
  if (summary && summary.text !== summaryBefore?.text) {
    const gone = changed('gone');
    const turns = [...new Set(gone.map((cell) => cell.turn))];
    const replaced = gone.reduce((sum, cell) => sum + cell.tokens, 0);
    const kept = summary.facts
      ? 'The summary kept the budget and the size.'
      : 'The summary left out the budget and the size.';
    return `The context no longer fit, so the model was asked to summarize ${list(turns)}: one extra call. A summary of ${summary.tokens} tokens replaces ${replaced}. ${kept}`;
  }
  const gone = changed('gone');
  if (gone.length > 0) {
    const turns = [...new Set(gone.map((cell) => cell.turn))];
    const lost = factsLost(gone)
      ? ' The budget and the size were in turn 1. From here on, the model has never been told them.'
      : '';
    return `The context no longer fit, so the oldest part was dropped: ${list(turns)}. ${n} tokens are sent.${lost}`;
  }
  const cleared = changed('cleared');
  if (cleared.length > 0) {
    const turns = [...new Set(cleared.map((cell) => cell.turn))];
    const from = cleared.reduce((sum, cell) => sum + cell.tokens, 0);
    const to = cleared.reduce((sum, cell) => sum + cell.sentTokens, 0);
    return `The context no longer fit, so the file contents of ${list(turns)} were cleared: ${from} tokens became ${to}. Every question and answer stays. ${n} tokens are sent.`;
  }
  if (all[index - 1].turn !== frame.turn) {
    return `Turn ${frame.turn}: a new question. Everything kept so far is sent again with it, ${n} tokens.`;
  }
  return `The file came back as a tool result. It is part of the context now, and of every later call: ${n} tokens.`;
}
