/**
 * Shapes of the files that lessons/m03_text_to_numbers/l01_tokenization/export.py writes.
 */
import type { Merge } from './bpe';

/** Characters that draw nothing, such as the variation selector after an emoji, by their code. */
export function visible(token: string): string {
  return /^[\u200b-\u200d\ufe00-\ufe0f]+$/.test(token)
    ? [...token]
        .map((c) => `U+${c.codePointAt(0)?.toString(16).toUpperCase().padStart(4, '0')}`)
        .join(' ')
    : token;
}

export const LESSON = 'm03_text_to_numbers/l01_tokenization';

/** training_traces.json: three small corpora and the merges Python learned on them. */
export interface TracesFile {
  corpora: {
    id: string;
    title: string;
    text: string;
    start_tokens: number;
    merges: Merge[];
    steps: { count: number; top: [string, string, number][]; tokens: number }[];
  }[];
}

/** shakespeare_bpe.json: 1,000 merges learned on Tiny Shakespeare. */
export interface ShakespeareFile {
  corpus: string;
  corpus_chars: number;
  /** How many different characters the corpus uses. */
  distinct_chars: number;
  num_merges: number;
  merges: Merge[];
  curve: { merges: number; vocab_size: number; tokens: number; chars_per_token: number }[];
  first_merges: string[];
  last_merges: string[];
}

/** gpt2_bpe.json: GPT-2's real merge table, as pairs of ids in our numbering. */
export interface Gpt2File {
  model: string;
  vocab_size: number;
  /** Position i holds the byte that GPT-2 gives id i. */
  byte_order: number[];
  merges: Merge[];
  checks: { text: string; ids: number[] }[];
}

/** comparison.json: the same texts through six tokenizers, and one sentence in eight languages. */
export interface ComparisonFile {
  samples: {
    id: string;
    title: string;
    text: string;
    rows: { tokenizer: string; tokens: string[] }[];
  }[];
  languages: {
    language: string;
    text: string;
    chars: number;
    bytes: number;
    gpt2_tokens: number;
    qwen3_tokens: number;
  }[];
  english_chars_per_token: { text: string; gpt2: number; ours: number };
  vocab_sizes: Record<string, number>;
}

/** A count with thousands separators, for when the compact form (1.3K) would hide the point. */
export const exact = (n: number): string => n.toLocaleString('en-US');
