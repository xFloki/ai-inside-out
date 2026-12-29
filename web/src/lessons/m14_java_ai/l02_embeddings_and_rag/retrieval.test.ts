import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { answerRank, found, LESSON, splitEvidence, type Retrieval } from './retrieval';

const data = (
  JSON.parse(readFileSync(`public/data/${LESSON}/retrieval.json`, 'utf8')) as { data: Retrieval }
).data;

describe('the exported searches', () => {
  it('finds 3 of 7 answers by counting words and all 7 with the model, at k = 1', () => {
    expect(data.questions.filter((q) => q.answerChunk !== null)).toHaveLength(7);
    expect(found(data.questions, 'words', 1)).toBe(3);
    expect(found(data.questions, 'minilm', 1)).toBe(7);
  });

  it('has no score that separates the unanswerable question from the answerable ones', () => {
    const top = (i: number) => data.questions[i].search.minilm.ranking[0].score;
    expect(data.questions[7].answerChunk).toBeNull();
    expect(top(7)).toBeGreaterThan(top(5));
  });

  it('answers exactly when the evidence is in the prompt', () => {
    for (const q of data.questions)
      for (const e of ['words', 'minilm'] as const)
        for (const asked of q.search[e].asked) {
          const inPrompt = (answerRank(q, e) ?? Infinity) <= asked.k;
          expect(!asked.answer.includes('do not say')).toBe(inPrompt);
        }
  });

  it('quotes evidence that is in the chunk', () => {
    for (const q of data.questions)
      if (q.answerChunk !== null)
        expect(splitEvidence(data.chunks[q.answerChunk].text, q.evidence)[1]).toBe(q.evidence);
  });
});
