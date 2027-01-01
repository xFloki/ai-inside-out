/** The hands of the person at the wheel: which keys are down, and what the car gets from them. */
import type { Key } from './track';

export type Side = 'left' | 'right' | 'straight';

const SIDES: Record<string, Side> = {
  ArrowLeft: 'left',
  a: 'left',
  A: 'left',
  ArrowRight: 'right',
  d: 'right',
  D: 'right',
  ArrowUp: 'straight',
  w: 'straight',
  W: 'straight',
};
/** The side a key of the keyboard steers to, if any. */
export const sideOf = (key: string): Side | undefined => SIDES[key];

export class Hands {
  private held = { left: false, right: false, straight: false };
  /** The last key pressed, in case it came up again before the car asked. */
  private tapped: Key | null = null;

  hold(side: Side, down: boolean) {
    this.held[side] = down;
    if (down) this.tapped = side === 'left' ? 0 : side === 'right' ? 2 : 1;
  }
  /** Something is pressed, or was since the last `take`. */
  get busy() {
    const { left, right, straight } = this.held;
    return left || right || straight || this.tapped !== null;
  }
  /** The key for the next tenth of a second. */
  take(): Key {
    const tap = this.tapped;
    this.tapped = null;
    if (this.held.left !== this.held.right) return this.held.left ? 0 : 2;
    return tap ?? 1;
  }
  letGo() {
    this.held.left = this.held.right = this.held.straight = false;
  }
  /** For a new drive: a button that was down when the last one ended never told us it came up. */
  reset() {
    this.letGo();
    this.tapped = null;
  }
}

/** Starts a drive of yours. The arrow keys should steer, not move a cursor in the editor. */
export function takeTheWheel(start: () => void) {
  (document.activeElement as HTMLElement | null)?.blur();
  start();
}
