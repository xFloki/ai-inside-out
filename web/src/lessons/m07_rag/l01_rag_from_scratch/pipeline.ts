/**
 * Types and small pure helpers for the "RAG from scratch" pieces.
 *
 * Everything the pieces show is read from the files that
 * lessons/m07_rag/l01_rag_from_scratch/export.py writes. Nothing is recomputed
 * here except the ordering of scores, which the tests check against the export.
 */

export const LESSON = 'm07_rag/l01_rag_from_scratch';

export interface Chunk {
  id: number;
  doc: string;
  title: string;
  text: string;
  start: number;
  end: number;
  /** Map coordinates in [-1, 1]. */
  x: number;
  y: number;
}

export interface ChunksFile {
  settings: { chunk_size: number; chunk_overlap: number; top_k: number };
  embedder: { model: string; dim: number };
  layout: string;
  documents: { id: string; title: string; n_chunks: number }[];
  chunks: Chunk[];
}

export type QuestionKind = 'keyword' | 'paraphrase' | 'plain' | 'unanswerable';

export interface Trace {
  id: string;
  kind: QuestionKind;
  question: string;
  /** Reference answer from the question set; null when the handbook does not say. */
  reference: string | null;
  doc: string | null;
  evidence: string | null;
  x: number;
  y: number;
  /** Cosine similarity to every chunk, indexed by chunk id. */
  scores: number[];
  /** Ids of the retrieved chunks, best first. */
  top: number[];
  /** Ids of the chunks that contain the evidence quote. */
  relevant: number[];
  /** Rank (from 1) of the best chunk that contains the evidence; null when there is none. */
  gold_rank: number | null;
  hit: boolean;
  prompt: string;
  answer_rag: string;
  answer_closed_book: string;
}

export interface QuestionsFile {
  generator: {
    model: string;
    recorded: string;
    settings: { temperature: number; max_tokens: number; thinking: boolean };
    system: string;
    closed_book_system: string;
  };
  evaluation: {
    n_answerable: number;
    n_by_kind: Record<string, number>;
    k: number[];
    hit_rate: number[];
    hit_rate_by_kind: Record<string, number[]>;
  };
  questions: Trace[];
}

/** The five things the scene shows, in order. */
export const VIEWS = ['Question', 'Embed', 'Retrieve', 'Augment', 'Generate'] as const;

/**
 * Which view the scene shows at a point of its timeline, and how far that view has been built.
 *
 * At the start of step k the view k is complete, so a learner who steps with the transport
 * always rests on a finished picture that matches the step's label. While step k plays, the
 * next view builds up (`progress` runs from 0 to 1). The last step has no next view: its
 * progress drives the final comparison with the reference answer (`check`).
 */
export function sceneState(
  step: number,
  stepT: number,
  stepCount: number = VIEWS.length,
): { view: number; progress: number; check: number } {
  const last = stepCount - 1;
  if (step >= last) return { view: last, progress: 1, check: stepT };
  if (stepT <= 0) return { view: step, progress: 1, check: 0 };
  return { view: step + 1, progress: stepT, check: 0 };
}

/** Chunk ids ordered by score, best first. Ties keep the lower id first, as NumPy's stable sort does. */
export function rankOrder(scores: ArrayLike<number>): number[] {
  return Array.from({ length: scores.length }, (_, i) => i).sort(
    (a, b) => scores[b] - scores[a] || a - b,
  );
}

/** Rank (from 1) of every chunk, indexed by chunk id. */
export function ranks(scores: ArrayLike<number>): number[] {
  const out = new Array<number>(scores.length);
  rankOrder(scores).forEach((id, position) => (out[id] = position + 1));
  return out;
}

/** How a question turned out, which is what the picker groups by. */
export type Outcome = 'retrieved' | 'missed' | 'unanswerable';

export function outcome(trace: Trace): Outcome {
  if (trace.kind === 'unanswerable') return 'unanswerable';
  return trace.hit ? 'retrieved' : 'missed';
}

export const OUTCOME_LABEL: Record<Outcome, string> = {
  retrieved: 'Evidence retrieved',
  missed: 'Evidence missed',
  unanswerable: 'Not in the handbook',
};

/** Collapse runs of whitespace, as build_prompt in rag.py does before it writes a chunk. */
export function squash(text: string): string {
  return text.split(/\s+/).filter(Boolean).join(' ');
}

export interface Excerpt {
  /** Text before the evidence (or the whole excerpt when there is no evidence in it). */
  before: string;
  /** The evidence quote, when this chunk contains it. */
  hit: string;
  after: string;
  /** True when text was left out at the start or at the end. */
  clippedStart: boolean;
  clippedEnd: boolean;
}

/**
 * A short excerpt of a chunk for small screens. If the chunk contains the evidence quote, the
 * excerpt is centerd on it and returns it separately so it can be highlighted; otherwise it is
 * the beginning of the chunk. Cuts fall on word boundaries.
 */
export function excerpt(text: string, evidence: string | null, maxChars = 180): Excerpt {
  const flat = squash(text);
  const quote = evidence ? squash(evidence) : '';
  const at = quote ? flat.indexOf(quote) : -1;
  if (at < 0) {
    if (flat.length <= maxChars) {
      return { before: flat, hit: '', after: '', clippedStart: false, clippedEnd: false };
    }
    const cut = flat.lastIndexOf(' ', maxChars);
    return {
      before: flat.slice(0, cut > 0 ? cut : maxChars),
      hit: '',
      after: '',
      clippedStart: false,
      clippedEnd: true,
    };
  }
  const room = Math.max(0, maxChars - quote.length);
  let from = Math.max(0, at - Math.floor(room / 2));
  let to = Math.min(flat.length, at + quote.length + Math.ceil(room / 2));
  if (from > 0) {
    const space = flat.indexOf(' ', from);
    from = space >= 0 && space < at ? space + 1 : at;
  }
  if (to < flat.length) {
    const space = flat.lastIndexOf(' ', to);
    to = space > at + quote.length ? space : at + quote.length;
  }
  return {
    before: flat.slice(from, at),
    hit: quote,
    after: flat.slice(at + quote.length, to),
    clippedStart: from > 0,
    clippedEnd: to < flat.length,
  };
}

/** The prompt cut into its parts, so the scene can assemble it piece by piece. */
export interface PromptParts {
  header: string;
  /** One entry per retrieved chunk: "[1] Title: text". */
  excerpts: { number: number; title: string; text: string }[];
  question: string;
  instruction: string;
}

export function splitPrompt(prompt: string): PromptParts {
  const blocks = prompt.split('\n\n');
  const header = blocks[0];
  const tail = blocks[blocks.length - 1].split('\n');
  const excerpts = blocks.slice(1, -1).map((block) => {
    const match = /^\[(\d+)\] (.*?): ([\s\S]*)$/.exec(block);
    if (!match) throw new Error(`Unexpected prompt block: ${block.slice(0, 40)}`);
    return { number: Number(match[1]), title: match[2], text: match[3] };
  });
  return { header, excerpts, question: tail[0], instruction: tail.slice(1).join(' ') };
}

export function wordCount(text: string): number {
  return squash(text).split(' ').filter(Boolean).length;
}

export interface HitRateRow {
  label: string;
  /** Number of questions of this kind. */
  n: number;
  /** Share of them whose evidence is among the k retrieved chunks. */
  rate: number;
}

/** The bars of the hit-rate piece for the k at `position` in `evaluation.k`. */
export function hitRateRows(
  evaluation: QuestionsFile['evaluation'],
  position: number,
): HitRateRow[] {
  const kinds = Object.keys(evaluation.hit_rate_by_kind);
  return [
    { label: 'all questions', n: evaluation.n_answerable, rate: evaluation.hit_rate[position] },
    ...kinds.map((kind) => ({
      label: kind,
      n: evaluation.n_by_kind[kind],
      rate: evaluation.hit_rate_by_kind[kind][position],
    })),
  ];
}
