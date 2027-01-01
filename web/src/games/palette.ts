import { kindColor, readToken } from '@kit';

/** The colors of the site, as the 3D worlds need them. */
export interface Palette {
  /** The background of the instrument, and the darker one of the page's wells. */
  panel: string;
  dark: string;
  /** From the ground to the brightest things: edge, dim text, text. */
  rock: string;
  dim: string;
  light: string;
  token: string;
  vector: string;
  attention: string;
  grad: string;
  prob: string;
}

/** Reads them from an element, because they depend on the theme and on where it sits. */
export const readPalette = (el: Element): Palette => ({
  panel: readToken(el, '--inst-panel'),
  dark: readToken(el, '--inst-bg'),
  rock: readToken(el, '--inst-edge'),
  dim: readToken(el, '--inst-ink-3'),
  light: readToken(el, '--inst-ink'),
  token: kindColor(el, 'token'),
  vector: kindColor(el, 'vector'),
  attention: kindColor(el, 'attention'),
  grad: kindColor(el, 'grad'),
  prob: kindColor(el, 'prob'),
});
