import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import {
  COLUMNS,
  DEFAULT_QUESTION,
  bm25Search,
  buildBoard,
  longLabel,
  rrfPart,
  shortLabel,
  tokenize,
  type Bm25Index,
  type ChunksFile,
  type MetricsFile,
  type RankingsFile,
  snippet,
} from './ranking';

// The real exported files, so these tests fail if the export and the page drift apart.
const dir = new URL('../../../../public/data/m07_rag/l05_hybrid_and_rerank/', import.meta.url);
const json = <T>(name: string) =>
  unwrapData<T>(JSON.parse(readFileSync(new URL(name, dir), 'utf8'))).data;
const index = json<Bm25Index>('bm25_index.json');
const rankings = json<RankingsFile>('rankings.json');
const { chunks } = json<ChunksFile>('chunks.json');
const metrics = json<MetricsFile>('metrics.json');

describe('tokenize', () => {
  it('lowercases and keeps runs of letters and digits, as bm25.py does', () => {
    expect(tokenize('What does fault code E-417 mean?')).toEqual([
      'what',
      'does',
      'fault',
      'code',
      'e',
      '417',
      'mean',
    ]);
    expect(tokenize('…')).toEqual([]);
  });
});

describe('bm25Search, the browser port of BM25', () => {
  it('reproduces the Python top 10 of every question: same chunks, same order, same scores', () => {
    expect(rankings.questions).toHaveLength(48);
    for (const question of rankings.questions) {
      const { terms, hits } = bm25Search(index, question.question);
      const expected = question.top.bm25;
      expect(hits.slice(0, expected.length).map((hit) => hit.chunk)).toEqual(
        expected.map(([chunk]) => chunk),
      );
      expected.forEach(([, score], i) => expect(hits[i].score).toBeCloseTo(score, 3));
      expect(terms.map((t) => t.term)).toEqual(question.bm25_terms.map((t) => t.term));
      terms.forEach((term, j) => {
        expect(term.df).toBe(question.bm25_terms[j].df);
        expect(term.idf).toBeCloseTo(question.bm25_terms[j].idf, 4);
      });
      question.bm25_contributions.forEach((row, i) =>
        row.forEach((value, j) => expect(hits[i].contributions[j]).toBeCloseTo(value, 3)),
      );
    }
  });

  it('returns nothing for words the handbook never uses', () => {
    expect(bm25Search(index, 'zeppelin').hits).toEqual([]);
    expect(bm25Search(index, '').hits).toEqual([]);
  });

  it('ignores chunk length when b is 0', () => {
    const { hits } = bm25Search(index, 'generator', index.k1, 0);
    const sameTf = hits.filter(
      (hit) => index.postings.generator.find(([chunk]) => chunk === hit.chunk)![1] === 1,
    );
    expect(sameTf.length).toBeGreaterThan(1);
    for (const hit of sameTf) expect(hit.score).toBeCloseTo(sameTf[0].score, 10);
  });
});

describe('the exported rankings', () => {
  it('RRF scores are the sum of 1 / (k + rank) over the two source lists', () => {
    for (const question of rankings.questions) {
      question.top.rrf.forEach(([, score], i) => {
        const [lexical, dense] = question.rrf_ranks[i];
        expect(rrfPart(lexical, rankings.rrf_k) + rrfPart(dense, rankings.rrf_k)).toBeCloseTo(
          score,
          5,
        );
      });
    }
  });

  it('the default question tells the story the page tells', () => {
    const q = rankings.questions.find((x) => x.id === DEFAULT_QUESTION)!;
    expect(q.question).toBe('Who prepares the food?');
    expect(q.gold_rank.bm25).toBeNull();
    expect(q.gold_rank.dense).toBe(2);
    expect(q.gold_rank.rrf).toBe(10);
    expect(q.gold_rank.rerank).toBe(1);
  });

  it('metrics cover every method and kind', () => {
    for (const { id } of metrics.methods) {
      for (const kind of metrics.kinds) {
        for (const metric of metrics.metrics) {
          const value = metrics.table[id][kind][metric];
          expect(value).toBeGreaterThanOrEqual(0);
          expect(value).toBeLessThanOrEqual(1);
        }
      }
    }
    expect(metrics.n_chunks).toBe(chunks.length);
  });
});

describe('buildBoard', () => {
  it('parks the gold chunk under a column that does not show it, and links its path', () => {
    const q = rankings.questions.find((x) => x.id === DEFAULT_QUESTION)!;
    const { cells, links } = buildBoard(q, 8);
    const gold = cells.filter((cell) => cell.chunk === q.gold);
    expect(gold.map((cell) => [cell.column, cell.slot, cell.rank, cell.parked])).toEqual([
      [0, 8, null, true], // BM25 never returned it
      [1, 1, 2, false], // dense: rank 2
      [2, 8, 10, true], // RRF: rank 10, below the 8 rows shown
      [3, 0, 1, false], // reranked: rank 1
    ]);
    const path = links.filter((link) => link.chunk === q.gold);
    expect(path.map((link) => [link.fromColumn, link.fromSlot, link.toSlot])).toEqual([
      [0, 8, 1],
      [1, 1, 8],
      [2, 8, 0],
    ]);
  });

  it('has no gold cell for a question the handbook cannot answer', () => {
    const q = rankings.questions.find((x) => x.gold === null)!;
    const { cells } = buildBoard(q, 10);
    expect(cells).toHaveLength(COLUMNS.length * 10);
    expect(cells.every((cell) => !cell.parked)).toBe(true);
  });

  it('links only chunks that two neighboring columns share', () => {
    for (const q of rankings.questions) {
      const { cells, links } = buildBoard(q, 10);
      for (const link of links) {
        const from = cells.find(
          (c) => c.column === link.fromColumn && c.slot === link.fromSlot && c.chunk === link.chunk,
        );
        const to = cells.find(
          (c) =>
            c.column === link.fromColumn + 1 && c.slot === link.toSlot && c.chunk === link.chunk,
        );
        expect(from && to).toBeTruthy();
      }
    }
  });
});

describe('labels', () => {
  it('names a chunk by page and paragraph', () => {
    const chunk = chunks.find((c) => c.id === '06_kitchen_and_meals#2')!;
    expect(shortLabel(chunk)).toBe('06·2');
    expect(longLabel(chunk)).toBe('Kitchen and meals ¶2');
  });
});

describe('snippet', () => {
  it('starts near the passage with the best terms and marks the matches', () => {
    const text = `E-204 means heat. ${'Nothing to see here. '.repeat(8)}E-417 means the generator failed.`;
    const parts = snippet(
      text,
      new Map([
        ['e', 6],
        ['417', 3],
      ]),
    );
    expect(parts[0].text).toBe('… ');
    expect(parts.filter((p) => p.hit).map((p) => p.text)).toEqual(['E', '417']);
  });
  it('keeps the whole text when the match is at the start', () => {
    const parts = snippet('The generator starts.', new Map([['generator', 1]]));
    expect(parts.map((p) => p.text).join('')).toBe('The generator starts.');
  });
});
