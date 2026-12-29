import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  LESSON,
  SHORT_TITLES,
  buildPhases,
  captionFor,
  formatAction,
  isError,
  phaseProgress,
  rawParts,
  repeats,
  sceneAt,
  stepView,
  tokensReadSoFar,
  type RunsFile,
} from './trace';

// The file the Python export wrote: the piece must agree with it.
const file = JSON.parse(
  readFileSync(new URL(`../../../../public/data/${LESSON}/runs.json`, import.meta.url), 'utf8'),
).data as RunsFile;
const byId = Object.fromEntries(file.runs.map((run) => [run.id, run]));

describe('the exported runs', () => {
  it('each have a short title', () => {
    expect(file.runs.map((run) => run.id)).toEqual(Object.keys(SHORT_TITLES));
  });

  it('read more tokens on every step, because the transcript only grows', () => {
    for (const run of file.runs) {
      const read = run.steps.map((step) => step.inputTokens);
      expect(read).toEqual([...read].sort((a, b) => a - b));
      expect(new Set(read).size).toBe(read.length);
    }
  });

  it('have the verdicts the page talks about', () => {
    expect(file.runs.map((run) => run.verdict)).toEqual([
      'correct',
      'correct',
      'wrong',
      'wrong',
      'gave_up',
    ]);
    expect(byId.march_revenue.answer).toContain('174');
    expect(byId.phone.outcome).toBe('step_limit');
    expect(byId.phone.steps).toHaveLength(8);
  });
});

describe('buildPhases', () => {
  it('gives three phases to a step with an action and one to the final answer', () => {
    const kinds = buildPhases(byId.helmet_price).map((phase) => phase.kind);
    expect(kinds).toEqual([
      'task',
      ...['think', 'act', 'observe'],
      ...['think', 'act', 'observe'],
      ...['think', 'act', 'observe'],
      'answer',
    ]);
  });

  it('ends a run that hit the limit with the limit', () => {
    const phases = buildPhases(byId.phone);
    expect(phases).toHaveLength(1 + 8 * 3 + 1);
    expect(phases.at(-1)).toEqual({ kind: 'limit', step: 7 });
  });
});

describe('sceneAt', () => {
  it('starts with the task and ends with everything shown', () => {
    expect(sceneAt(0, 2, 5)).toEqual({ shown: 0, progress: 1, done: false });
    expect(sceneAt(10, 2, 5)).toEqual({ shown: 5, progress: 1, done: true });
  });

  it('brings phase k in during slot k and lands it before the slot ends', () => {
    expect(sceneAt(2.5, 2, 5).shown).toBe(2);
    expect(sceneAt(2.5, 2, 5).progress).toBeCloseTo(0.35);
    expect(sceneAt(3.9, 2, 5).progress).toBe(1);
    expect(sceneAt(4, 2, 5)).toEqual({ shown: 2, progress: 1, done: false });
  });

  it('is a pure function of time: the same t gives the same state', () => {
    expect(sceneAt(3.3, 1.2, 14)).toEqual(sceneAt(3.3, 1.2, 14));
  });
});

describe('stepView', () => {
  const phases = buildPhases(byId.bells);

  it('shows nothing of a step before its think phase', () => {
    expect(stepView(phases, 0, sceneAt(0, 1, phases.length))).toEqual({
      wrote: 0,
      acted: 0,
      observed: 0,
    });
  });

  it('fills the three phases in order', () => {
    // Phases 1, 2, 3 are think, act, observe of step 0.
    const state = { shown: 2, progress: 0.5, done: false };
    expect(stepView(phases, 0, state)).toEqual({ wrote: 1, acted: 0.5, observed: 0 });
    expect(phaseProgress(3, state)).toBe(0);
  });

  it('treats the final answer as text the model wrote', () => {
    const last = byId.bells.steps.length - 1;
    const state = sceneAt(phases.length, 1, phases.length);
    expect(stepView(phases, last, state)).toEqual({ wrote: 1, acted: 0, observed: 0 });
  });
});

describe('formatting', () => {
  it('prints an action as a call', () => {
    expect(formatAction(byId.bells.steps[1])).toBe('read_file({"path": "orders/march.csv"})');
    expect(formatAction(byId.bells.steps[0])).toBe('list_files({})');
    expect(formatAction(byId.bells.steps.at(-1)!)).toBe('');
  });

  it('finds the helmet that was priced as a pump', () => {
    // 3 helmets at 45, 5 bells at 8 and 1 lock at 25 make 200. The model wrote 2 helmets and "1 * 19".
    expect(formatAction(byId.march_revenue.steps[3])).toBe(
      'calculate({"expression": "2 * 45 + 5 * 8 + 1 * 25 + 1 * 19"})',
    );
    expect(2 * 45 + 5 * 8 + 1 * 25 + 1 * 19).toBe(174);
    expect(3 * 45 + 5 * 8 + 1 * 25).toBe(200);
  });

  it('cuts the raw text at the words the parser looks for', () => {
    const parts = rawParts(byId.bells.steps[0].raw);
    expect(parts.filter((part) => part.marker).map((part) => part.text)).toEqual([
      'Thought:',
      'Action:',
      'Action Input:',
    ]);
    expect(parts.map((part) => part.text).join('')).toBe(byId.bells.steps[0].raw);
    expect(rawParts(byId.bells.steps[0].raw, 0)).toEqual([]);
    expect(
      rawParts('Thought: hello', 0.5)
        .map((part) => part.text)
        .join(''),
    ).toBe('Thought');
  });

  it('shows why the last step of the phone run failed', () => {
    const last = byId.phone.steps.at(-1)!;
    expect(last.raw).toContain('Action: Final Answer:');
    expect(last.action).toBe('Final');
    expect(isError(last)).toBe(true);
  });
});

describe('numbers the page quotes', () => {
  it('counts the tokens read by a whole run', () => {
    const bells = byId.bells;
    expect(bells.steps.map((step) => step.inputTokens)).toEqual([406, 464, 597, 716, 783]);
    expect(tokensReadSoFar(bells, 0)).toBe(406);
    expect(tokensReadSoFar(bells, bells.steps.length - 1)).toBe(2966);
  });

  it('finds the steps that repeat the one before', () => {
    expect(repeats(byId.phone)).toEqual([1, 2, 3]);
    expect(repeats(byId.may_helmets)).toEqual([4]);
    expect(repeats(byId.bells)).toEqual([]);
  });

  it('has a caption for every phase of every run', () => {
    for (const run of file.runs) {
      const phases = buildPhases(run);
      for (let i = 0; i < phases.length; i++) {
        const caption = captionFor(run, phases, i);
        expect(caption.length).toBeGreaterThan(20);
        expect(caption).not.toMatch(/undefined|null|NaN/);
      }
    }
  });
});
