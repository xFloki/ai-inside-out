import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import {
  dequantize,
  GPT,
  type GPTConfig,
  type WeightsManifest,
} from '@lessons/m04_transformer/_shared/gpt';
import { blockInputs, LESSON, reusable, surviving } from './survive';

const root = process.env.AIO_DATA_DIR ?? resolve(import.meta.dirname, '../../../../public/data');
const read = <T>(path: string): T => JSON.parse(readFileSync(resolve(root, path), 'utf8')) as T;
const GPT_LESSON = 'm04_transformer/l05_build_a_gpt';
const model = read<{
  data: { config: GPTConfig; vocab: string[]; checkpoints: { name: string }[] };
}>(`${GPT_LESSON}/model.json`).data;
const name = model.checkpoints.at(-1)!.name;
const manifest = read<WeightsManifest>(`${GPT_LESSON}/${name}.tensors.json`);
const bytes = readFileSync(resolve(root, GPT_LESSON, manifest.file));
const gpt = new GPT(
  model.config,
  model.vocab,
  dequantize(manifest, new Int8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength)),
);
const exported = read<{
  data: {
    before: string;
    edits: { name: string; text: string; same: number[][]; to_read: number }[];
  };
}>(`${LESSON}/edits.json`).data;

describe('what survives an edit', () => {
  const before = gpt.encode(exported.before);
  for (const edit of exported.edits) {
    it(`agrees with Python: ${edit.name}`, () => {
      const after = gpt.encode(edit.text);
      const same = surviving(blockInputs(gpt, before), blockInputs(gpt, after));
      expect(same.map((row) => row.map(Number))).toEqual(edit.same);
      expect(after.length - reusable(before, after)).toBe(edit.to_read);
    });
  }

  it('always leaves the last token to read', () => {
    expect(reusable([1, 2, 3], [1, 2, 3])).toBe(2);
    expect(reusable([], [1])).toBe(0);
  });
});
