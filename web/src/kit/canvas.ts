/**
 * Design tokens for Canvas 2D code. CSS cannot reach into a canvas, so canvas
 * views read the token values from the DOM instead of hard-coding colors:
 *
 *   const ctx = canvas.getContext('2d')!;
 *   ctx.fillStyle = kindColor(canvas, 'vector');     // the --c-vector in force here
 *   ctx.strokeStyle = readToken(canvas, '--grid');
 *
 * Values depend on where the element sits (paper or instrument) and on the
 * theme, so read them from the canvas element itself and read them again when
 * the theme changes (`onThemeChange`).
 */
import type { ColorKind } from './kinds';

/** The computed value of a CSS custom property on an element: readToken(el, '--text-2'). */
export function readToken(element: Element, name: string): string {
  return getComputedStyle(element).getPropertyValue(name).trim();
}

/** The color of a data kind as it resolves on this element. */
export function kindColor(element: Element, kind: ColorKind): string {
  return readToken(element, `--c-${kind}`);
}

/**
 * Calls `redraw` when the light/dark theme changes (the header toggle or the
 * system setting). Returns a function that stops listening.
 */
export function onThemeChange(redraw: () => void): () => void {
  if (typeof window === 'undefined') return () => {};
  const media = window.matchMedia('(prefers-color-scheme: dark)');
  // The toggle sets data-theme and then fires this event; wait a frame so styles have applied.
  const later = () => requestAnimationFrame(redraw);
  window.addEventListener('aio:theme', later);
  media.addEventListener('change', later);
  return () => {
    window.removeEventListener('aio:theme', later);
    media.removeEventListener('change', later);
  };
}
