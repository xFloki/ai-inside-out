import { clamp } from '@core/math';

export interface TimelineOptions {
  /** Total length in seconds. */
  duration: number;
  /**
   * Number of equal steps the scene is divided into, or their labels.
   * Leave out for a continuous scene.
   */
  steps?: number | readonly string[];
  /** Start again from zero when the end is reached. */
  loop?: boolean;
}

/**
 * The clock of a scene. A scene's picture is a pure function of `t`
 * (and of `step` / `stepT`, which derive from it), never of timers.
 * That is what makes play, pause, step, scrub and frame capture all work
 * from one code path.
 *
 *   const tl = new Timeline({ duration: 12, steps: ['Tokens', 'Scores', 'Softmax'] });
 *   tl.t        seconds, 0..duration
 *   tl.step     index of the current step
 *   tl.stepT    0..1 progress inside the current step
 */
export class Timeline {
  t = $state(0);
  playing = $state(false);
  rate = $state(1);

  readonly duration: number;
  readonly stepCount: number;
  readonly stepLabels: readonly string[];
  loop: boolean;

  #raf = 0;
  #last = 0;
  #stopAt: number | null = null;

  constructor(options: TimelineOptions) {
    this.duration = Math.max(0.001, options.duration);
    if (Array.isArray(options.steps)) {
      this.stepLabels = options.steps as readonly string[];
      this.stepCount = Math.max(1, this.stepLabels.length);
    } else {
      this.stepCount = Math.max(1, (options.steps as number | undefined) ?? 1);
      this.stepLabels = [];
    }
    this.loop = options.loop ?? false;
  }

  /** Seconds each step lasts. */
  get stepDuration(): number {
    return this.duration / this.stepCount;
  }

  /** 0..1 over the whole scene. */
  get progress(): number {
    return this.t / this.duration;
  }

  get step(): number {
    return Math.min(this.stepCount - 1, Math.floor(this.t / this.stepDuration + 1e-9));
  }

  /** 0..1 inside the current step; 1 only at the very end of the scene. */
  get stepT(): number {
    return clamp((this.t - this.step * this.stepDuration) / this.stepDuration, 0, 1);
  }

  get stepLabel(): string {
    return this.stepLabels[this.step] ?? '';
  }

  get atEnd(): boolean {
    return this.t >= this.duration - 1e-6;
  }

  /** Jump to a time. Does not change whether the scene is playing. */
  seek(t: number): void {
    this.t = clamp(t, 0, this.duration);
  }

  play(): void {
    if (this.playing) return;
    if (this.atEnd) this.t = 0;
    this.#stopAt = null;
    this.#start();
  }

  pause(): void {
    this.playing = false;
    this.#stopAt = null;
    if (this.#raf) cancelAnimationFrame(this.#raf);
    this.#raf = 0;
  }

  toggle(): void {
    if (this.playing) this.pause();
    else this.play();
  }

  /** Go to the start, stopped. */
  reset(): void {
    this.pause();
    this.t = 0;
  }

  /**
   * Advance one step: finish the current step if it is under way, otherwise
   * play through the next one, then stop. With `instant` (or reduced motion)
   * it jumps instead of animating.
   */
  next(instant = false): void {
    const d = this.stepDuration;
    const boundary = Math.round(this.t / d) * d;
    const onBoundary = Math.abs(this.t - boundary) < 1e-6;
    const target = Math.min(
      this.duration,
      onBoundary ? boundary + d : Math.ceil(this.t / d - 1e-9) * d,
    );
    this.pause();
    if (instant || prefersReducedMotion()) {
      this.t = target;
      return;
    }
    this.#stopAt = target;
    this.#start();
  }

  /** Go back to the start of the current step, or of the previous one if already there. */
  prev(): void {
    const d = this.stepDuration;
    const start = Math.floor(this.t / d + 1e-9) * d;
    this.pause();
    this.t = Math.max(0, this.t - start < 1e-6 ? start - d : start);
  }

  /** Jump to the start of a step. */
  goToStep(index: number): void {
    this.pause();
    this.t = clamp(index, 0, this.stepCount - 1) * this.stepDuration;
  }

  /** Stop the animation frame loop. Called by Scene on unmount. */
  destroy(): void {
    this.pause();
  }

  #start(): void {
    if (typeof requestAnimationFrame === 'undefined') return;
    this.playing = true;
    this.#last = performance.now();
    const tick = (now: number) => {
      if (!this.playing) return;
      // Clamp the frame time so a background tab does not jump ahead. The lower bound matters too:
      // `now` is when the frame began, which can be before the play() handled inside it.
      const dt = Math.max(0, Math.min(0.1, (now - this.#last) / 1000));
      this.#last = now;
      let t = this.t + dt * this.rate;
      const end = this.#stopAt ?? this.duration;
      if (t >= end) {
        if (this.#stopAt === null && this.loop) {
          t = t % this.duration;
        } else {
          this.t = end;
          this.pause();
          return;
        }
      }
      this.t = t;
      this.#raf = requestAnimationFrame(tick);
    };
    this.#raf = requestAnimationFrame(tick);
  }
}

export function prefersReducedMotion(): boolean {
  return (
    typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches
  );
}

/**
 * Progress of a sub-interval of a step or scene: 0 before `from`, 1 after `to`,
 * linear in between. Use it to stagger several movements inside one step:
 *
 *   const fadeIn = phase(tl.stepT, 0, 0.3);
 *   const move = easeInOut(phase(tl.stepT, 0.3, 1));
 */
export function phase(t: number, from: number, to: number): number {
  return clamp((t - from) / (to - from), 0, 1);
}
