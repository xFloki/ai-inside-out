/**
 * The example curve of the derivative figure and its slopes, mirroring
 * lessons/m00_start_here/l04_math_in_depth/derivatives.py.
 */

/** f(x) = x² */
export const curve = (x: number): number => x ** 2;

/** f′(x) = 2x */
export const curveDerivative = (x: number): number => 2 * x;

/** Slope of the straight line through the curve at x and at x + h. */
export const secantSlope = (x: number, h: number): number => (curve(x + h) - curve(x)) / h;
