import { readFileSync } from 'node:fs';
import { describe as group, expect, it } from 'vitest';
import {
  arrowLabel,
  describe,
  eventKind,
  isNotification,
  jsonLines,
  lineText,
  newest,
  requestOf,
  tally,
  travel,
  type SessionsFile,
} from './sequence';

// The file the Python export wrote: the helpers must make sense of the real thing.
const FILE = new URL('../../../../public/data/m08_agents/l02_mcp/sessions.json', import.meta.url);
const data = JSON.parse(readFileSync(FILE, 'utf8')).data as SessionsFile;
const price = data.sessions[0].events;

group('the scene clock', () => {
  it('shows nothing at time zero and everything at the end', () => {
    expect(newest(0, 0, false, 12)).toBe(-1);
    expect(travel(0, 0, 0, false)).toBe(0);
    expect(newest(11, 1, true, 12)).toBe(11);
    expect(travel(11, 11, 1, true)).toBe(1);
  });

  it('moves one message per step', () => {
    // Halfway through step 3: messages 0 to 2 have arrived, 3 is on its way, 4 has not left.
    expect(travel(2, 3, 0.5, false)).toBe(1);
    expect(travel(3, 3, 0.35, false)).toBeCloseTo(0.75, 5);
    expect(travel(4, 3, 0.5, false)).toBe(0);
    expect(newest(3, 0.5, false, 12)).toBe(3);
    // Stopped on the boundary after "next": the message that just landed is the newest one.
    expect(newest(4, 0, false, 12)).toBe(3);
    expect(travel(3, 4, 0, false)).toBe(1);
  });
});

group('labels and captions, on the recorded session', () => {
  it('names every arrow of the price session', () => {
    expect(price.map(arrowLabel)).toEqual([
      'question',
      'server/discover',
      'result',
      'tools/list',
      'result',
      'prompt + 2 tools',
      'tool call get_price',
      'tools/call',
      'result',
      'prompt + 2 tools',
      'answer',
      'answer',
    ]);
  });

  it('colors by what a message is', () => {
    expect(price.map(eventKind)).toEqual([
      'token',
      'tool',
      'tool',
      'tool',
      'tool',
      'token',
      'prob',
      'tool',
      'tool',
      'token',
      'prob',
      'token',
    ]);
  });

  it('flags a failed tool as a result, not as an error', () => {
    const unknown = data.sessions.find((s) => s.id === 'unknown_product')!.events;
    expect(unknown.map(arrowLabel)).toContain('result, isError');
    expect(unknown.map(arrowLabel).some((label) => label.startsWith('error'))).toBe(false);
    expect(
      data.errors.map((c) =>
        arrowLabel({
          from: 'server',
          to: 'host',
          kind: 'response',
          label: '',
          message: c.response,
        }),
      ),
    ).toEqual([
      'error -32602',
      'result, isError',
      'error -32602',
      'error -32022',
      'error -32602',
      'error -32601',
      'error -32601',
    ]);
  });

  it('pairs a response with its request by id', () => {
    expect(requestOf(price, 2)?.method).toBe('server/discover');
    expect(requestOf(price, 8)?.method).toBe('tools/call');
  });

  it('has a caption for every message of every session', () => {
    for (const session of [...data.sessions, { events: data.legacy.events }]) {
      session.events.forEach((_, i) => {
        expect(describe(session.events, i).length).toBeGreaterThan(20);
      });
    }
    expect(describe(price, 5)).toContain('Nothing in it says MCP');
    expect(describe(price, 9)).toContain('again');
  });

  it('knows a notification by its missing id', () => {
    expect(data.legacy.events.map(isNotification)).toEqual([false, false, true, false, false]);
  });

  it('counts what crossed each boundary', () => {
    expect(tally(price, -1)).toEqual({ rpc: 0, model: 0 });
    expect(tally(price, 11)).toEqual({ rpc: 6, model: 2 });
  });
});

group('jsonLines', () => {
  it('prints valid JSON that parses back to the same value', () => {
    for (const event of price) {
      if (!event.message) continue;
      const text = jsonLines(event.message).map(lineText).join('\n');
      expect(JSON.parse(text)).toEqual(event.message);
    }
  });

  it('marks the lines of _meta and nothing else', () => {
    const lines = jsonLines(price[1].message);
    const meta = lines.filter((line) => line.meta);
    expect(meta[0].key).toBe('_meta');
    expect(meta.map((line) => line.key)).toContain('io.modelcontextprotocol/protocolVersion');
    expect(lines.find((line) => line.key === 'method')?.meta).toBe(false);
  });

  it('keeps short leaves on one line', () => {
    expect(jsonLines({ a: { b: 1 }, c: [1, 2] }).map(lineText)).toEqual([
      '{',
      '  "a": { "b": 1 },',
      '  "c": [1, 2]',
      '}',
    ]);
    expect(jsonLines('plain').map(lineText)).toEqual(['"plain"']);
  });
});
