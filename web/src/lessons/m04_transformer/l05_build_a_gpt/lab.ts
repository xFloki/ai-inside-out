/**
 * Everything the "GPT, opened up" piece draws, read out of the running model for
 * one inspected position. Plain functions: the Svelte components only render this.
 */
import { GPT, probsFromLogits, stopLabel } from '@lessons/m04_transformer/_shared/gpt';

export interface CharCell {
  ch: string;
  isPrompt: boolean;
  /** Probability the model gave this character before it was written (null for the first one). */
  prob: number | null;
}

export interface Candidate {
  id: number;
  ch: string;
  p: number;
}

export interface StopView {
  stop: number;
  label: string;
  part: 'embedding' | 'attention' | 'mlp';
  /** 0-based block index, or -1 for the embedding. */
  layer: number;
  /** The residual stream at this stop (d_model numbers). */
  residual: Float32Array;
  /** Length of what this stop added to the stream. */
  written: number;
  /** What the model would predict if it stopped here: the most likely characters. */
  readout: Candidate[];
  /** Attention stops: one row per head, weights over positions 0..sel. */
  heads?: Float32Array[];
  /** MLP stops: how many of the hidden units are switched on (activation > 0). */
  activeNeurons?: number;
  hiddenSize?: number;
}

export interface LabView {
  chars: CharCell[];
  /** The inspected position. */
  sel: number;
  stops: StopView[];
  /** Largest absolute value in any residual strip, for a shared color scale. */
  residualScale: number;
  writtenMax: number;
  /** The model's prediction for the character after `sel`, most likely first. */
  next: Candidate[];
  /** The character that actually follows `sel` in the context, if there is one. */
  actualNext: Candidate | null;
  isFull: boolean;
}

function top(probs: ArrayLike<number>, vocab: readonly string[], n: number): Candidate[] {
  return Array.from({ length: probs.length }, (_, id) => ({ id, ch: vocab[id], p: probs[id] }))
    .sort((a, b) => b.p - a.p)
    .slice(0, n);
}

/** Probability each character had when the model wrote (or read) it. */
export function charCells(gpt: GPT, promptLength: number): CharCell[] {
  return gpt.tokens.map((id, t) => ({
    ch: gpt.vocab[id],
    isPrompt: t < promptLength,
    prob: t === 0 ? null : probsFromLogits(gpt.logits(t - 1))[id],
  }));
}

export function computeView(gpt: GPT, promptLength: number, sel: number, topN = 8): LabView {
  const { n_head: H, d_model: C } = gpt.config;
  const stops: StopView[] = [];
  let residualScale = 0;
  let writtenMax = 0;
  let previous: Float32Array | null = null;

  for (let stop = 0; stop < gpt.nStops; stop++) {
    const residual = Float32Array.from(gpt.residual(stop, sel));
    let written = 0;
    for (let i = 0; i < C; i++) {
      const delta = residual[i] - (previous ? previous[i] : 0);
      written += delta * delta;
      residualScale = Math.max(residualScale, Math.abs(residual[i]));
    }
    written = Math.sqrt(written);
    writtenMax = Math.max(writtenMax, written);
    const layer = stop === 0 ? -1 : Math.floor((stop - 1) / 2);
    const part = stop === 0 ? 'embedding' : stop % 2 === 1 ? 'attention' : 'mlp';
    const view: StopView = {
      stop,
      label: stopLabel(stop),
      part,
      layer,
      residual,
      written,
      readout: top(gpt.readout(stop, sel), gpt.vocab, 3),
    };
    if (part === 'attention') {
      view.heads = Array.from({ length: H }, (_, head) =>
        Float32Array.from(gpt.attention(layer, head, sel)),
      );
    } else if (part === 'mlp') {
      const hidden = gpt.mlpHidden(layer, sel);
      let active = 0;
      for (let i = 0; i < hidden.length; i++) if (hidden[i] > 0) active++;
      view.activeNeurons = active;
      view.hiddenSize = hidden.length;
    }
    stops.push(view);
    previous = residual;
  }

  const probs = probsFromLogits(gpt.logits(sel));
  const followingId = sel + 1 < gpt.length ? gpt.tokens[sel + 1] : null;
  return {
    chars: charCells(gpt, promptLength),
    sel,
    stops,
    residualScale,
    writtenMax,
    next: top(probs, gpt.vocab, topN),
    actualNext:
      followingId === null
        ? null
        : { id: followingId, ch: gpt.vocab[followingId], p: probs[followingId] },
    isFull: gpt.isFull,
  };
}

/** How many of the most recent characters a head strip in the layer table shows. */
export const HEAD_WINDOW = 32;

/**
 * The last `size` entries of an attention row, right-aligned: the final cell is the
 * character doing the looking, the one before it is one character back, and so on.
 * Shorter rows are padded with zeros on the left.
 */
export function recentWindow(weights: ArrayLike<number>, size = HEAD_WINDOW): Float32Array {
  const out = new Float32Array(size);
  const n = Math.min(size, weights.length);
  for (let i = 0; i < n; i++) out[size - 1 - i] = weights[weights.length - 1 - i];
  return out;
}
