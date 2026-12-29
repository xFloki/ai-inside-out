/**
 * Types of streams.json and base_vs_chat.json (written by the lesson's export.py), and the pure
 * functions that decide what the scene shows at each step.
 */
export const LESSON = 'm05_llms/l03_base_to_chat';

export type Role = 'system' | 'user' | 'assistant';
export type Part = 'header' | 'content' | 'end' | 'sep';

export interface StreamToken {
  id: number;
  text: string;
  /** One id of its own in the vocabulary, reserved for marking the structure of the chat. */
  special: boolean;
  message: number;
  role: Role;
  part: Part;
  /** Counts in the loss of instruction tuning. */
  graded: boolean;
}
export interface Stream {
  tokens: StreamToken[];
  n_tokens: number;
  n_special: number;
  n_graded: number;
}
export interface Candidate {
  id: number;
  text: string;
  p: number;
}
export interface GenStep {
  id: number;
  text: string;
  top: Candidate[];
}
export interface Message {
  role: Role;
  content: string;
}
export interface Variant {
  messages: Message[];
  generations: { steps: GenStep[] }[] | GenStep[][];
  streams: Record<string, Stream>;
}
export interface Streams {
  chat_model: string;
  templates: { id: string; name: string; note: string; end_token: string }[];
  variants: { system: Variant; no_system: Variant };
}
export interface BaseVsChat {
  question: string;
  max_new_tokens: number;
  runs: {
    model: 'base' | 'chat';
    model_id: string;
    input: 'raw' | 'template';
    prompt: string;
    output: string;
    stopped: boolean;
  }[];
}

/** What happens at one step of the scene. `turn` counts user/assistant exchanges from 0. */
export type Moment =
  | { kind: 'system' }
  | { kind: 'user'; turn: number }
  | { kind: 'open'; turn: number }
  | { kind: 'reply'; turn: number; k: number; of: number };

/** The scene: system prompt, then for each exchange the question, the open turn, each token. */
export function momentsFor(replyLengths: number[]): Moment[] {
  const out: Moment[] = [{ kind: 'system' }];
  replyLengths.forEach((of, turn) => {
    out.push({ kind: 'user', turn }, { kind: 'open', turn });
    for (let k = 1; k <= of; k++) out.push({ kind: 'reply', turn, k, of });
  });
  return out;
}

/**
 * How many tokens of a stream exist at a moment. The exchanges are counted from the end of the
 * stream, because some templates insert a system message of their own at the front.
 */
export function visibleCount(tokens: StreamToken[], turns: number, moment: Moment): number {
  if (tokens.length === 0) return 0;
  const last = tokens[tokens.length - 1].message;
  const user = (turn: number) => last - 2 * (turns - 1 - turn) - 1;
  const before = (message: number) => tokens.filter((t) => t.message < message).length;
  if (moment.kind === 'system') return before(user(0));
  if (moment.kind === 'user') return before(user(moment.turn) + 1);
  const reply = user(moment.turn) + 1;
  const start = before(reply);
  const own = tokens.filter((t) => t.message === reply && t.part !== 'sep');
  const header = own.filter((t) => t.part === 'header').length;
  if (moment.kind === 'open') return start + header;
  // Another tokenizer may cut the same reply into more or fewer tokens: reveal it in proportion.
  return start + header + Math.ceil(((own.length - header) * moment.k) / moment.of);
}

export type Origin = 'template' | 'text' | 'model';

/** Who wrote a token: the template, a person (system or user text), or the model. */
export function originOf(token: StreamToken): Origin {
  if (token.graded) return 'model';
  return token.part === 'content' ? 'text' : 'template';
}

/** The stream as lines: a new line starts after every token that ends in a newline. */
export function toLines(tokens: StreamToken[]): { token: StreamToken; index: number }[][] {
  const lines: { token: StreamToken; index: number }[][] = [[]];
  tokens.forEach((token, index) => {
    lines[lines.length - 1].push({ token, index });
    if (token.text.endsWith('\n') && index < tokens.length - 1) lines.push([]);
  });
  return lines;
}

/** The generation steps of one exchange, whatever way the export nests them. */
export function stepsOf(variant: Variant, turn: number): GenStep[] {
  const generation = variant.generations[turn];
  return Array.isArray(generation) ? generation : generation.steps;
}
