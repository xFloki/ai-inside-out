/** The valley of the slope figure, mirroring lessons/m00_start_here/l02_math_you_need/slopes.py. */

export const START = 2.5;
export const STEP_SIZE = 0.1;
const NUDGE = 0.001;

/** The height of the ground at x. The lowest place is x = 0. */
export const height = (x: number): number => x * x;

/** Look a little to both sides: how much does the height change for each unit of x? */
export const slope = (x: number): number => (height(x + NUDGE) - height(x - NUDGE)) / (2 * NUDGE);

/** Move against the slope. A steeper slope gives a longer step. */
export const stepDown = (x: number): number => x - STEP_SIZE * slope(x);
