/**
 * Capture contract between pieces and web/scripts/capture.mjs.
 *
 * A piece that can be filmed registers an object under its id:
 *
 *   window.__aio.pieces[id] = { duration, seek(t), ready }
 *
 * The capture script opens the page with ?capture=<id>, waits for `ready`,
 * then calls seek(t) for every frame and takes a screenshot. Nothing in a
 * scene may depend on wall-clock time, or frames will not be reproducible.
 *
 * `Scene` registers itself. A piece without a `Scene` can call
 * `registerPiece` directly to expose a scripted demo.
 */

export interface CaptureApi {
  /** Length of the scene in seconds. */
  duration: number;
  /** Draw the scene at time t (seconds). May be async; resolve when the DOM is up to date. */
  seek(t: number): void | Promise<void>;
  /** True (or resolved) when data is loaded and the first frame can be drawn. */
  ready: boolean | Promise<unknown>;
}

interface AioGlobal {
  pieces: Record<string, CaptureApi>;
}

declare global {
  interface Window {
    __aio?: AioGlobal;
  }
}

function registry(): AioGlobal {
  window.__aio ??= { pieces: {} };
  return window.__aio;
}

export function registerPiece(id: string, api: CaptureApi): () => void {
  if (typeof window === 'undefined') return () => {};
  registry().pieces[id] = api;
  return () => {
    if (registry().pieces[id] === api) delete registry().pieces[id];
  };
}

/** The piece id being captured (?capture=<id>), or null in normal viewing. */
export function captureTarget(): string | null {
  if (typeof window === 'undefined') return null;
  return new URLSearchParams(window.location.search).get('capture');
}

export function isCapturing(): boolean {
  return captureTarget() !== null;
}
