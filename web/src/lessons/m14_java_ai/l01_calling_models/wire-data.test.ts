import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import {
  deltaText,
  headLines,
  historyAt,
  inputTokensThrough,
  requestLines,
  responseLines,
  type Wire,
} from './wire-data';
import { compact } from '@lessons/m14_java_ai/_shared/wire';

const file = fileURLToPath(
  new URL('../../../../public/data/m14_java_ai/l01_calling_models/wire.json', import.meta.url),
);
const wire = (JSON.parse(readFileSync(file, 'utf8')) as { data: Wire }).data;

describe('the exported conversation', () => {
  it('resends the history: 1, 3 and 5 messages', () => {
    expect(wire.withHistory.turns.map((t) => t.request.messages.length)).toEqual([1, 3, 5]);
    expect(wire.withoutHistory.turns.map((t) => t.request.messages.length)).toEqual([1, 1, 1]);
  });

  it('adds up input tokens turn by turn', () => {
    const run = wire.withHistory;
    expect(inputTokensThrough(run, 0)).toBe(run.turns[0].inputTokens);
    expect(inputTokensThrough(run, 2)).toBe(run.totalInputTokens);
  });

  it('builds the history list the caller holds', () => {
    expect(historyAt(wire.withHistory, 0, true)).toEqual([
      { role: 'user', content: 'What is a virtual thread?' },
    ]);
    expect(historyAt(wire.withHistory, 1, true)).toHaveLength(3);
    expect(historyAt(wire.withHistory, 3, false)).toHaveLength(6);
  });
});

describe('body lines', () => {
  it('marks the last message as new and the others as earlier turns', () => {
    const lines = requestLines(wire.withHistory.turns[1].request).filter((l) => l.mark);
    expect(lines.map((l) => l.note)).toEqual(['earlier turn', 'earlier turn', 'new']);
  });

  it('marks the content of a response as the reply', () => {
    const marked = responseLines(wire.withHistory.turns[0].response).filter((l) => l.mark);
    expect(marked).toHaveLength(1);
    expect(marked[0].text).toContain('A virtual thread');
  });

  it('prints the request line and three headers', () => {
    expect(headLines(wire)).toEqual([
      'POST /v1/messages',
      'anthropic-version: 2026-10-21',
      'authorization: Bearer YOUR_API_KEY',
      'content-type: application/json',
    ]);
  });

  it('prints compact JSON with spaces', () => {
    expect(compact({ role: 'user', n: [1, 2] })).toBe('{"role": "user", "n": [1, 2]}');
  });
});

describe('the stream', () => {
  it('adds up to the full text', () => {
    expect(wire.stream.events.map(deltaText).join('')).toBe(wire.stream.text);
    expect(wire.stream.events.at(-1)?.event).toBe('message_stop');
  });
});
