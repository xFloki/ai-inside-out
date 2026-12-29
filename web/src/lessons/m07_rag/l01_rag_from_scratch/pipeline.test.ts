import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors, unwrapData, type TensorManifest } from '@core/data';
import {
  VIEWS,
  excerpt,
  hitRateRows,
  outcome,
  placeLabels,
  boxTouchesCircle,
  boxesOverlap,
  placeQuestionLabel,
  QUESTION_LABEL,
  RANK_LABEL,
  rankOrder,
  ranks,
  sceneState,
  splitPrompt,
  squash,
  wordCount,
  type ChunksFile,
  type QuestionsFile,
} from './pipeline';

// The real exported files, so these tests fail if the export and the page drift apart.
const dir = new URL('../../../../public/data/m07_rag/l01_rag_from_scratch/', import.meta.url);
const json = <T>(name: string) =>
  unwrapData<T>(JSON.parse(readFileSync(new URL(name, dir), 'utf8'))).data;
const index = json<ChunksFile>('chunks.json');
const file = json<QuestionsFile>('questions.json');
const manifest = JSON.parse(
  readFileSync(new URL('embeddings.tensors.json', dir), 'utf8'),
) as TensorManifest;
const bin = readFileSync(new URL('embeddings.bin', dir));
const tensors = parseTensors(
  manifest,
  bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength),
);

describe('the exported index', () => {
  it('has one vector per chunk and per recorded question', () => {
    expect(tensors.chunks.shape).toEqual([index.chunks.length, index.embedder.dim]);
    expect(tensors.questions.shape).toEqual([file.questions.length, index.embedder.dim]);
  });

  it('scores are the dot product of the question vector with every chunk vector', () => {
    const dim = index.embedder.dim;
    file.questions.forEach((trace, q) => {
      const query = tensors.questions.data.subarray(q * dim, (q + 1) * dim);
      for (const id of [0, 17, trace.top[0], index.chunks.length - 1]) {
        const chunk = tensors.chunks.data.subarray(id * dim, (id + 1) * dim);
        let dot = 0;
        for (let i = 0; i < dim; i++) dot += query[i] * chunk[i];
        expect(dot).toBeCloseTo(trace.scores[id], 4);
      }
    });
  });
});

describe('rankOrder and ranks', () => {
  it('orders by score, best first, lower id first on a tie', () => {
    expect(rankOrder([0.1, 0.9, 0.5, 0.9])).toEqual([1, 3, 2, 0]);
    expect(ranks([0.1, 0.9, 0.5, 0.9])).toEqual([4, 1, 3, 2]);
  });

  it('reproduces the retrieved chunks and the evidence rank of every recorded question', () => {
    for (const trace of file.questions) {
      const order = rankOrder(trace.scores);
      expect(order.slice(0, index.settings.top_k)).toEqual(trace.top);
      const rank = ranks(trace.scores);
      const best = trace.relevant.length ? Math.min(...trace.relevant.map((id) => rank[id])) : null;
      expect(best).toBe(trace.gold_rank);
      expect(trace.hit).toBe(best !== null && best <= index.settings.top_k);
    }
  });
});

describe('outcome', () => {
  it('finds the two misses and the two questions the handbook cannot answer', () => {
    const count = (kind: string) => file.questions.filter((q) => outcome(q) === kind).length;
    expect(count('retrieved')).toBe(8);
    expect(count('missed')).toBe(2);
    expect(count('unanswerable')).toBe(2);
  });
});

describe('sceneState', () => {
  const n = VIEWS.length;
  it('rests on the finished view of the current step', () => {
    for (let step = 0; step < n; step++) {
      expect(sceneState(step, n)).toEqual({ view: step, progress: 1, check: 0 });
    }
  });
  it('builds the next view on the way to it', () => {
    expect(sceneState(0.25, n)).toEqual({ view: 1, progress: 0.25, check: 0 });
    expect(sceneState(2.5, n)).toEqual({ view: 3, progress: 0.5, check: 0 });
  });
  it('uses the last step for the comparison with the reference', () => {
    expect(sceneState(n - 0.5, n)).toEqual({ view: n - 1, progress: 1, check: 0.5 });
    expect(sceneState(n, n)).toEqual({ view: n - 1, progress: 1, check: 1 });
  });
});

describe('placeLabels', () => {
  it('keeps every rank label clear of the question and of the other labels', () => {
    for (const [width, height] of [
      [480, 300],
      [310, 210],
    ]) {
      const at = (p: { x: number; y: number }) => ({
        x: 18 + ((p.x + 1) / 2) * (width - 36),
        y: 18 + ((1 - p.y) / 2) * (height - 36),
      });
      for (const q of file.questions) {
        const labels = placeLabels(
          q.top.map((id) => at(index.chunks[id])),
          at(q),
          { width, height },
        );
        expect(labels).toHaveLength(q.top.length);
        labels.forEach((label, i) => {
          for (const other of [at(q), ...labels.slice(i + 1)]) {
            expect(Math.hypot(label.x - other.x, label.y - other.y)).toBeGreaterThan(11);
          }
        });
      }
    }
  });
});

describe('excerpt', () => {
  it('returns short text whole', () => {
    expect(excerpt('one  two\nthree', null)).toEqual({
      before: 'one two three',
      hit: '',
      after: '',
      clippedStart: false,
      clippedEnd: false,
    });
  });

  it('cuts long text on a word boundary', () => {
    const cut = excerpt('alpha beta gamma delta epsilon', null, 14);
    expect(cut.before).toBe('alpha beta');
    expect(cut.clippedEnd).toBe(true);
  });

  it('keeps the whole evidence quote of every relevant chunk, however short the excerpt', () => {
    for (const trace of file.questions) {
      for (const id of trace.relevant) {
        const cut = excerpt(index.chunks[id].text, trace.evidence, 110);
        expect(cut.hit).toBe(squash(trace.evidence!));
        const joined = cut.before + cut.hit + cut.after;
        expect(squash(index.chunks[id].text)).toContain(joined);
      }
    }
  });

  it('finds no evidence in a chunk that does not contain it', () => {
    const trace = file.questions.find((q) => outcome(q) === 'missed')!;
    for (const id of trace.top) {
      expect(excerpt(index.chunks[id].text, trace.evidence).hit).toBe('');
    }
  });
});

describe('splitPrompt', () => {
  it('takes every recorded prompt apart into its retrieved chunks and the question', () => {
    for (const trace of file.questions) {
      const parts = splitPrompt(trace.prompt);
      expect(parts.header).toBe('Handbook excerpts:');
      expect(parts.excerpts.map((e) => e.number)).toEqual([1, 2, 3, 4]);
      parts.excerpts.forEach((part, i) => {
        const chunk = index.chunks[trace.top[i]];
        expect(part.title).toBe(chunk.title);
        expect(part.text).toBe(squash(chunk.text));
      });
      expect(parts.question).toBe(`Question: ${trace.question}`);
      expect(wordCount(trace.prompt)).toBeGreaterThan(250);
    }
  });
});

describe('hitRateRows', () => {
  it('lists all questions first, then each kind, at the chosen k', () => {
    const position = file.evaluation.k.indexOf(4);
    const rows = hitRateRows(file.evaluation, position);
    expect(rows.map((r) => r.label)).toEqual(['all questions', 'keyword', 'paraphrase', 'plain']);
    expect(rows.map((r) => r.n)).toEqual([46, 12, 22, 12]);
    expect(rows[0].rate).toBeCloseTo(41 / 46, 4);
    // A weighted mean of the kinds gives the overall rate back.
    const mean = rows.slice(1).reduce((sum, r) => sum + r.rate * r.n, 0) / rows[0].n;
    expect(mean).toBeCloseTo(rows[0].rate, 3);
  });
});

describe('placeQuestionLabel', () => {
  const bounds = { width: 300, height: 300 };
  const question = { x: 150, y: 150 };
  it('stays on the right when nothing is there', () => {
    expect(placeQuestionLabel(question, [{ x: 50, y: 150 }], [], bounds).x).toBeGreaterThan(150);
  });
  it('leaves both sides when links run left and right', () => {
    const spot = placeQuestionLabel(
      question,
      [
        { x: 50, y: 150 },
        { x: 250, y: 150 },
      ],
      [],
      bounds,
    );
    expect(spot.x).toBe(150);
  });
  it('moves off a dot of the crowd when another spot is as free', () => {
    const crowd = [{ x: 190, y: 150 }];
    const spot = placeQuestionLabel(question, [], [], bounds, crowd);
    expect(Math.abs(spot.y - 150) > 9 || spot.x < 150).toBe(true);
  });
  it('keeps the word inside the map', () => {
    expect(placeQuestionLabel({ x: 290, y: 150 }, [], [], bounds).x).toBeLessThan(290);
  });
  it.each([
    ['desktop', 480, 300],
    ['a 360 px phone', 294, 210],
    ['a wider phone', 340, 210],
  ])('covers no rank and no ring for any recorded question, on %s', (_, width, height) => {
    const at = (p: { x: number; y: number }) => ({
      x: 18 + ((p.x + 1) / 2) * (width - 36),
      y: 18 + ((1 - p.y) / 2) * (height - 36),
    });
    const problems: string[] = [];
    for (const q of file.questions) {
      const top = q.top.map((id) => at(index.chunks[id]));
      const gold = q.relevant.map((id) => at(index.chunks[id]));
      const labels = placeLabels(top, at(q), { width, height });
      const crowd = index.chunks.map(at);
      const spot = placeQuestionLabel(at(q), top, gold, { width, height }, crowd, labels);
      labels.forEach((label, i) => {
        if (boxesOverlap(spot, QUESTION_LABEL, label, RANK_LABEL))
          problems.push(`${q.id}: rank ${i + 1}`);
      });
      if (gold.some((dot) => boxTouchesCircle(spot, QUESTION_LABEL, dot, 11)))
        problems.push(`${q.id}: evidence ring`);
      if (top.some((dot) => boxTouchesCircle(spot, QUESTION_LABEL, dot, 8)))
        problems.push(`${q.id}: ring`);
    }
    expect(problems).toEqual([]);
  });
});
