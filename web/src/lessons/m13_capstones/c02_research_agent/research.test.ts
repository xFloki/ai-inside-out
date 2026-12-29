import { describe, expect, it } from 'vitest';
import {
  EDGES,
  NODES,
  STEP_SECONDS,
  aroundQuote,
  documentOf,
  messagesOf,
  noteSavedBy,
  notesAfter,
  sceneLabels,
  splitCitations,
  tally,
  type Run,
  type RunStep,
  type ScoresData,
} from './research';

const step = (over: Partial<RunStep>): RunStep => ({
  turn: 1,
  tool: 'search_archive',
  status: 'ok',
  arguments: {},
  ...over,
});

const run: Run = {
  id: 'goose-name',
  question: 'What is the goose called?',
  hops: 1,
  steps: [
    step({ arguments: { query: 'goose' }, hits: [] }),
    step({ status: 'repeat', arguments: { query: 'goose' } }),
    step({ tool: 'read_document', arguments: { id: 'id: goose' } }),
    step({ tool: 'done', status: 'back' }),
    step({ tool: 'save_quote', status: 'error', result: 'Rejected: …' }),
    step({ tool: 'save_quote', result: 'Saved as note 1, from goose.' }),
    step({ tool: 'done' }),
  ],
  notes: [{ id: 'goose', quote: 'The developers call it Bernard.', passage: '' }],
  outcome: 'done',
  answer: 'Bernard [1].',
  cited: [1],
  correct: true,
};

describe('the paragraph around a quote', () => {
  it('is cut where the quote starts and ends', () => {
    const note = { id: 'team', quote: 'Ines Okoro', passage: 'By Ines Okoro, with a tortoise.' };
    expect(aroundQuote(note)).toEqual(['By ', 'Ines Okoro', ', with a tortoise.']);
    expect(aroundQuote({ ...note, quote: 'ines okoro' })).toEqual([
      'By ',
      'Ines Okoro',
      ', with a tortoise.',
    ]);
    expect(aroundQuote({ ...note, quote: 'a goose' })).toBeNull();
  });
});

describe('a run as a scene', () => {
  it('names every step, and the answer', () => {
    expect(sceneLabels(run)).toEqual([
      'Search',
      'Refused',
      'Read',
      'Not yet',
      'Refused',
      'Save',
      'Done',
      'Answer',
    ]);
  });
  it('fills the notebook only when the server accepted the quote', () => {
    expect(noteSavedBy(run, 4)).toBe(-1);
    expect(noteSavedBy(run, 5)).toBe(0);
    expect(run.steps.map((_, i) => notesAfter(run, i))).toEqual([0, 0, 0, 0, 0, 1, 1]);
  });
  it('sends messages along edges that exist, inside their own step', () => {
    const ids = NODES.map((n) => n.id);
    for (const m of messagesOf(run)) {
      const [from, to] = m.edge as [string, string];
      expect(ids).toContain(from);
      expect(EDGES.some((e) => e.from === from && e.to === to)).toBe(true);
      const start = Math.floor(m.at / STEP_SECONDS + 1e-9) * STEP_SECONDS;
      expect(m.at + (m.duration ?? 1)).toBeLessThanOrEqual(start + STEP_SECONDS);
    }
  });
});

describe('documentOf', () => {
  const ids = ['goose', 'patch-1.2', 'patch-1.3'];
  it('reads the id out of a longer string', () => {
    expect(documentOf(run.steps[2], ids)).toBe('goose');
    expect(documentOf(step({ arguments: { id: 'patch-1.2' } }), ids)).toBe('patch-1.2');
  });
  it('gives up when it is not clear', () => {
    expect(documentOf(step({ arguments: { id: 'patch-1.2, patch-1.3' } }), ids)).toBeNull();
    expect(documentOf(step({}), ids)).toBeNull();
  });
});

describe('scores and citations', () => {
  it('splits an answer at its citations', () => {
    expect(splitCitations('Bernard [1][2].')).toEqual([
      { text: 'Bernard ' },
      { cite: 1 },
      { cite: 2 },
      { text: '.' },
    ]);
  });
  it('counts right answers by group', () => {
    const score = (correct: boolean) => ({ correct, answer: '', calls: 0, notes: 0 });
    const data: ScoresData = {
      llm: '',
      questions: [
        { id: 'a', question: '', hops: 1 },
        { id: 'b', question: '', hops: 2 },
        { id: 'c', question: '', hops: 0 },
      ],
      systems: [
        {
          id: 's',
          label: '',
          calls: 1,
          input_tokens: 1,
          results: { a: score(true), b: score(false), c: score(true) },
        },
      ],
    };
    expect(tally(data, 's')).toEqual({
      groups: [
        { right: 1, total: 1 },
        { right: 0, total: 1 },
        { right: 1, total: 1 },
      ],
      all: { right: 2, total: 3 },
    });
  });
});
