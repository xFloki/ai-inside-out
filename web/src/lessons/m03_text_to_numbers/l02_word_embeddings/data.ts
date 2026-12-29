/**
 * Shapes of the files that lessons/m03_text_to_numbers/l02_word_embeddings/export.py writes.
 */
export const LESSON = 'm03_text_to_numbers/l02_word_embeddings';

/** A word and its cosine similarity to some other word. */
export type Neighbor = [word: string, cosine: number];

/** glove_map.json: 10,000 GloVe words and where t-SNE put each one. */
export interface GloveMapFile {
  words: string[];
  xy: [number, number][];
}

/** One family of analogy questions and how a model did on it. */
export interface AnalogyFamily {
  pairs: number;
  pairs_known: number;
  questions: number;
  correct: number;
  examples: { a: string; b: string; c: string; expected: string; answers: string[] }[];
}

/** analogies.json: similarities, analogy scores of both models, and two PCA figures. */
export interface AnalogiesFile {
  similarities: { a: string; b: string; cosine: number }[];
  king_neighbors: Neighbor[];
  offset_figures: Record<
    string,
    {
      /** Consecutive words form a pair. */
      words: string[];
      xy: [number, number][];
      /** Share of the 16 vectors' variance that the two drawn axes keep. */
      explained: number;
      /** Mean cosine similarity between two of the eight steps, in 300 dimensions. */
      offset_cosine_mean: number;
      /** Cosine similarity between the first two steps, in 300 dimensions. */
      offset_cosine_first: number;
    }
  >;
  glove: Record<string, AnalogyFamily>;
  ours: Record<string, AnalogyFamily>;
  /** Rank of "nurse" for doctor plus a step, in both directions (input words left out). */
  nurse_rank: { man_to_woman: number; woman_to_man: number };
  our_neighbors: Record<string, Neighbor[]>;
  glove_neighbors: Record<string, Neighbor[]>;
}

/** training.json: the run of our own skip-gram model on WikiText-2. */
export interface TrainingFile {
  corpus: string;
  corpus_words: number;
  vocab_size: number;
  dim: number;
  window: number;
  negatives: number;
  epochs: number;
  batch_size: number;
  learning_rate: number;
  total_steps: number;
  loss: { every: number; values: number[] };
  /** The update steps at which the vectors were saved. */
  snapshot_steps: number[];
  /** Per probe word and snapshot: its six nearest words. */
  probes: Record<string, Neighbor[][]>;
  groups: { name: string; words: string[]; start: number }[];
  group_words: string[];
  /** Per snapshot and word: its position on the two main axes of the final vectors. */
  group_positions: [number, number][][];
  explained_variance: number[];
}

/** A count with thousands separators. */
export const exact = (n: number): string => n.toLocaleString('en-US');
