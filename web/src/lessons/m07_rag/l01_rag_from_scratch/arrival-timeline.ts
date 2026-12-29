import { Timeline } from '@kit/timeline.svelte';
import { sceneState } from './pipeline';

/**
 * A Timeline whose step is the one being built, not the one left behind: between the
 * boundaries k - 1 and k it already reports step k, and at boundary k that step is complete.
 * The transport then names the same stage as the picture, while playing and while resting.
 */
export class ArrivalTimeline extends Timeline {
  /** Time in steps: 0 at the start, `stepCount` at the end. */
  get position(): number {
    return this.t / this.stepDuration;
  }

  override get step(): number {
    return sceneState(this.position, this.stepCount).view;
  }
}
