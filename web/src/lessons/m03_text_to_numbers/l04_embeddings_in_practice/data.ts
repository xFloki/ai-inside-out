/** Types of the files that `lessons/m03_text_to_numbers/l04_embeddings_in_practice/export.py` writes. */

export const LESSON = 'm03_text_to_numbers/l04_embeddings_in_practice';

export type Precision = 'float32' | 'int8' | 'binary' | 'binary_rescored';

export interface Setting {
  dim: number;
  precision: Precision;
  /** Bytes one stored vector takes. */
  bytes: number;
  recall_at_1: number;
  recall_at_5: number;
  recall_at_10: number;
}

export interface ModelResult {
  id: string;
  name: string;
  label: string;
  year: number;
  matryoshka: boolean;
  full_dim: number;
  parameters: number;
  paragraphs_per_second: number;
  settings: Setting[];
  /** Full-size recall when the prefix the model expects before a query is left out. */
  without_query_prompt: { recall_at_1: number; recall_at_10: number } | null;
}

/** tradeoff.json: retrieval quality of every model, dimension and precision. */
export interface TradeoffFile {
  task: {
    dataset: string;
    paragraphs: number;
    questions: number;
    max_tokens: number;
    paragraph_words_mean: number;
  };
  precisions: Precision[];
  models: ModelResult[];
  /** MiniLM's recall@10 inside random samples of the paragraphs, one entry per size. */
  minilm_recall_by_collection_size: Record<'sizes' | 'float32' | 'binary' | '64 dims', number[]>;
  /** The first 8 numbers of one real vector, with the range of each dimension over the corpus. */
  sample_vector: {
    float32: number[];
    low: number[];
    high: number[];
    int8: number[];
    binary: number[];
  };
}

/** examples.json: eight questions, and where each setting ranks the right paragraph. */
export interface ExamplesFile {
  questions: { question: string; article: string; paragraph_start: string }[];
  /** Key: "model/dim/precision". 0 means "not in the top 10". */
  ranks: Record<string, number[]>;
}

/** multimodal.json: CLIP similarities of 26 captions with 16 drawn shapes. */
export interface MultimodalFile {
  model: string;
  dim: number;
  images: { shape: string; color: string; rgb: [number, number, number] }[];
  /** Corners of each polygon in a 1 × 1 square. The circle is centered with radius 0.3. */
  shape_points: Record<string, [number, number][]>;
  captions: string[];
  exact_captions: number;
  exact_correct: number;
  similarity: number[][];
  probability: number[][];
}
