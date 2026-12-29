import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { contentWords, keywordScores, semanticScores, top } from './search';
import type { CorpusFile, QueriesFile } from './data';

const dir = fileURLToPath(
  new URL('../../../../public/data/m03_text_to_numbers/l03_sentence_embeddings/', import.meta.url),
);
const json = <T>(name: string): T => JSON.parse(readFileSync(dir + name, 'utf8')).data as T;
const floats = (name: string): Float32Array => {
  const bytes = readFileSync(dir + name);
  return new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4);
};

const corpus = json<CorpusFile>('corpus.json');
const { queries } = json<QueriesFile>('queries.json');
const corpusVectors = floats('corpus_vectors.bin');
const queryVectors = floats('query_vectors.bin');
const texts = corpus.sentences.map((s) => s.text);

describe('search in the browser', () => {
  it('ranks by meaning exactly like the Python export', () => {
    queries.forEach((query, i) => {
      const vector = queryVectors.subarray(i * corpus.dim, (i + 1) * corpus.dim);
      const hits = top(semanticScores(vector, corpusVectors, corpus.dim), 5);
      expect(hits.map((h) => h.index)).toEqual(query.semantic.map((h) => h.index));
      hits.forEach((hit, j) => expect(hit.score).toBeCloseTo(query.semantic[j].score, 3));
    });
  });

  it('ranks by shared words exactly like the Python export', () => {
    for (const query of queries) {
      const hits = top(keywordScores(query.text, texts), 5, -1, 0);
      expect(hits.map((h) => h.index)).toEqual(query.keyword.map((h) => h.index));
      hits.forEach((hit, j) => expect(hit.score).toBeCloseTo(query.keyword[j].score, 3));
    }
  });

  it('drops function words and punctuation', () => {
    expect([...contentWords('How do I get my money back?')].sort()).toEqual([
      'back',
      'get',
      'money',
    ]);
  });

  it('finds a sentence itself first, with similarity 1', () => {
    const vector = corpusVectors.subarray(0, corpus.dim);
    const [first] = top(semanticScores(vector, corpusVectors, corpus.dim), 1);
    expect(first.index).toBe(0);
    expect(first.score).toBeCloseTo(1, 4);
  });
});
