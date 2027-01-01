/** What GameStage.svelte does outside Svelte: no three here, so every page may load it. */
import { clamp } from '@core/math';

/** True when this browser can give us a WebGL context. */
export function hasWebGL(): boolean {
  try {
    const canvas = document.createElement('canvas');
    return Boolean(canvas.getContext('webgl2') ?? canvas.getContext('webgl'));
  } catch {
    return false;
  }
}

/** Narrower than this is a phone. */
const PHONE = 520;

/** How tall a picture is: a share of its width, one on a wide screen and one on a phone. */
export function stageHeight(
  width: number,
  [wide, phone]: readonly [number, number],
  [least, most]: readonly [number, number],
): number {
  return clamp(Math.round(width * (width < PHONE ? phone : wide)), least, most);
}

/** A tab that was in the background comes back with a long pause: the game sees at most this. */
const LONGEST = 0.1;

/**
 * Calls `frame` on every animation frame while `running()` says so, with the seconds since the
 * last one and the time of the page in seconds. Gives back a function that stops it.
 */
export function startLoop(
  running: () => boolean,
  frame: (dt: number, t: number) => void,
): () => void {
  let before = 0;
  let request = requestAnimationFrame(function loop(now) {
    request = requestAnimationFrame(loop);
    const dt = Math.min(LONGEST, (now - before) / 1000 || 0);
    before = now;
    if (running()) frame(dt, now / 1000);
  });
  return () => cancelAnimationFrame(request);
}
