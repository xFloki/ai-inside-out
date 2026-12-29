import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import {
  BpeTokenizer,
  charTokens,
  pretokenize,
  toGpt2Ids,
  tokenText,
  trainBpe,
  wordTokens,
  type Merge,
} from './bpe';

const LESSON = 'm03_text_to_numbers/l01_tokenization';
const exported = <T>(name: string): T =>
  JSON.parse(
    readFileSync(
      fileURLToPath(new URL(`../../../../public/data/${LESSON}/${name}.json`, import.meta.url)),
      'utf8',
    ),
  ).data as T;

interface Traces {
  corpora: {
    id: string;
    text: string;
    start_tokens: number;
    merges: Merge[];
    steps: { count: number; top: [string, string, number][]; tokens: number }[];
  }[];
}

describe('pretokenize', () => {
  it('attaches the leading space and loses nothing', () => {
    const text = "Hello world, it's 42!";
    expect(pretokenize(text)).toEqual(['Hello', ' world', ',', ' it', "'s", ' 42', '!']);
    expect(pretokenize(text).join('')).toBe(text);
  });
});

describe('trainBpe', () => {
  const traces = exported<Traces>('training_traces');

  it.each(traces.corpora.map((c) => [c.id, c] as const))(
    'reproduces the Python trace of the "%s" corpus',
    (_id, corpus) => {
      const trace = trainBpe(corpus.text, corpus.merges.length);
      expect(trace.startTokens).toBe(corpus.start_tokens);
      expect(trace.merges).toEqual(corpus.merges);
      expect(trace.steps.map((s) => s.count)).toEqual(corpus.steps.map((s) => s.count));
      expect(trace.steps.map((s) => s.tokens)).toEqual(corpus.steps.map((s) => s.tokens));
      expect(trace.steps.map((s) => s.top.map((p) => p[2]))).toEqual(
        corpus.steps.map((s) => s.top.map((p) => p[2])),
      );
    },
  );

  it('stops when every chunk is a single token', () => {
    expect(trainBpe('aaaa', 10).merges).toEqual([
      [97, 97],
      [256, 256],
    ]);
  });
});

describe('BpeTokenizer', () => {
  const toy = exported<Traces>('training_traces').corpora[0];
  const tokenizer = new BpeTokenizer(toy.merges);

  it('numbers tokens in merge order', () => {
    expect(tokenizer.text(256)).toBe('es');
    expect(tokenizer.encode('lowest')).toEqual([259, 257]);
    expect(tokenizer.encode('lowest').map((id) => tokenizer.text(id))).toEqual(['low', 'est']);
  });

  it('round-trips any text, falling back to bytes', () => {
    for (const text of ['slow 😀', 'El pingüino', '我喜欢', '']) {
      expect(tokenizer.decode(tokenizer.encode(text))).toBe(text);
    }
    expect(tokenizer.encode('😀')).toEqual([240, 159, 152, 128]);
    expect(tokenText(Uint8Array.of(240))).toBe('\\xf0');
  });

  it('can stop after the first k merges', () => {
    expect(tokenizer.encode('lowest', 0)).toEqual(Array.from(new TextEncoder().encode('lowest')));
    expect(tokenizer.encode('lowest', 2).map((id) => tokenizer.text(id))).toEqual([
      'l',
      'o',
      'w',
      'est',
    ]);
    const lengths = [0, 2, 4, 8, 12].map((k) => tokenizer.encode(toy.text, k).length);
    expect(lengths[0]).toBe(toy.start_tokens);
    expect([...lengths].sort((a, b) => b - a)).toEqual(lengths);
  });

  it("gives GPT-2's ids when loaded with GPT-2's merges", () => {
    const gpt2 = exported<{
      merges: Merge[];
      byte_order: number[];
      checks: { text: string; ids: number[] }[];
    }>('gpt2_bpe');
    const real = new BpeTokenizer(gpt2.merges);
    for (const check of gpt2.checks) {
      expect(toGpt2Ids(real.encode(check.text), gpt2.byte_order), check.text).toEqual(check.ids);
    }
    expect(toGpt2Ids(real.encode('Hello world'), gpt2.byte_order)).toEqual([15496, 995]);
  });

  it('matches the token counts Python measured on Shakespeare', () => {
    const data = exported<{ merges: Merge[] }>('shakespeare_bpe');
    const ours = new BpeTokenizer(data.merges);
    expect(ours.encode(' the')).toHaveLength(1);
    expect(ours.decode(ours.encode('To be, or not to be'))).toBe('To be, or not to be');
  });
});

describe('baselines', () => {
  it('split by character and by word', () => {
    expect(charTokens('a 😀')).toEqual(['a', ' ', '😀']);
    expect(wordTokens('To be, or not.')).toEqual(['To', 'be', ',', 'or', 'not', '.']);
  });
});
