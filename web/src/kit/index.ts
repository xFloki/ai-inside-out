/**
 * The visual kit. Lesson components import from here:
 *
 *   import { Piece, Scene, Step, Slider, LineChart } from '@kit';
 *
 * Gallery and props reference: /kit/ on the site, and docs/DESIGN.md.
 */
export { default as Piece } from './Piece.svelte';
export { default as Scene } from './Scene.svelte';
export { default as Step } from './Step.svelte';

export { default as Slider } from './Slider.svelte';
export { default as Toggle } from './Toggle.svelte';
export { default as Segmented } from './Segmented.svelte';
export { default as Button } from './Button.svelte';
export { default as Readout } from './Readout.svelte';
export { default as Legend } from './Legend.svelte';
export { default as Tooltip } from './chart/Tooltip.svelte';

export { Timeline, phase, prefersReducedMotion, type TimelineOptions } from './timeline.svelte';
export { ElementSize, niceTicks } from './chart/size.svelte';
export { registerPiece, captureTarget, isCapturing, type CaptureApi } from './capture';
export { getPieceContext, getSceneContext } from './context';
export {
  DATA_KINDS,
  KIND_MEANING,
  kindVar,
  kindMix,
  signMix,
  type DataKind,
  type ColorKind,
} from './kinds';
