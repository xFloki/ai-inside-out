import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors } from '@core/data';
import {
  LESSON,
  Session,
  Tokenizer,
  candidates,
  dequantize,
  pick,
  type ModelInfo,
  type Weights,
} from './story';

const folder = `public/data/${LESSON}`;
const info: ModelInfo = JSON.parse(readFileSync(`${folder}/model.json`, 'utf8')).data;
const read = (name: string) => {
  const bytes = readFileSync(`${folder}/${name}.bin`);
  return parseTensors(
    JSON.parse(readFileSync(`${folder}/${name}.tensors.json`, 'utf8')),
    bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
  );
};
const name = `step_${String(info.checkpoints.at(-1)).padStart(5, '0')}`;
const ints = read(name);
const scales = read(`${name}_scales`);
const weights: Weights = Object.fromEntries(
  Object.keys(ints).map((k) => [k, dequantize(ints[k].data, scales[k].data)]),
);
const tokenizer = new Tokenizer(info.alphabet, info.merges);

describe('Tokenizer', () => {
  it('splits text like Python and puts it back together', () => {
    expect([0, ...tokenizer.encode(info.reference.prompt)]).toEqual(info.reference.ids);
    const text = 'Lily said, "Hi!"\n\nShe had 3 red balls.';
    expect(tokenizer.decode(tokenizer.encode(text))).toBe(text);
  });
  it('leaves out characters without a token', () => {
    expect(tokenizer.encode('漢')).toEqual([]);
  });
});

describe('Session', () => {
  it('computes the logits Python computes', () => {
    const session = new Session(weights, info.config);
    let logits: Float32Array = new Float32Array();
    for (const id of info.reference.ids) logits = session.step(id);
    const worst = Math.max(...logits.map((v, i) => Math.abs(v - info.reference.logits[i])));
    expect(worst).toBeLessThan(2e-3);
  });
  it('writes the same story at temperature 0', () => {
    const session = new Session(weights, info.config);
    let logits: Float32Array = new Float32Array();
    for (const id of info.reference.ids) logits = session.step(id);
    const written: number[] = [];
    while (written.length < 40) {
      const id = pick(candidates(logits, 0, 1), 0.5);
      if (id === 0) break;
      written.push(id);
      logits = session.step(id);
    }
    expect(tokenizer.decode(written)).toBe(info.reference.greedy);
  });
});

describe('sampling', () => {
  const logits = Float32Array.from([0.6, 0.3, 0.1], Math.log);
  it('keeps the smallest group that reaches top-p', () => {
    expect(candidates(logits, 1, 0.5).map((c) => c.id)).toEqual([0]);
    expect(candidates(logits, 1, 0.8).map((c) => c.id)).toEqual([0, 1]);
    expect(candidates(logits, 1, 1)).toHaveLength(3);
  });
  it('picks in proportion to the kept probabilities', () => {
    const kept = candidates(logits, 1, 0.8);
    expect(pick(kept, 0.6)).toBe(0);
    expect(pick(kept, 0.7)).toBe(1);
  });
});
