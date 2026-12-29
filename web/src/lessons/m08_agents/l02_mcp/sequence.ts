/**
 * Types of the exported MCP sessions and the pure helpers the pieces share:
 * where a scene's clock is in the list of messages, what each message is
 * called, what to say about it, and how its JSON is laid out line by line.
 * No DOM here, so all of it is tested with Vitest against the real export.
 */
import type { ColorKind } from '@kit';

export const LESSON = 'm08_agents/l02_mcp';

export type Party = 'user' | 'model' | 'host' | 'server';
export type EventKind = 'chat' | 'request' | 'response' | 'prompt' | 'reply';

export interface ToolCall {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
}

export interface ChatMessage {
  role: 'system' | 'user' | 'assistant' | 'tool';
  content: string;
  tool_calls?: ToolCall[];
  tool_call_id?: string;
}

/** A JSON-RPC message as it crossed the pipe. */
export interface Rpc {
  jsonrpc: '2.0';
  id?: number | null;
  method?: string;
  params?: Record<string, unknown>;
  result?: Record<string, unknown>;
  error?: { code: number; message: string; data?: unknown };
}

/** One arrow of a session: something that went from one party to another. */
export interface McpEvent {
  from: Party;
  to: Party;
  kind: EventKind;
  label: string;
  /** chat: what you typed, or what the host showed you. */
  text?: string;
  /** request and response: the JSON-RPC message. reply: the model's chat message. */
  message?: Rpc | ChatMessage;
  /** prompt: the chat messages the host sent to the model. */
  messages?: ChatMessage[];
  /** prompt: names of the tools described to the model. */
  tools?: string[];
}

export interface Session {
  id: string;
  title: string;
  note: string;
  attach: string[];
  events: McpEvent[];
}

export interface ErrorCase {
  title: string;
  note: string;
  request: Rpc;
  response: Rpc;
}

export interface SessionsFile {
  protocolVersion: string;
  model: string;
  hardware: string;
  decoding: string;
  sessions: Session[];
  errors: ErrorCase[];
  legacy: { sdk: string; events: McpEvent[] };
}

export const PARTY_LABEL: Record<Party, string> = {
  user: 'You',
  model: 'Model',
  host: 'Host',
  server: 'MCP server',
};

// region: clock
/** Share of a step during which its message travels; the rest of the step it rests. */
const TRAVEL = 0.7;

/**
 * How far message `index` has traveled, 0 to 1, when the scene is at `step`
 * and `stepT` (0..1 inside the step). One step per message, so the picture is
 * a function of the clock alone.
 */
export function travel(index: number, step: number, stepT: number, atEnd: boolean): number {
  if (atEnd || index < step) return 1;
  if (index > step) return 0;
  const p = Math.min(1, Math.max(0, stepT / TRAVEL));
  return 1 - (1 - p) * (1 - p); // ease out: fast start, soft landing
}

/** Index of the newest message that has left its sender, or -1 before the first one. */
export function newest(step: number, stepT: number, atEnd: boolean, count: number): number {
  if (atEnd) return count - 1;
  return stepT > 1e-6 ? step : step - 1;
}
// endregion

export const isRpc = (event: McpEvent): boolean =>
  event.kind === 'request' || event.kind === 'response';

/** A request without an id is a notification: nobody answers it. */
export const isNotification = (event: McpEvent): boolean =>
  event.kind === 'request' && (event.message as Rpc | undefined)?.id === undefined;

/** A tool that ran and failed: a normal result with isError set. */
export const isToolError = (message: Rpc | undefined): boolean => message?.result?.isError === true;

/** What the mark is: text someone typed, text the model wrote, or an MCP message. */
export function eventKind(event: McpEvent): ColorKind {
  if (event.kind === 'reply') return 'prob';
  return isRpc(event) ? 'tool' : 'token';
}

/** The short text printed on an arrow. */
export function arrowLabel(event: McpEvent): string {
  const rpc = event.message as Rpc | undefined;
  switch (event.kind) {
    case 'request':
      return rpc?.method ?? event.label;
    case 'response':
      if (rpc?.error) return `error ${rpc.error.code}`;
      return isToolError(rpc) ? 'result, isError' : 'result';
    case 'prompt': {
      if (event.messages?.at(-1)?.role === 'tool') return 'prompt + result';
      const n = event.tools?.length ?? 0;
      return n ? `prompt + ${n} tools` : 'prompt';
    }
    case 'reply': {
      const call = (event.message as ChatMessage | undefined)?.tool_calls?.[0];
      return call ? `tool call ${call.name}` : 'answer';
    }
    default:
      return event.label;
  }
}

/** The request a response answers: the nearest earlier request with the same id. */
export function requestOf(events: readonly McpEvent[], index: number): Rpc | undefined {
  const id = (events[index].message as Rpc | undefined)?.id;
  for (let i = index - 1; i >= 0; i--) {
    const rpc = events[i].message as Rpc | undefined;
    if (events[i].kind === 'request' && rpc?.id === id) return rpc;
  }
  return undefined;
}

/** One or two plain sentences about message `index` of a session. */
export function describe(events: readonly McpEvent[], index: number): string {
  const event = events[index];
  const rpc = event.message as Rpc | undefined;
  const earlierPrompts = events.slice(0, index).filter((e) => e.kind === 'prompt').length;
  switch (event.kind) {
    case 'chat':
      return event.from === 'user'
        ? 'You type a question into the host application. No model and no server has seen it yet.'
        : 'The host shows you the answer. The server never saw your question, and the model never saw a line of JSON-RPC.';
    case 'request':
      switch (rpc?.method) {
        case 'server/discover':
          return 'The host asks the server what it speaks and what it offers. The protocol version rides along in _meta, as it does on every request.';
        case 'tools/list':
          return 'The host asks for the list of tools.';
        case 'resources/read':
          return 'The host, not the model, decides to read a document from the server.';
        case 'tools/call':
          return 'The host turns the model’s tool call into a tools/call request. Same name, same arguments, now wrapped in JSON-RPC.';
        case 'initialize':
          return 'Before 2026-07-28 a client had to open the connection: it proposes a protocol version and lists its capabilities.';
        case 'notifications/initialized':
          return 'The client confirms with a notification. It has no id, so the server sends nothing back.';
        default:
          return `The host sends a ${rpc?.method ?? 'request'} request.`;
      }
    case 'response': {
      const method = requestOf(events, index)?.method;
      if (rpc?.error) return `The server refuses the request itself: ${rpc.error.message}`;
      if (isToolError(rpc))
        return 'The tool ran and failed. The response is still a result, with isError set, so the host can hand the reason to the model.';
      switch (method) {
        case 'server/discover':
          return 'The server lists the protocol versions it supports, its capabilities (tools and resources) and a line of instructions.';
        case 'tools/list':
          return 'Each tool comes back as a name, a description and a JSON Schema for its arguments: what a model needs in order to call it.';
        case 'resources/read':
          return 'The document comes back as text. The host will paste it into the system prompt.';
        case 'tools/call':
          return 'The result comes back with the id of the request, as text for the model and as structured data for programs.';
        case 'initialize':
          return 'The server agrees on the version and lists its capabilities. Both sides must remember this for the rest of the connection.';
        default:
          return 'The server answers with a result.';
      }
    }
    case 'prompt':
      return earlierPrompts === 0
        ? 'Now the host calls the model. The prompt is ordinary chat messages plus the tool descriptions. Nothing in it says MCP.'
        : 'The host calls the model again, with the tool result added to the conversation as a tool message.';
    case 'reply':
      return (event.message as ChatMessage | undefined)?.tool_calls?.length
        ? 'The model replies with a tool call: a name and arguments. It cannot tell that the tool lives in another process.'
        : 'The model has what it needs and writes the answer.';
  }
}

// region: json_lines
export interface JsonLine {
  /** Nesting depth, for the indent. */
  indent: number;
  /** The property name, without quotes. Missing for array items and closing brackets. */
  key?: string;
  /** Everything after the key: a value, an opening bracket or a closing bracket, with its comma. */
  value: string;
  /** True for the lines of a `_meta` object: what MCP adds to every message. */
  meta: boolean;
}

const INLINE_LIMIT = 44;

/** Arrays and objects without nested containers stay on one line when they are short. */
function fitsInline(value: unknown): boolean {
  if (value === null || typeof value !== 'object') return true;
  const items = Array.isArray(value) ? value : Object.values(value);
  if (items.some((item) => item !== null && typeof item === 'object')) return false;
  return JSON.stringify(value).length <= INLINE_LIMIT;
}

function inline(value: unknown): string {
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(inline).join(', ')}]`;
  const parts = Object.entries(value).map(([k, v]) => `${JSON.stringify(k)}: ${inline(v)}`);
  return parts.length ? `{ ${parts.join(', ')} }` : '{}';
}

/**
 * Pretty-print a JSON value as lines, like `JSON.stringify(value, null, 2)` but with short
 * leaves kept on one line and the lines of `_meta` marked.
 */
export function jsonLines(value: unknown): JsonLine[] {
  const out: JsonLine[] = [];
  const walk = (
    node: unknown,
    indent: number,
    key: string | undefined,
    meta: boolean,
    comma: string,
  ) => {
    const inMeta = meta || key === '_meta';
    if (fitsInline(node)) {
      out.push({ indent, key, value: inline(node) + comma, meta: inMeta });
      return;
    }
    const isArray = Array.isArray(node);
    const entries: [string | undefined, unknown][] = isArray
      ? (node as unknown[]).map((item) => [undefined, item])
      : Object.entries(node as Record<string, unknown>);
    out.push({ indent, key, value: isArray ? '[' : '{', meta: inMeta });
    entries.forEach(([k, v], i) =>
      walk(v, indent + 1, k, inMeta, i < entries.length - 1 ? ',' : ''),
    );
    out.push({ indent, value: (isArray ? ']' : '}') + comma, meta: inMeta });
  };
  walk(value, 0, undefined, false, '');
  return out;
}
// endregion

/** The printed form of a line, for tests and for copying. */
export function lineText(line: JsonLine): string {
  const key = line.key === undefined ? '' : `${JSON.stringify(line.key)}: `;
  return `${'  '.repeat(line.indent)}${key}${line.value}`;
}

/** Counts shown in the readouts: what has crossed each boundary so far. */
export function tally(events: readonly McpEvent[], upTo: number): { rpc: number; model: number } {
  let rpc = 0;
  let model = 0;
  for (let i = 0; i <= upTo && i < events.length; i++) {
    if (isRpc(events[i])) rpc++;
    if (events[i].kind === 'prompt') model++;
  }
  return { rpc, model };
}
