/**
 * Shapes of the files that lessons/m03_text_to_numbers/l03_sentence_embeddings/export.py writes.
 */
export const LESSON = 'm03_text_to_numbers/l03_sentence_embeddings';

/** corpus.json: 144 sentences on 12 topics, and where t-SNE put each one. */
export interface CorpusFile {
  model: string;
  dim: number;
  topics: string[];
  sentences: { text: string; topic: number; xy: [number, number] }[];
  max_difference_from_library: number;
}

/** A search hit: the row of a corpus sentence and its score. */
export interface Hit {
  index: number;
  score: number;
}

/** queries.json: 13 prepared queries, each answered by meaning and by shared words. */
export interface QueriesFile {
  queries: {
    text: string;
    note: string;
    xy: [number, number];
    semantic: Hit[];
    keyword: Hit[];
  }[];
}

/** pipeline.json: two sentences taken through the model step by step. */
export interface PipelineFile {
  dim: number;
  /** How many of the `dim` numbers are exported for the picture. */
  shown_dims: number;
  sentences: {
    text: string;
    tokens: string[];
    ids: number[];
    /** 1 for a real token, 0 for padding. */
    mask: number[];
    /** Per token, the first `shown_dims` numbers of its output vector. */
    token_vectors: number[][];
    pooled: number[];
    /** Length of the pooled vector over all `dim` numbers. */
    norm: number;
    unit: number[];
  }[];
  cosine: number;
  /** Cosine between the vector of "Cats nap." and the one you get when padding is averaged in. */
  cosine_if_padding_averaged: number;
  parameters: number;
  layers: number;
  max_tokens: number;
}

/** similarity.json: ten sentences and the cosine similarity of every pair. */
export interface SimilarityFile {
  sentences: string[];
  matrix: number[][];
}
