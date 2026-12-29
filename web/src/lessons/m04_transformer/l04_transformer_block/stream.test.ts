import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import {
  at,
  blockParameters,
  column,
  depthName,
  longest,
  thickness,
  visibility,
  type BlockFile,
  type StreamFile,
} from './stream';

const dir = new URL(
  '../../../../public/data/m04_transformer/l04_transformer_block/',
  import.meta.url,
);
const json = <T>(name: string) =>
  unwrapData<T>(JSON.parse(readFileSync(new URL(name, dir), 'utf8'))).data;
const stream = json<StreamFile>('stream.json');
const block = json<BlockFile>('block.json');

describe('exported residual stream', () => {
  it('has one more stream reading than blocks, for every token', () => {
    for (const s of stream.sentences) {
      expect(s.stream_norm).toHaveLength(stream.n_layer + 1);
      expect(s.attn_norm).toHaveLength(stream.n_layer);
      expect(s.mlp_norm).toHaveLength(stream.n_layer);
      expect(s.stream_norm[0]).toHaveLength(s.tokens.length);
      expect(s.top_tokens[stream.n_layer][0]).toHaveLength(3);
    }
  });

  it('ends on the prediction of the full model', () => {
    const mary = stream.sentences.find((s) => s.id === 'mary')!;
    const last = mary.tokens.length - 1;
    expect(mary.answer[last]).toBe(' Mary');
    expect(mary.top_tokens[stream.n_layer][last][0]).toBe(' Mary');
    expect(mary.answer_prob[stream.n_layer][last]).toBeCloseTo(
      mary.top_probs[stream.n_layer][last][0],
      3,
    );
    expect(mary.answer_prob[4][last]).toBeLessThan(0.01);
  });
});

describe('blockParameters', () => {
  it('reproduces the count of the Python block at the width of GPT-2 small', () => {
    expect(blockParameters(block.d_model)).toEqual(block.parameters);
  });

  it('puts about two thirds of the parameters in the MLP', () => {
    const p = blockParameters(1024);
    expect(p.mlp / p.total).toBeGreaterThan(0.66);
    expect(p.mlp / p.total).toBeLessThan(0.67);
  });
});

describe('drawing helpers', () => {
  it('scales thickness with the square root of the length', () => {
    expect(thickness(100, 400, 40)).toBeCloseTo(20);
    expect(thickness(0, 400, 40)).toBe(0);
  });

  it('ignores the start token when looking for the longest vector', () => {
    const mary = stream.sentences[0];
    expect(longest(mary)).toBeLessThan(Math.max(...column(mary.stream_norm, 0)));
    expect(longest(mary)).toBeGreaterThanOrEqual(mary.stream_norm[12][mary.tokens.length - 1]);
  });

  it('interpolates between stations and names them', () => {
    expect(at([0, 10, 30], 1.5)).toBe(20);
    expect(at([0, 10, 30], 9)).toBe(30);
    expect(depthName(0)).toBe('embeddings only');
    expect(depthName(3)).toBe('after block 3');
  });
});

describe('visibility', () => {
  it('lets an encoder read everything and a decoder only the past', () => {
    expect(
      visibility('encoder', 4, 0)
        .flat()
        .every((c) => c.open),
    ).toBe(true);
    const decoder = visibility('decoder', 4, 0);
    expect(decoder[1].map((c) => c.open)).toEqual([true, true, false, false]);
  });

  it('gives an encoder-decoder a full view of the source and a causal view of the target', () => {
    const cells = visibility('encoder-decoder', 3, 3);
    expect(cells[0].map((c) => c.via)).toEqual(['self', 'self', 'self', 'none', 'none', 'none']);
    expect(cells[4].map((c) => c.via)).toEqual(['cross', 'cross', 'cross', 'self', 'self', 'none']);
  });
});
