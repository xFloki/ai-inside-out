import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import {
  countWords,
  dodge,
  evidenceState,
  findSpan,
  holders,
  overlapWords,
  segments,
  toSpans,
  truncationPoints,
  type DocumentFile,
  type StrategyId,
  type SweepFile,
  type TruncationFile,
} from './chunking';

// The real exported files, so these tests fail if the export and the page drift apart.
const dir = new URL('../../../../public/data/m07_rag/l02_chunking/', import.meta.url);
const json = <T>(name: string) =>
  unwrapData<T>(JSON.parse(readFileSync(new URL(name, dir), 'utf8'))).data;
const sweep = json<SweepFile>('sweep.json');
const doc = json<DocumentFile>('document.json');
const truncation = json<TruncationFile>('truncation.json');
const STRATEGIES: StrategyId[] = ['fixed', 'sentence', 'recursive', 'structure'];

describe('segments', () => {
  it('cuts a hand-made example at every boundary', () => {
    // 0         10        20
    // aaaaaaaaaaaaaaa.....         chunk 0 = [0, 15)
    //           bbbbbbbbbbbbbb     chunk 1 = [10, 24)
    const segs = segments(30, [
      [0, 15],
      [10, 24],
    ]);
    expect(segs.map((s) => [s.start, s.end, s.chunks])).toEqual([
      [0, 10, [0]],
      [10, 15, [0, 1]],
      [15, 24, [1]],
      [24, 30, []],
    ]);
    expect(segs.map((s) => s.starts)).toEqual([[0], [1], [], []]);
  });

  it('marks exactly the highlighted span', () => {
    const segs = segments(20, [[0, 10]], [5, 12]);
    expect(segs.filter((s) => s.marked).map((s) => [s.start, s.end])).toEqual([
      [5, 10],
      [10, 12],
    ]);
  });

  it('covers every exported page exactly once, in every configuration', () => {
    for (const page of doc.pages) {
      for (const strategy of STRATEGIES) {
        page.chunks[strategy].forEach((row) =>
          row.forEach((flat) => {
            const segs = segments(page.text.length, toSpans(flat), page.questions[0].evidence);
            expect(segs[0].start).toBe(0);
            expect(segs[segs.length - 1].end).toBe(page.text.length);
            for (let i = 1; i < segs.length; i++) expect(segs[i].start).toBe(segs[i - 1].end);
            expect(segs.map((s) => page.text.slice(s.start, s.end)).join('')).toBe(page.text);
          }),
        );
      }
    }
  });
});

describe('evidenceState', () => {
  it('finds the chunk that holds the whole quote', () => {
    const spans = toSpans([0, 10, 10, 30, 30, 40]);
    expect(evidenceState(spans, [12, 20])).toEqual({ holder: 1, partial: [] });
  });

  it('reports a cut when a boundary falls inside the quote', () => {
    const spans = toSpans([0, 10, 10, 30]);
    expect(evidenceState(spans, [5, 15])).toEqual({ holder: null, partial: [0, 1] });
  });

  it('agrees with the ranks Python exported: rank 0 exactly when no chunk holds the evidence', () => {
    let cells = 0;
    for (const page of doc.pages) {
      for (const question of page.questions) {
        for (const strategy of STRATEGIES) {
          page.chunks[strategy].forEach((row, s) =>
            row.forEach((flat, o) => {
              const { holder } = evidenceState(toSpans(flat), question.evidence);
              expect(holder === null).toBe(question.rank[strategy][s][o] === 0);
              cells++;
            }),
          );
        }
      }
    }
    expect(cells).toBe(5 * 4 * 9 * 4);
  });

  it('finds the top hit among the page chunks when it lies on the same page', () => {
    const page = doc.pages[0];
    const pageIndex = doc.titles.indexOf(page.title);
    const [docIndex, start, end] = page.questions[0].top1.sentence[3][0];
    expect(docIndex).toBe(pageIndex);
    expect(findSpan(toSpans(page.chunks.sentence[3][0]), start, end)).toBeGreaterThanOrEqual(0);
  });
});

describe('exported grids', () => {
  it('have one cell per size and overlap, for every strategy and page', () => {
    expect(sweep.sizes).toEqual(doc.sizes);
    expect(sweep.overlaps).toEqual(doc.overlaps);
    for (const strategy of STRATEGIES) {
      expect(sweep.metrics[strategy].mrr.length).toBe(sweep.sizes.length);
      expect(sweep.metrics[strategy].mrr[0].length).toBe(sweep.overlaps.length);
      for (const page of doc.pages) {
        expect(page.chunks[strategy].length).toBe(doc.sizes.length);
        expect(page.chunks[strategy][0].length).toBe(doc.overlaps.length);
      }
    }
  });

  it('give one heading path per structure-aware chunk', () => {
    for (const page of doc.pages) {
      page.contexts.forEach((row, s) =>
        row.forEach((paths, o) =>
          expect(paths.length).toBe(page.chunks.structure[s][o].length / 2),
        ),
      );
    }
  });

  it('keep fixed-size chunks within the size the slider shows', () => {
    const page = doc.pages[0];
    doc.sizes.forEach((size, s) => {
      for (const [a, b] of toSpans(page.chunks.fixed[s][0])) {
        expect(countWords(page.text.slice(a, b))).toBeLessThanOrEqual(size);
      }
    });
  });

  it('match the per-question ranks with the summary metrics', () => {
    const ranks = sweep.ranks.fixed[3][2];
    const recall3 = ranks.filter((r) => r > 0 && r <= 3).length / ranks.length;
    expect(recall3).toBeCloseTo(sweep.metrics.fixed.recall_at_3[3][2] ?? -1, 4);
    const cut = ranks.filter((r) => r === 0).length / ranks.length;
    expect(cut).toBeCloseTo(sweep.metrics.fixed.cut[3][2] ?? -1, 4);
  });
});

describe('overlapWords', () => {
  it('turns a fraction of the size into words', () => {
    expect(overlapWords(60, 0.25)).toBe(15);
    expect(overlapWords(20, 0.1)).toBe(2);
    expect(overlapWords(320, 0)).toBe(0);
  });
});

describe('truncationPoints', () => {
  it('splits the questions into seen and unseen as the export counted them', () => {
    truncation.limits.forEach((_, i) => {
      const points = truncationPoints(truncation, i);
      expect(points.filter((p) => p.seen).length).toBe(truncation.results[i].seen.n);
      expect(points.filter((p) => !p.seen).length).toBe(truncation.results[i].unseen.n);
    });
  });

  it('reproduces recall@1 from the ranks', () => {
    truncation.limits.forEach((_, i) => {
      const points = truncationPoints(truncation, i);
      const recall = points.filter((p) => p.rank === 1).length / points.length;
      expect(recall).toBeCloseTo(truncation.results[i].recall_at_1, 4);
    });
  });
});

describe('holders', () => {
  it('lists every chunk that contains the whole evidence', () => {
    const spans: [number, number][] = [
      [0, 15],
      [10, 30],
      [12, 40],
    ];
    expect(holders(spans, [12, 28])).toEqual([1, 2]); // overlap: two chunks hold it
    expect(holders(spans, [14, 35])).toEqual([2]);
    expect(holders(spans, [5, 20])).toEqual([]); // cut by every boundary
  });
});

describe('dodge', () => {
  it('moves only the dots that would overlap, and only within a row', () => {
    const dots = [
      { x: 10, row: 1 },
      { x: 14, row: 1 },
      { x: 17, row: 1 },
      { x: 60, row: 1 },
      { x: 12, row: 2 },
    ];
    expect(dodge(dots, 10, 9)).toEqual([0, -9, 9, 0, 0]);
  });
});
