import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { LESSON, outcome, splitMeta, wireLines, type ConsoleData, type Mode } from './mcp';

const data = JSON.parse(readFileSync(`public/data/${LESSON}/console.json`, 'utf8'))
  .data as ConsoleData;
const kind = (name: string, mode: Mode) =>
  outcome(data.messages.find((m) => m.name === name)!.written[mode].wire).kind;

describe('the recorded console', () => {
  it('sorts each answer by who has to deal with it', () => {
    expect(data.messages.map((m) => [m.name, kind(m.name, 'guarded')])).toEqual([
      ['list', 'answer'],
      ['call', 'answer'],
      ['typo', 'tool-error'],
      ['overflow', 'tool-error'],
      ['hidden', 'protocol-error'],
      ['old-client', 'protocol-error'],
      ['notification', 'silence'],
      ['not-json', 'protocol-error'],
    ]);
  });

  it('survives a printed line but not a print without a line end', () => {
    expect(kind('call', 'println')).toBe('answer');
    expect(kind('call', 'print')).toBe('lost');
    expect(kind('list', 'print')).toBe('answer');
  });

  it('finds the _meta object and keeps every byte', () => {
    for (const { line, written } of data.messages) {
      for (const text of [line, written.guarded.wire]) {
        const parts = splitMeta(text);
        expect(parts.map((part) => part.text).join('')).toBe(text);
        const meta = parts.find((part) => part.meta);
        if (meta) expect(() => JSON.parse(`{${meta.text}}`)).not.toThrow();
      }
    }
  });

  it('writes one message per line when the tool is quiet', () => {
    for (const { written } of data.messages) {
      expect(wireLines(written.guarded.wire).every((line) => line.message)).toBe(true);
    }
  });
});
