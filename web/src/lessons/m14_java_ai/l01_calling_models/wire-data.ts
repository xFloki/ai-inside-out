/**
 * The shape of wire.json (written by the lesson's Export.java) and the small computations the
 * pieces need on top of it.
 */
import { objectLines, type BodyLine } from '@lessons/m14_java_ai/_shared/wire';

export interface Message {
  role: 'user' | 'assistant';
  content: string;
}

export interface MessagesRequest {
  model: string;
  max_tokens: number;
  system?: string;
  messages: Message[];
  stream?: boolean;
}

export interface MessagesResponse {
  id: string;
  content: { type: string; text: string }[];
  stop_reason: string;
  usage: { input_tokens: number; output_tokens: number };
}

export interface Turn {
  user: string;
  request: MessagesRequest;
  response: MessagesResponse;
  requestBytes: number;
  inputTokens: number;
  outputTokens: number;
}

export interface Run {
  turns: Turn[];
  totalInputTokens: number;
  totalRequestBytes: number;
}

export interface StreamEvent {
  event: string;
  data: Record<string, unknown>;
  textSoFar: string;
}

export interface Wire {
  model: string;
  endpoint: string;
  headers: Record<string, string>;
  withHistory: Run;
  withoutHistory: Run;
  stream: { request: MessagesRequest; events: StreamEvent[]; text: string };
}

/** The request line and the headers, as text lines. */
export function headLines(wire: Wire): string[] {
  return [wire.endpoint, ...Object.entries(wire.headers).map(([k, v]) => `${k}: ${v}`)];
}

/** A request body: one line per message. The last message is new, the others were sent before. */
export function requestLines(request: MessagesRequest): BodyLine[] {
  return objectLines(request as unknown as Record<string, unknown>, ['messages'], (_, i, n) =>
    i === n - 1 ? { mark: 'new', note: 'new' } : { mark: 'again', note: 'earlier turn' },
  );
}

/** A response body: the content blocks are the model's reply. */
export function responseLines(response: MessagesResponse): BodyLine[] {
  return objectLines(response as unknown as Record<string, unknown>, ['content'], () => ({
    mark: 'reply',
  }));
}

/** Input tokens billed up to and including a turn (0-based). */
export function inputTokensThrough(run: Run, turn: number): number {
  return run.turns.slice(0, turn + 1).reduce((sum, t) => sum + t.inputTokens, 0);
}

/**
 * The history list in the caller's process after `turns` complete turns, plus the pending
 * question when `asking` is true. The list is the same in both runs: what differs is how much
 * of it is sent.
 */
export function historyAt(run: Run, turns: number, asking: boolean): Message[] {
  const out: Message[] = [];
  run.turns.slice(0, turns).forEach((t) => {
    out.push({ role: 'user', content: t.user });
    out.push({ role: 'assistant', content: t.response.content.map((b) => b.text).join('') });
  });
  if (asking && run.turns[turns]) out.push({ role: 'user', content: run.turns[turns].user });
  return out;
}

/** The text of a stream event's delta, or '' when the event carries no text. */
export function deltaText(event: StreamEvent): string {
  const delta = event.data.delta as { type?: string; text?: string } | undefined;
  return delta?.type === 'text_delta' ? (delta.text ?? '') : '';
}
