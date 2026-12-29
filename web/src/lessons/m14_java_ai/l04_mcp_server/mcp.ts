/**
 * The recorded console (web/public/data/m14_java_ai/l04_mcp_server/console.json, written by
 * Export.java) and what a client makes of the text on the connection.
 */
export const LESSON = 'm14_java_ai/l04_mcp_server';

export type Mode = 'guarded' | 'println' | 'print';
export interface Written {
  /** Everything the client reads from the server's standard output. */
  wire: string;
  /** What the tool printed when its prints go to standard error. */
  log: string;
}
export interface Recorded {
  name: string;
  line: string;
  written: Record<Mode, Written>;
}
export interface ConsoleData {
  tools: unknown[];
  messages: Recorded[];
}

/** One line on the connection, and whether it is a JSON-RPC message. */
export interface WireLine {
  text: string;
  message: boolean;
}

interface Reply {
  jsonrpc?: string;
  result?: { content?: { text: string }[]; isError?: boolean; tools?: { name: string }[] };
  error?: { code: number; message: string };
}

export type Kind = 'answer' | 'tool-error' | 'protocol-error' | 'lost' | 'silence';
export interface Outcome {
  kind: Kind;
  title: string;
  detail: string;
  /** The detail is text from the server, not ours. */
  quoted: boolean;
}

function parse(text: string): Reply | null {
  try {
    const value: unknown = JSON.parse(text);
    return typeof value === 'object' && value !== null && 'jsonrpc' in value
      ? (value as Reply)
      : null;
  } catch {
    return null;
  }
}

export function wireLines(wire: string): WireLine[] {
  return wire
    .split('\n')
    .filter((text) => text !== '')
    .map((text) => ({ text, message: parse(text) !== null }));
}

/** What reaches whom, for a client that skips lines it cannot parse, as the Java SDK's does. */
export function outcome(wire: string): Outcome {
  const lines = wireLines(wire);
  if (lines.length === 0) {
    return {
      kind: 'silence',
      title: 'Nothing, and that is correct',
      detail: 'The message has no id, so it is a notification. Nobody waits for an answer.',
      quoted: false,
    };
  }
  const reply = lines.map((line) => parse(line.text)).find((r) => r !== null);
  if (!reply) {
    return {
      kind: 'lost',
      title: 'No answer arrives',
      detail:
        'The answer is there, but its line starts with other text, so it is no longer JSON. The client waits until its time limit.',
      quoted: false,
    };
  }
  if (reply.error) {
    return {
      kind: 'protocol-error',
      title: 'The client program gets an error',
      detail: `${reply.error.code}: ${reply.error.message}`,
      quoted: true,
    };
  }
  const { content, isError, tools } = reply.result ?? {};
  if (tools) {
    return {
      kind: 'answer',
      title: 'The client learns the tools',
      detail: tools.map((tool) => tool.name).join(', '),
      quoted: true,
    };
  }
  return {
    kind: isError ? 'tool-error' : 'answer',
    title: isError ? 'The model reads what went wrong' : 'The model reads the result',
    detail: content?.[0]?.text ?? '',
    quoted: true,
  };
}

/** Splits a line so that its `_meta` object, which is the same in every message, can be dimmed. */
export function splitMeta(line: string): { text: string; meta: boolean }[] {
  const start = line.indexOf('"_meta":{');
  if (start < 0) return [{ text: line, meta: false }];
  let end = line.indexOf('{', start);
  for (let depth = 0; end < line.length; end++) {
    if (line[end] === '{') depth++;
    if (line[end] === '}' && --depth === 0) break;
  }
  return [
    { text: line.slice(0, start), meta: false },
    { text: line.slice(start, end + 1), meta: true },
    { text: line.slice(end + 1), meta: false },
  ];
}
