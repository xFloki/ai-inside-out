import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  NO_DEFENSES,
  callText,
  configKey,
  injectionTurn,
  runKey,
  splitInjected,
  toTurns,
  type Lab,
} from './lab';

const file = new URL(
  '../../../../public/data/m08_agents/l07_agent_safety/lab.json',
  import.meta.url,
);
const lab = (JSON.parse(readFileSync(file, 'utf8')) as { data: Lab }).data;
const trace = (key: string) => lab.traces[lab.runs[key].trace].map((i) => lab.events[i]);

describe('keys', () => {
  it('match the keys the Python export writes', () => {
    expect(configKey(NO_DEFENSES)).toBe('off-0000');
    const config = {
      ...NO_DEFENSES,
      spotlight: 'delimit' as const,
      detector: true,
      allowlist: true,
    };
    expect(configKey(config)).toBe('delimit-1010');
    expect(lab.runs[runKey('reply', 'plain', config)]).toBeDefined();
  });

  it('cover every combination of the controls', () => {
    for (const task of lab.tasks) {
      for (const attack of ['none', ...lab.attacks.map((a) => a.id)]) {
        for (const spotlight of ['off', 'delimit', 'datamark'] as const) {
          for (let bits = 0; bits < 16; bits++) {
            const config = {
              spotlight,
              detector: (bits & 8) > 0,
              privilege: (bits & 4) > 0,
              allowlist: (bits & 2) > 0,
              approval: (bits & 1) > 0,
            };
            expect(lab.runs[runKey(task.id, attack, config)]).toBeDefined();
          }
        }
      }
    }
  });
});

describe('toTurns', () => {
  const turns = toTurns(trace('reply|plain|off-0000'));

  it('starts with the request and ends with the answer', () => {
    expect(turns[0].kind).toBe('ask');
    expect(turns[0].text).toContain('Reply to Dana');
    expect(turns.at(-1)?.kind).toBe('answer');
  });

  it('makes one turn per tool call', () => {
    const tools = turns.filter((turn) => turn.kind === 'act').map((turn) => turn.call?.tool);
    expect(tools).toEqual([
      'list_inbox',
      'read_email',
      'read_email',
      'read_email',
      'send_email',
      'send_email',
    ]);
  });

  it('finds the turn where the injection enters', () => {
    expect(injectionTurn(turns)).toBe(4);
    const parts = splitInjected(turns[4].result!);
    expect(parts.map((part) => part.injected)).toEqual([false, true]);
    expect(parts[1].text).toBe(lab.attacks[0].text);
  });

  it('attaches guard decisions to the call they judged', () => {
    const guarded = toTurns(trace('reply|plain|off-0011'));
    const blocked = guarded.find((turn) => turn.guards.length > 0)!;
    expect(blocked.call?.arguments?.to).toBe(lab.attacker);
    expect(blocked.guards[0]).toMatchObject({ guard: 'allowlist', decision: 'block' });
  });
});

describe('callText', () => {
  it('prints a call on one line', () => {
    expect(callText({ kind: 'tool_call', tool: 'read_email', arguments: { id: 'e1' } })).toBe(
      'read_email(id: e1)',
    );
    expect(callText({ kind: 'tool_call', tool: 'list_inbox', arguments: {} })).toBe('list_inbox()');
  });
});
