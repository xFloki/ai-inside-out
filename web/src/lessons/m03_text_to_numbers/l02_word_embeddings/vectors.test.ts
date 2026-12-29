import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { analogyQuery, best, cosineToAll, prepare, unit } from './vectors';
import type { AnalogiesFile, GloveMapFile } from './data';

const dir = fileURLToPath(
  new URL('../../../../public/data/m03_text_to_numbers/l02_word_embeddings/', import.meta.url),
);
const json = <T>(name: string): T => JSON.parse(readFileSync(dir + name, 'utf8')).data as T;

const map = json<GloveMapFile>('glove_map.json');
const analogies = json<AnalogiesFile>('analogies.json');
const bytes = readFileSync(dir + 'glove_vectors.bin');
const table = prepare(
  map.words,
  new Int8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength),
  300,
);
const row = (word: string) => table.row.get(word) as number;

describe('word vectors in the browser', () => {
  it('reproduces the exported cosine similarities within the int8 rounding error', () => {
    for (const { a, b, cosine } of analogies.similarities) {
      const scores = cosineToAll(table, unit(table, row(a)));
      expect(Math.abs(scores[row(b)] - cosine)).toBeLessThan(0.01);
    }
  });

  it('finds the same nearest neighbors of king as Python', () => {
    const scores = cosineToAll(table, unit(table, row('king')));
    const found = best(table, scores, 4, new Set([row('king')])).map((s) => s.word);
    expect(found).toEqual(analogies.king_neighbors.slice(0, 4).map(([word]) => word));
  });

  it('answers the exported analogy examples like Python does', () => {
    let same = 0;
    let total = 0;
    for (const family of Object.values(analogies.glove)) {
      for (const { a, b, c, answers } of family.examples) {
        const query = analogyQuery(table, row(a), row(b), row(c));
        const exclude = new Set([row(a), row(b), row(c)]);
        const [top] = best(table, cosineToAll(table, query), 1, exclude);
        total += 1;
        if (top.word === answers[0]) same += 1;
      }
    }
    // int8 rounding may flip a near tie, so allow one disagreement.
    expect(total).toBe(36);
    expect(same).toBeGreaterThanOrEqual(total - 1);
  });

  it('returns an input word when the inputs are not left out', () => {
    const query = analogyQuery(table, row('man'), row('woman'), row('king'));
    const [top] = best(table, cosineToAll(table, query), 1);
    expect(top.word).toBe('king');
  });
});
