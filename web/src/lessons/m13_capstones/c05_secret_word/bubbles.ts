/**
 * Where to put the speech bubbles so that they never cover each other.
 *
 * Each bubble wants to sit just above its keeper's head. The two front keepers go
 * first; a bubble that would overlap one already placed moves up until it is clear.
 * Sizes are estimated from the text (the instrument's font is monospaced), so the
 * layout is a pure function of the words and needs no measuring.
 */

export interface BubbleRequest {
  /** Top of the head, in pixels. */
  x: number;
  y: number;
  word: string;
  /** Optional smaller second line. */
  second: string;
}

export interface Bubble {
  /** Bottom center of the bubble. */
  x: number;
  y: number;
  width: number;
  height: number;
  /** True when it had to move far enough from the head to need a line back to it. */
  lifted: boolean;
}

const CHAR = 9.1; // 15px mono
const CHAR_SMALL = 7.3; // 12px mono
const PAD = 20;
const LINE = 27;
const SECOND = 18;
const GAP = 4;
/** Front seats first: they are closest to the viewer and lowest on screen. */
const ORDER = [0, 3, 1, 2];

export function placeBubbles(requests: readonly BubbleRequest[], width: number): (Bubble | null)[] {
  const placed: (Bubble | null)[] = requests.map(() => null);
  for (const i of ORDER) {
    const request = requests[i];
    if (!request || !request.word) continue;
    const w = PAD + Math.max(request.word.length * CHAR, request.second.length * CHAR_SMALL);
    const h = LINE + (request.second ? SECOND : 0);
    const x = Math.min(width - w / 2 - GAP, Math.max(w / 2 + GAP, request.x));
    let y = request.y;
    for (let guard = 0; guard < requests.length; guard++) {
      const hit = placed.find(
        (other) =>
          other !== null &&
          Math.abs(other.x - x) < (other.width + w) / 2 + GAP &&
          y > other.y - other.height - GAP &&
          y - h < other.y + GAP,
      );
      if (!hit) break;
      y = hit.y - hit.height - GAP;
    }
    y = Math.max(h + GAP, y);
    placed[i] = {
      x,
      y,
      width: w,
      height: h,
      lifted: request.y - y > 14 || Math.abs(request.x - x) > 14,
    };
  }
  return placed;
}
