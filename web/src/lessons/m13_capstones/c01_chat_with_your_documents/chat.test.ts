import { describe, expect, it } from 'vitest';
import {
  EDGES,
  MESSAGES,
  NODES,
  STAGES,
  STAGE_SECONDS,
  sourceName,
  sourceNumber,
  splitCitations,
  wasRewritten,
  type Turn,
} from './chat';

const turn = (over: Partial<Turn>): Turn => ({
  message: 'Who is that?',
  question: 'Who is the technical officer?',
  dense: [],
  keyword: [],
  hits: [],
  sources: [87, 90, 15],
  prompt: '',
  prompt_tokens: 0,
  answer: '',
  cited: [],
  uncited: [],
  ...over,
});

describe('splitCitations', () => {
  it('separates text from citation marks', () => {
    expect(splitCitations('It opens at 9:00 [1] and closes at 17:00 [1][3].')).toEqual([
      { text: 'It opens at 9:00 ' },
      { cite: 1 },
      { text: ' and closes at 17:00 ' },
      { cite: 1 },
      { cite: 3 },
      { text: '.' },
    ]);
  });
  it('returns one text part when nothing is cited', () => {
    expect(splitCitations('No sources here.')).toEqual([{ text: 'No sources here.' }]);
  });
});

describe('turn helpers', () => {
  it('numbers sources from 1 in prompt order', () => {
    expect(sourceNumber(turn({}), 90)).toBe(2);
    expect(sourceNumber(turn({}), 4)).toBeNull();
  });
  it('knows when the model rewrote the message', () => {
    expect(wasRewritten(turn({}))).toBe(true);
    expect(wasRewritten(turn({ question: 'Who is that? ' }))).toBe(false);
  });
  it('makes a readable name from a file name', () => {
    expect(sourceName('04_power_system.md')).toBe('power system');
  });
});

describe('the diagram', () => {
  it('has one node per stage, joined in order', () => {
    expect(NODES.map((n) => n.id)).toEqual(STAGES.map((s) => s.id));
    expect(EDGES).toHaveLength(STAGES.length - 1);
  });
  it('sends each message during the step of the stage it enters', () => {
    MESSAGES.forEach((message, i) => {
      const step = i + 1;
      expect(message.at).toBeGreaterThanOrEqual(step * STAGE_SECONDS);
      expect(message.at + (message.duration ?? 1)).toBeLessThan((step + 1) * STAGE_SECONDS);
    });
  });
});
