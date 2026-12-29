import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors, unwrapData, type TensorManifest } from '@core/data';
import {
  TOUR,
  attentionRow,
  headFocus,
  softLookup,
  type SentencesFile,
  type Toy,
} from './attention';

// The real exported files, so these tests fail if the export and the page drift apart.
const dir = new URL(
  '../../../../public/data/m04_transformer/l01_attention_intuition/',
  import.meta.url,
);
const json = <T>(name: string) =>
  unwrapData<T>(JSON.parse(readFileSync(new URL(name, dir), 'utf8'))).data;
const toy = json<Toy>('toy.json');
const info = json<SentencesFile>('sentences.json');
const manifest = JSON.parse(
  readFileSync(new URL('attention.tensors.json', dir), 'utf8'),
) as TensorManifest;
const bin = readFileSync(new URL('attention.bin', dir));
const tensors = parseTensors(
  manifest,
  bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength),
);

describe('attentionRow', () => {
  it('reads the row each preset describes', () => {
    for (const preset of info.presets) {
      const row = attentionRow(tensors[preset.sentence], preset.layer, preset.head, preset.source);
      expect(row.indexOf(Math.max(...row))).toBe(preset.target);
      expect(row[preset.target]).toBeCloseTo(preset.weight, 2);
    }
  });

  it('returns weights that sum to 1 and never look ahead', () => {
    const row = attentionRow(tensors.animal, 4, 3, 5);
    expect(row.reduce((a, b) => a + b, 0)).toBeCloseTo(1, 1);
    expect(row.slice(6).every((w) => w === 0)).toBe(true);
  });
});

describe('headFocus', () => {
  it('finds the head that links "it" to "animal"', () => {
    const tokens = info.sentences[0].tokens;
    const focus = headFocus(tensors.animal, tokens.indexOf(' it'));
    expect(focus).toHaveLength(12);
    expect(focus[4][3]).toBeGreaterThan(0.9);
    // On " tired", head 5 of layer 5 is parked on the start token: nothing else gets weight.
    expect(headFocus(tensors.animal, tokens.indexOf(' tired'))[5][5]).toBeLessThan(0.05);
  });
});

describe('softLookup', () => {
  it('matches the Python export at sharpness 1', () => {
    const result = softLookup(toy, toy.query, 1);
    result.weights.forEach((w, i) => expect(w).toBeCloseTo(toy.weights[i], 4));
    result.scores.forEach((s, i) => expect(s).toBeCloseTo(toy.scores[i], 3));
    result.output.forEach((o, i) => expect(o).toBeCloseTo(toy.output[i], 4));
    expect(result.dots).toEqual(toy.dot_products);
  });

  it('matches Python for every alternative query', () => {
    for (const option of toy.queries) {
      const result = softLookup(toy, option.query, 1);
      result.weights.forEach((w, i) => expect(w).toBeCloseTo(option.weights[i], 4));
    }
  });

  it('spreads out for a silent query and picks one key for a loud one', () => {
    expect(softLookup(toy, toy.query, 0).weights).toEqual([0.25, 0.25, 0.25, 0.25]);
    expect(softLookup(toy, toy.query, 4).weights[0]).toBeGreaterThan(0.999);
  });
});

describe('TOUR', () => {
  it('lists the titles of the exported presets, in order', () => {
    expect([...TOUR]).toEqual(info.presets.map((p) => p.title));
  });
});
