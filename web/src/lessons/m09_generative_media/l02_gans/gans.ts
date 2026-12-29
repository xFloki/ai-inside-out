/**
 * Data of the GAN lesson and the tiny x·y game, ported from
 * lessons/m09_generative_media/l02_gans/gans.py. gans.test.ts checks the port
 * against the exported paths.
 */
export const LESSON = 'm09_generative_media/l02_gans';

export type RunId = 'slow_d' | 'equal' | 'fast_d' | 'penalty';

export interface Run {
  id: RunId;
  label: string;
  lr_d: number;
  lr_g: number;
  r1: number;
  /** Per frame: how many of the 8 clouds get at least 2% of the points. */
  covered: number[];
  /** Per frame: the share of points within 3 standard deviations of a cloud's center. */
  on_target: number[];
  /** Per frame: the share of points on each cloud. */
  share: number[][];
  /** Mean loss since the previous frame, so one entry fewer than frames. */
  d_loss: number[];
  g_loss: number[];
}

export interface Runs {
  steps: number;
  frame_every: number;
  n_frames: number;
  n_points: number;
  grid: number;
  extent: number;
  point_scale: number;
  mode_centers: [number, number][];
  mode_std: number;
  real: [number, number][];
  balance: { d_loss: number; g_loss: number };
  runs: Run[];
  xy_game: Record<
    'simultaneous' | 'alternating' | 'penalized' | 'alternating_penalized',
    [number, number][]
  > & { path_lr: number };
}

/** The generated points between two frames, in data units. `frame` may be fractional. */
export function pointsAt(
  points: ArrayLike<number>,
  frame: number,
  nPoints: number,
  nFrames: number,
  scale: number,
): Float32Array {
  const size = nPoints * 2;
  const a = Math.min(nFrames - 1, Math.floor(frame));
  const b = Math.min(nFrames - 1, a + 1);
  const u = frame - a;
  const out = new Float32Array(size);
  for (let i = 0; i < size; i++) {
    out[i] = ((1 - u) * points[a * size + i] + u * points[b * size + i]) / scale;
  }
  return out;
}

export interface GameOptions {
  lr: number;
  steps: number;
  /** y answers the move x just made, instead of both moving at once. */
  alternating: boolean;
  /** Pulls y back to 0, like the gradient penalty pulls D flat. */
  penalty: number;
}

/** One player moves x to make x·y small, the other moves y to make it large. */
export function xyGame(x: number, y: number, options: GameOptions): [number, number][] {
  const { lr, steps, alternating, penalty } = options;
  const path: [number, number][] = [[x, y]];
  for (let i = 0; i < steps; i++) {
    const newX = x - lr * y;
    y = y + lr * ((alternating ? newX : x) - penalty * y);
    x = newX;
    path.push([x, y]);
  }
  return path;
}
