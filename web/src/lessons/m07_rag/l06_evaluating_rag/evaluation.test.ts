import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  JUDGE_ROUNDS,
  cellState,
  evidenceInPrompt,
  explain,
  judgeItems,
  split,
  type EvalData,
  type EvalRecord,
  type Question,
  type System,
} from './evaluation';

const record = (over: Partial<EvalRecord>): EvalRecord => ({
  question: 'q1',
  ranking: [4, 2, 9, 1, 5, 3, 7, 8, 6, 0],
  rank: 1,
  answer: 'At 19:00.',
  abstained: false,
  correct: true,
  judged_correct: true,
  faithfulness: 1,
  groundedness: 1,
  claims: [],
  diagnosis: 'correct',
  ...over,
});
const question: Question = {
  id: 'q1',
  kind: 'plain',
  question: 'At what time is dinner?',
  answer: 'At 19:00.',
  doc: 'meals',
  evidence: 'Dinner is at 19:00',
};
const noAnswer: Question = {
  ...question,
  id: 'q2',
  kind: 'unanswerable',
  answer: null,
  doc: null,
  evidence: null,
};
const dense3: System = { id: 'dense_k3', label: 'MiniLM, k = 3', retriever: 'dense', k: 3 };
const closed: System = { id: 'closed_book', label: 'Closed book', retriever: null, k: 0 };

describe('evidenceInPrompt', () => {
  it('is true only when the evidence is among the top k', () => {
    expect(evidenceInPrompt(record({ rank: 3 }), 3)).toBe(true);
    expect(evidenceInPrompt(record({ rank: 4 }), 3)).toBe(false);
    expect(evidenceInPrompt(record({ rank: null }), 3)).toBe(false);
    expect(evidenceInPrompt(record({ rank: 1 }), 0)).toBe(false);
  });
});

describe('cellState', () => {
  it('marks retrieval as not applicable when there is nothing to find', () => {
    expect(cellState('retrieved', record({ rank: null }), noAnswer, 3)).toBe('na');
    expect(cellState('retrieved', record({ rank: 2 }), question, 3)).toBe('full');
    expect(cellState('retrieved', record({ rank: 5 }), question, 3)).toBe('none');
  });
  it('shows a half-supported answer as partial', () => {
    expect(cellState('faithful', record({ faithfulness: 0.5 }), question, 3)).toBe('part');
    expect(cellState('faithful', record({ faithfulness: 0 }), question, 3)).toBe('none');
    expect(cellState('correct', record({ correct: false }), question, 3)).toBe('none');
  });
});

describe('split', () => {
  it('counts answerable questions by where they were lost', () => {
    const records = [
      record({ question: 'q1' }),
      record({ question: 'q1', diagnosis: 'retrieval', correct: false }),
      record({ question: 'q1', diagnosis: 'generation', correct: false }),
      record({ question: 'q2', diagnosis: 'generation', correct: false }), // unanswerable: not counted
    ];
    expect(split(records, [question, noAnswer])).toEqual({
      correct: 1,
      retrieval: 1,
      generation: 1,
    });
  });
});

describe('explain', () => {
  it('names the half that lost the question', () => {
    const lost = record({ rank: 7, correct: false, diagnosis: 'retrieval' });
    expect(explain(lost, question, dense3)).toBe(
      'Lost in retrieval: the evidence was at rank 7, and only the top 3 went into the prompt.',
    );
    const wrong = record({ rank: 2, correct: false, diagnosis: 'generation' });
    expect(explain(wrong, question, dense3)).toContain('Lost in generation');
    expect(
      explain(
        record({ rank: null, correct: false, diagnosis: 'retrieval', ranking: [] }),
        question,
        closed,
      ),
    ).toContain('nothing was retrieved');
  });
  it('handles questions the handbook cannot answer', () => {
    expect(explain(record({ abstained: true }), noAnswer, dense3)).toContain('said so');
    expect(explain(record({ abstained: false, correct: false }), noAnswer, dense3)).toContain(
      'answered anyway',
    );
  });
});

describe('judgeItems', () => {
  const url = new URL(
    '../../../../public/data/m07_rag/l06_evaluating_rag/eval.json',
    import.meta.url,
  );
  const data = (JSON.parse(readFileSync(url, 'utf8')) as { data: EvalData }).data;

  it('builds every round from the exported data, half of them judged wrong', () => {
    const items = judgeItems(data);
    expect(items).toHaveLength(JUDGE_ROUNDS.length);
    for (const item of items) expect(item.excerpt.length).toBeGreaterThan(20);
    expect(items.filter((i) => i.supported).length).toBe(3);
    expect(items.filter((i) => i.judge !== i.supported).length).toBe(items.length / 2);
  });
});
