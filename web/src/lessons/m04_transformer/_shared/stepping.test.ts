import { beforeAll, describe, expect, it, vi } from 'vitest';
import type { SteppingTimeline as SteppingTimelineClass } from './stepping.svelte';

// Vitest runs without the Svelte compiler: `$state(x)` is a plain call, and the kit's index, which
// also exports components, is replaced by the one class that is needed here.
let SteppingTimeline: typeof SteppingTimelineClass;

beforeAll(async () => {
  vi.stubGlobal('$state', <T>(value: T) => value);
  vi.stubGlobal('requestAnimationFrame', () => 1);
  vi.stubGlobal('cancelAnimationFrame', () => {});
  vi.doMock('@kit', () => import('@kit/timeline.svelte'));
  ({ SteppingTimeline } = await import('./stepping.svelte'));
});

describe('SteppingTimeline', () => {
  it('moves one step on with every press, however quick', () => {
    const timeline = new SteppingTimeline({ duration: 20, steps: 5 });
    const seen = [timeline.step];
    for (let press = 0; press < 5; press++) {
      timeline.next();
      seen.push(timeline.step);
    }
    expect(seen).toEqual([0, 1, 2, 3, 4, 4]);
  });
});
