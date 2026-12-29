import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Timeline as TimelineClass } from './timeline.svelte';

// Vitest runs without the Svelte compiler, so `$state(x)` in timeline.svelte.ts is a plain call:
// give it the value back. Reactivity is not what these tests are about.
let Timeline: typeof TimelineClass;
let frame: ((now: number) => void) | null = null;

beforeAll(async () => {
  vi.stubGlobal('$state', <T>(value: T) => value);
  ({ Timeline } = await import('./timeline.svelte'));
});

beforeEach(() => {
  frame = null;
  vi.stubGlobal('requestAnimationFrame', (callback: (now: number) => void) => {
    frame = callback;
    return 1;
  });
  vi.stubGlobal('cancelAnimationFrame', () => {});
  vi.spyOn(performance, 'now').mockReturnValue(1000);
});

describe('Timeline', () => {
  it('never runs backwards when the first frame started before play()', () => {
    const tl = new Timeline({ duration: 10, steps: 10 });
    tl.play();
    // Browsers pass the time the frame began, which can be earlier than the click handled in it.
    frame?.(992);
    expect(tl.t).toBe(0);
    expect(tl.step).toBe(0);
    frame?.(1042);
    expect(tl.t).toBeCloseTo(0.05, 6);
  });
});
