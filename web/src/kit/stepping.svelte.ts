/**
 * SteppingTimeline: a Timeline whose "Next step" builds the next picture.
 *
 * Use it, as `<Scene timeline={new SteppingTimeline({ duration, steps })}>`, for a scene that
 * draws each step complete when it is paused and animates the step while it plays. With the
 * plain Timeline, "Next step" at the start of step n plays through the interval of step n: the
 * picture that is already complete is built again, and step n + 1 then appears with a cut. Here,
 * while that one press is being played, `step` already names step n + 1 and `stepT` runs from
 * 0 to 1, so the next picture is the one that builds. When it stops, the time is at the start of
 * step n + 1, which the scene draws complete: no jump.
 *
 * Continuous play, scrubbing and frame capture behave exactly as in Timeline.
 */
import { Timeline } from './timeline.svelte';

export class SteppingTimeline extends Timeline {
  #stepping = $state(false);

  /** The step the time is in, as the plain Timeline counts it. */
  get #timeStep(): number {
    return Math.min(this.stepCount - 1, Math.floor(this.t / this.stepDuration + 1e-9));
  }

  /** True while one "Next step", pressed at the start of a step, is being played. */
  get stepping(): boolean {
    return this.#stepping && this.playing;
  }

  override get step(): number {
    const step = this.#timeStep;
    return this.stepping && step < this.stepCount - 1 ? step + 1 : step;
  }

  override get stepT(): number {
    const d = this.stepDuration;
    return Math.min(1, Math.max(0, (this.t - this.#timeStep * d) / d));
  }

  override play(): void {
    this.#stepping = false;
    super.play();
  }

  override next(instant = false): void {
    // Pressed again while the next picture is being built: finish that one, then build the one after.
    if (this.stepping) super.next(true);
    const d = this.stepDuration;
    const onBoundary = Math.abs(this.t - Math.round(this.t / d) * d) < 1e-6;
    // On the last step there is no next picture to build: go straight to the end.
    const last = this.#timeStep === this.stepCount - 1;
    super.next(instant || (onBoundary && last));
    this.#stepping = onBoundary && this.playing;
  }
}
