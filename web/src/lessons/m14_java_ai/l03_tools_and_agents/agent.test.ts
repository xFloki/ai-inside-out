import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { conversation, LESSON, stages, type AgentData } from './agent';

const data = (
  JSON.parse(readFileSync(`public/data/${LESSON}/agent.json`, 'utf8')) as { data: AgentData }
).data;
const [craft, price] = data.runs;

describe('the exported runs', () => {
  it('answers the first question with 4 requests and 4 calls', () => {
    expect(craft.steps.map((s) => s.calls.length)).toEqual([1, 2, 1, 0]);
    expect(craft.steps.map((s) => s.messages)).toEqual([1, 3, 5, 7]);
    expect(craft.steps.map((s) => s.inputTokens)).toEqual([249, 271, 315, 337]);
  });

  it('gets through a wrong name with one more request', () => {
    expect(price.steps).toHaveLength(3);
    expect(price.steps[1].results[0].isError).toBe(true);
  });

  it('needs a limit of 4', () => {
    expect(data.limits.map((l) => l.answer !== null)).toEqual([false, false, false, true, true]);
  });

  it('stops three bad inputs at the record and two in the method', () => {
    const at = (where: string) =>
      data.card.attempts.filter((a) => a.stoppedAt === where).map((a) => a.label);
    expect(at('record')).toEqual(['Wrong type', 'Missing', 'Extra']);
    expect(at('method')).toEqual(['Wrong name', 'Zero']);
  });
});

describe('the scene', () => {
  it('alternates model and tools between the question and the answer', () => {
    expect(stages(craft).map((s) => s.kind)).toEqual(
      'ask model tools model tools model tools model answer'.split(' '),
    );
  });

  it('shows as many messages as each request carried', () => {
    for (const run of data.runs) {
      const lines = conversation(run);
      stages(run).forEach((stage, i) => {
        if (stage.kind !== 'model') return;
        const sent = lines.filter((l) => l.stage < i);
        expect(new Set(sent.map((l) => l.message)).size).toBe(run.steps[stage.request].messages);
      });
    }
  });

  it('pairs every call with one result', () => {
    const lines = conversation(craft);
    const ids = (kind: string) => lines.filter((l) => l.kind === kind).map((l) => l.id);
    expect(ids('result')).toEqual(ids('call'));
  });
});
