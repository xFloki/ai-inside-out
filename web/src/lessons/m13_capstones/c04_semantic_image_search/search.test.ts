import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors } from '@core/data';
import { LESSON, clipLoss, dot, rank, row, type IndexData } from './search';

const folder = `public/data/${LESSON}`;
const info: IndexData = JSON.parse(readFileSync(`${folder}/index.json`, 'utf8')).data;
const bytes = readFileSync(`${folder}/vectors.bin`);
const vectors = parseTensors(
  JSON.parse(readFileSync(`${folder}/vectors.tensors.json`, 'utf8')),
  bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
);
const photos = vectors.photos.data as Float32Array;
const texts = vectors.texts.data as Float32Array;

describe('rank', () => {
  it('finds the photos Python finds, with and without the correction', () => {
    for (const [mode, usual] of [
      ['clip', undefined],
      ['corrected', info.usual],
    ] as const) {
      const same = info.sentences.filter((_, i) => {
        const ours = rank(photos, row(texts, i), usual).slice(0, 3);
        return ours.every((hit, j) => info.photos[hit.index] === info.reference[mode][i][j]);
      });
      expect(same.length / info.sentences.length).toBeGreaterThan(0.98);
    }
  });
  it('puts a photo first when the photo itself is the query', () => {
    expect(rank(photos, row(photos, 7))[0].index).toBe(7);
  });
});

describe('clipLoss', () => {
  it('matches Python on the batch of the page', () => {
    const table = info.batch.map(({ photo }) =>
      info.batch.map(({ caption }) =>
        dot(row(photos, info.photos.indexOf(photo)), row(texts, info.sentences.indexOf(caption))),
      ),
    );
    for (const [scale, loss] of Object.entries(info.batch_loss)) {
      expect(clipLoss(table, Number(scale))).toBeCloseTo(loss, 4);
    }
  });
});
