import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { explain, LESSON, partsOf, QWEN4_NOTES, type ModelFile, type Qwen4File } from './lines';

const load = <T>(name: string): T =>
  JSON.parse(readFileSync(`public/data/${LESSON}/${name}.json`, 'utf8')).data as T;

const models = load<ModelFile[]>('models');
const qwen4 = load<Qwen4File>('qwen4');

describe('the config reader', () => {
  it('has something to say about every line of every model', () => {
    for (const model of models)
      for (const key of Object.keys(model.config))
        expect(explain(key, model.config), `${model.id}.${key}`).not.toBe('');
  });

  it('counts the sharing of keys from the file', () => {
    const smol = models.find((m) => m.id === 'smollm3')!;
    expect(explain('num_key_value_heads', smol.config)).toContain('4 times smaller');
  });

  it('lights positions only where they are learned', () => {
    const gpt2 = models.find((m) => m.id === 'gpt2')!;
    expect(partsOf('n_positions', gpt2.config)).toEqual(['positions']);
    expect(partsOf('max_position_embeddings', models[1].config)).toEqual(['attention']);
  });

  it('adds up', () => {
    for (const m of models) {
      expect(Object.values(m.parts).reduce((a, b) => a + b, 0)).toBe(m.total);
      expect(m.total + m.left_over.numbers).toBe(m.in_file);
    }
  });
});

describe('the Qwen4 file', () => {
  it('explains every group with lines that exist', () => {
    expect(qwen4.groups.reduce((a, g) => a + g.numbers, 0)).toBe(qwen4.total);
    for (const g of qwen4.groups)
      for (const line of QWEN4_NOTES[g.id].lines) expect(qwen4.config).toHaveProperty(line);
  });
});
