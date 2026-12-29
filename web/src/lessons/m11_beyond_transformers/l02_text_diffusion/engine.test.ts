import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors } from '@core/data';
import { createRng } from '@core/rng';
import { decode, encode, forward, LENGTH, MASK, unmaskRound } from './engine';

const dir = new URL(
  '../../../../public/data/m11_beyond_transformers/l02_text_diffusion/',
  import.meta.url,
);
const json = (name: string) => JSON.parse(readFileSync(new URL(name, dir), 'utf8'));
const bytes = readFileSync(new URL('diffusion.bin', dir));
const weights = parseTensors(
  json('diffusion.tensors.json'),
  bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer,
);

describe('the diffusion model in the browser', () => {
  it('gives the logits Python exported', () => {
    const { text, positions, logits } = json('reference.json').data;
    const ours = forward(weights, encode(text));
    positions.forEach((t: number, row: number) => {
      logits[row].forEach((expected: number, i: number) => {
        expect(ours[t * (MASK + 1) + i]).toBeCloseTo(expected, 2);
      });
    });
  });

  it('fills a gap so that it agrees with the words around it', () => {
    let canvas = encode('the ##### key opens the green ######');
    const rng = createRng(0);
    for (let round = 0; round < 11; round++) canvas = unmaskRound(weights, canvas, 1, rng);
    expect(canvas).toHaveLength(LENGTH);
    expect(decode(canvas)).toMatch(/^the green key opens the green /);
  });
});
