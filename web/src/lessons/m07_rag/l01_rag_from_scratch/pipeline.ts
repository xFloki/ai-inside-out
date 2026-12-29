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
 * `position` is the time in steps: view k is complete at position k, and builds up on the way
 * there from k - 1 (`progress` runs from 0 to 1). So a learner who steps with the transport
 * always rests on a finished picture. After the last view is complete, the remaining step
 * drives the final comparison with the reference answer (`check`).
 */
export function sceneState(
  position: number,
  stepCount: number = VIEWS.length,
): { view: number; progress: number; check: number } {
  const last = stepCount - 1;
  if (position >= last) return { view: last, progress: 1, check: Math.min(1, position - last) };
  const view = Math.max(0, Math.ceil(position - 1e-9));
  return { view, progress: view === 0 ? 1 : 1 - (view - position), check: 0 };
}

export interface Point {
  x: number;
  y: number;
}

function distanceToSegment(p: Point, a: Point, b: Point): number {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const length2 = dx * dx + dy * dy;
  const t = length2 === 0 ? 0 : ((p.x - a.x) * dx + (p.y - a.y) * dy) / length2;
  const s = Math.max(0, Math.min(1, t));
  return Math.hypot(p.x - a.x - s * dx, p.y - a.y - s * dy);
}

/** The boxes that the two kinds of label on the map take up, in pixels, with a little air. */
export const QUESTION_LABEL = { width: 58, height: 12 };
export const RANK_LABEL = { width: 11, height: 14 };

type Size = { width: number; height: number };

/** Whether two boxes, given by their centers and sizes, overlap. */
export function boxesOverlap(a: Point, sizeA: Size, b: Point, sizeB: Size): boolean {
  return (
    Math.abs(a.x - b.x) < (sizeA.width + sizeB.width) / 2 &&
    Math.abs(a.y - b.y) < (sizeA.height + sizeB.height) / 2
  );
}

/** Whether a box, given by its center, reaches into a circle. */
export function boxTouchesCircle(box: Point, size: Size, dot: Point, radius: number): boolean {
  const dx = Math.max(Math.abs(dot.x - box.x) - size.width / 2, 0);
  const dy = Math.max(Math.abs(dot.y - box.y) - size.height / 2, 0);
  return Math.hypot(dx, dy) < radius;
}

/**
 * Where to print the word beside the question's mark: right, left, above or below, whichever
 * keeps clear of the links to the retrieved chunks and of the other marks. Among spots that do,
 * the one that covers the fewest dots of the `crowd` wins. Returns the center.
 */
export function placeQuestionLabel(
  question: Point,
  linked: readonly Point[],
  others: readonly Point[],
  bounds: { width: number; height: number },
  crowd: readonly Point[] = [],
  ranks: readonly Point[] = [],
  size = QUESTION_LABEL,
): Point {
  const side = 13 + size.width / 2;
  const spots: Point[] = [
    { x: question.x + side, y: question.y },
    { x: question.x - side, y: question.y },
    { x: question.x, y: question.y - 20 },
    { x: question.x, y: question.y + 20 },
    { x: question.x + side, y: question.y - 16 },
    { x: question.x - side, y: question.y - 16 },
    { x: question.x + side, y: question.y + 16 },
    { x: question.x - side, y: question.y + 16 },
    { x: question.x + side, y: question.y - 28 },
    { x: question.x - side, y: question.y - 28 },
    { x: question.x + side, y: question.y + 28 },
    { x: question.x - side, y: question.y + 28 },
    { x: question.x, y: question.y - 32 },
    { x: question.x, y: question.y + 32 },
  ];
  let best = spots[0];
  let bestScore = -Infinity;
  for (const spot of spots) {
    const inside =
      spot.x - size.width / 2 > 2 &&
      spot.x + size.width / 2 < bounds.width - 2 &&
      spot.y - size.height / 2 > 2 &&
      spot.y + size.height / 2 < bounds.height - 2;
    const samples = [-0.5, -0.25, 0, 0.25, 0.5].map((f) => ({
      x: spot.x + f * size.width,
      y: spot.y,
    }));
    const room = Math.min(
      ...samples.flatMap((s) => [
        ...linked.map((target) => distanceToSegment(s, question, target)),
        ...[...linked, ...others].map((o) => Math.hypot(o.x - s.x, o.y - s.y) - 8),
      ]),
      13, // enough: as far as the mark itself
    );
    const covered = crowd.filter(
      (dot) =>
        Math.abs(dot.x - spot.x) < size.width / 2 + 4 &&
        Math.abs(dot.y - spot.y) < size.height / 2 + 4,
    ).length;
    const onRank = ranks.some((rank) => boxesOverlap(spot, size, rank, RANK_LABEL));
    const onRing = [...linked, ...others].filter((dot) => boxTouchesCircle(spot, size, dot, 12));
    const score = room - 2 * covered - 30 * onRing.length - (onRank ? 100 : 0) - (inside ? 0 : 100);
    if (score > bestScore + 0.5) {
      best = spot;
      bestScore = score;
    }
  }
  return best;
}

/**
 * Where to print the rank of each retrieved chunk on the map: beside its dot, on the side that
 * faces away from the question, moved around the dot when that spot is close to the question,
 * to another retrieved chunk or to a label already placed. Returns the center of each label.
 */
export function placeLabels(
  dots: readonly Point[],
  question: Point,
  bounds: { width: number; height: number },
  radius = 18,
): Point[] {
  const placed: Point[] = [];
  const TURNS = [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6];
  for (const [i, dot] of dots.entries()) {
    const away = Math.atan2(dot.y - question.y, dot.x - question.x);
    const obstacles = [question, ...dots.filter((_, j) => j !== i), ...placed];
    let best: Point = dot;
    let bestScore = -Infinity;
    for (const [order, turn] of TURNS.entries()) {
      const angle = away + (turn * Math.PI) / 6;
      const spot = { x: dot.x + radius * Math.cos(angle), y: dot.y + radius * Math.sin(angle) };
      const inside =
        spot.x > 8 && spot.y > 8 && spot.x < bounds.width - 8 && spot.y < bounds.height - 8;
      const room = Math.min(...obstacles.map((o) => Math.hypot(o.x - spot.x, o.y - spot.y)));
      // Enough room is enough: beyond 20px the preferred side decides.
      const score = Math.min(room, 20) - order * 0.1 - (inside ? 0 : 100);
      if (score > bestScore) [best, bestScore] = [spot, score];
    }
    placed.push(best);
  }
  return placed;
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
 * excerpt is centered on it and returns it separately so it can be highlighted; otherwise it is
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
