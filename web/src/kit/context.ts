import { getContext, setContext } from 'svelte';
import type { CaptureApi } from './capture';
import type { Timeline } from './timeline.svelte';

const PIECE = Symbol('aio-piece');
const SCENE = Symbol('aio-scene');

export interface PieceContext {
  id: string;
  /** True when this piece is the one being captured. */
  capturing: boolean;
  /** Called by Scene (or by a piece's own code) to expose the piece for capture. */
  register(api: CaptureApi): () => void;
}

export function setPieceContext(ctx: PieceContext): void {
  setContext(PIECE, ctx);
}

export function getPieceContext(): PieceContext | undefined {
  return getContext<PieceContext | undefined>(PIECE);
}

export function setSceneContext(timeline: Timeline): void {
  setContext(SCENE, timeline);
}

/** The timeline of the enclosing Scene, for components that react to its step. */
export function getSceneContext(): Timeline | undefined {
  return getContext<Timeline | undefined>(SCENE);
}
