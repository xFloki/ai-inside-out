/**
 * Helpers for the tool use piece: the shape of flows.json (written by the lesson's
 * export.py) and the small text operations the piece needs. No DOM, so Vitest runs them.
 */

export const LESSON = 'm06_working_with_llms/l03_tool_use';

export type Party = 'user' | 'model' | 'tools';
export type StepKind = 'question' | 'call' | 'result' | 'answer';

export interface FlowStep {
  kind: StepKind;
  from: Party;
  to: Party;
  /** Question and answer: the text. */
  text?: string;
  /** Call and answer: which model call wrote it. */
  llmCall?: number;
  /** Call and result: the id that ties a result to its call. */
  id?: string;
  name?: string;
  arguments?: Record<string, unknown>;
  result?: Record<string, unknown>;
  isError?: boolean;
}

export interface LlmCall {
  /** Exactly what the model read. */
  prompt: string;
  /** Exactly what it wrote, before any parsing. */
  output: string;
  stopReason: string;
  inputTokens: number;
  outputTokens: number;
  seconds: number;
}

export interface Scenario {
  id: string;
  title: string;
  takeaway: string;
  steps: FlowStep[];
  llmCalls: LlmCall[];
}

export interface FlowsFile {
  model: string;
  hardware: string;
  decoding: string;
  system: string;
  tools: { name: string; description: string; parameters: Record<string, unknown> }[];
  scenarios: Scenario[];
}

export const STEP_NAMES: Record<StepKind, string> = {
  question: 'Question',
  call: 'Tool call',
  result: 'Tool result',
  answer: 'Answer',
};

/** Short names for the scenario keys, so seven of them fit on a phone. */
export const SHORT_TITLES: Record<string, string> = {
  single_call: 'One call',
  optional_argument: 'Optional argument',
  two_calls: 'Two calls',
  tool_error: 'Tool fails',
  no_tool: 'No tool',
  missed_call: 'Missed call',
  clearer_question: 'Asked clearly',
};

/** A tool call the way you would write it in code: get_weather({"city": "Tokyo"}). */
export function formatCall(step: FlowStep): string {
  return `${step.name}(${JSON.stringify(step.arguments ?? {})
    .replaceAll('":', '": ')
    .replaceAll(',"', ', "')})`;
}

/** A tool result as the JSON text that goes back to the model. */
export function formatResult(step: FlowStep): string {
  return JSON.stringify(step.result ?? {})
    .replaceAll('":', '": ')
    .replaceAll(',"', ', "');
}

/**
 * Which model call a step belongs to, and whether the model has written its reply by then.
 * A question or a tool result is something the next call reads; a tool call or an answer is
 * something a call wrote.
 */
export function modelCallAt(
  steps: readonly FlowStep[],
  index: number,
): { call: number; wrote: boolean } {
  const step = steps[index];
  if (step.llmCall !== undefined && step.kind !== 'question') {
    return { call: step.llmCall, wrote: true };
  }
  for (let i = index + 1; i < steps.length; i++) {
    const next = steps[i].llmCall;
    if (next !== undefined) return { call: next, wrote: false };
  }
  return { call: 0, wrote: false };
}

/**
 * Position of a step among the steps of its kind in the same batch: the second tool call of
 * one reply is 1, the second result sent back together is 1. Used to highlight the matching
 * block of raw text.
 */
export function batchIndex(steps: readonly FlowStep[], index: number): number {
  let n = 0;
  for (let i = index - 1; i >= 0 && steps[i].kind === steps[index].kind; i--) n++;
  return n;
}

export interface PromptSegment {
  /** "system", "user" or "assistant": the role written after the start marker. */
  role: string;
  text: string;
  /** False for the last segment: the model continues from here. */
  closed: boolean;
}

const START = '<|im_start|>';
const END = '<|im_end|>';

/** Cut a ChatML prompt into its messages. The markers themselves are dropped. */
export function splitPrompt(prompt: string): PromptSegment[] {
  return prompt
    .split(START)
    .filter((part) => part.length > 0)
    .map((part) => {
      const closed = part.includes(END);
      const body = closed ? part.slice(0, part.indexOf(END)) : part;
      const newline = body.indexOf('\n');
      return {
        role: newline === -1 ? body : body.slice(0, newline),
        text: newline === -1 ? '' : body.slice(newline + 1),
        closed,
      };
    });
}

export interface TextPart {
  text: string;
  /** Index of the tagged block this part is, or null for the text between blocks. */
  block: number | null;
}

/** Split text around <tag>…</tag> blocks, numbering the blocks in order. */
export function splitBlocks(text: string, tag: string): TextPart[] {
  const pattern = new RegExp(`<${tag}>[\\s\\S]*?</${tag}>`, 'g');
  const parts: TextPart[] = [];
  let last = 0;
  let block = 0;
  for (const match of text.matchAll(pattern)) {
    if (match.index > last) parts.push({ text: text.slice(last, match.index), block: null });
    parts.push({ text: match[0], block: block++ });
    last = match.index + match[0].length;
  }
  if (last < text.length) parts.push({ text: text.slice(last), block: null });
  return parts;
}

/** One sentence per step, said from the point of view of the code that runs the loop. */
export function captionFor(steps: readonly FlowStep[], index: number): string {
  const step = steps[index];
  const position = batchIndex(steps, index);
  switch (step.kind) {
    case 'question':
      return 'Your code puts the question into a prompt, together with the descriptions of the tools, and sends it to the model.';
    case 'call':
      return position === 0
        ? `The model does not answer. It writes a request: run ${step.name} with these arguments. Nothing has run yet.`
        : `The same reply holds a second request, for ${step.name}. Each one has its own id.`;
    case 'result':
      if (step.isError) {
        return 'Your code runs the function and it fails. The error goes back to the model as an ordinary result, so the model can read it.';
      }
      return position === 0
        ? 'Your code checks the arguments, runs the function, and sends what it returned back to the model as text.'
        : `The second result goes back too, in the same order as the calls. Your code tracks it as ${step.id}.`;
    case 'answer':
      return step.llmCall === 0
        ? 'The model answers directly. It wrote no tool call, so your code ran nothing.'
        : 'The model reads the results and writes the answer. The loop ends because this reply contains no tool call.';
  }
}
