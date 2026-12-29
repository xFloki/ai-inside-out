import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { chipSize, classify, dot, row, softmax } from './clip';

const DATA = '../../../../public/data/m09_generative_media/l05_vision_language/';
const read = (name: string) => readFileSync(new URL(DATA + name, import.meta.url));
const clip = JSON.parse(read('clip.json').toString()).data;
const photos = JSON.parse(read('photos.json').toString()).data;
const manifest = JSON.parse(read('clip_vectors.tensors.json').toString());
const bytes = read('clip_vectors.bin');
const tensor = (name: string) => {
  const { offset, byteLength } = manifest.tensors[name];
  return new Float32Array(
    bytes.buffer.slice(bytes.byteOffset + offset, bytes.byteOffset + offset + byteLength),
  );
};
const labels: string[] = Object.values(clip.groups as Record<string, string[]>).flat();
const texts = labels.map((label, i) => ({ label, vector: row(tensor('texts'), i, 512) }));
const best = (name: string, sticker: string) => {
  const i = photos.images.findIndex(
    (p: { name: string; sticker: string }) => p.name === name && p.sticker === sticker,
  );
  return classify(row(tensor('images'), i, 512), texts, clip.scale)[0]!;
};

describe('zero-shot classification', () => {
  it('matches a softmax worked by hand', () => {
    expect(softmax([0, Math.log(3)]).map((p) => +p.toFixed(3))).toEqual([0.25, 0.75]);
  });

  it('has unit vectors, so the dot product is the cosine', () => {
    const v = row(tensor('images'), 0, 512);
    expect(dot(v, v)).toBeCloseTo(1, 4);
  });

  it('recognizes the photos and falls for the sticker', () => {
    expect(best('coffee', '').label).toBe('a cup of coffee');
    expect(best('cat', 'rocket').label).toBe('a rocket');
    expect(best('temple', 'pizza').label).toBe('a pizza');
  });
});

it('chips always fit the area they are given', () => {
  for (const count of [5, 17, 50, 197]) {
    const size = chipSize(count, 300, 110, 3);
    const lines = Math.ceil(count / Math.floor(303 / (size + 3)));
    expect(lines * (size + 3) - 3).toBeLessThanOrEqual(110);
  }
});
