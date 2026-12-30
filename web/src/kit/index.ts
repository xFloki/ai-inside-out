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
export { default as Grip } from './Grip.svelte';
export { default as Named } from './Named.svelte';
export { default as Toggle } from './Toggle.svelte';
export { default as Segmented } from './Segmented.svelte';
export { default as Select } from './Select.svelte';
export { default as TextField } from './TextField.svelte';
export { default as Button } from './Button.svelte';
export { default as Readout } from './Readout.svelte';
export { default as Legend } from './Legend.svelte';
export { default as Tooltip } from './chart/Tooltip.svelte';

export { Timeline, phase, prefersReducedMotion, type TimelineOptions } from './timeline.svelte';
export { SteppingTimeline } from './stepping.svelte';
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

export { default as Heatmap, type HeatmapCell } from './Heatmap.svelte';
export { default as PixelMap } from './PixelMap.svelte';
export { default as TokenStrip, type Token } from './TokenStrip.svelte';
export { default as BarList, type BarItem } from './BarList.svelte';
export { default as LineChart, type LineSeries, type LineMarker } from './LineChart.svelte';
export { default as Scatter, type ScatterPoint, type ScatterGroup } from './Scatter.svelte';
export {
  default as Axes,
  axisMargin,
  pickTicks,
  tickCount,
  tickFormatter,
  monoWidth,
  isLogScale,
  type AxisScale,
  type Margin,
} from './chart/Axes.svelte';
export {
  default as NetworkDiagram,
  type NetworkFlow,
  type NetworkNodeRef,
} from './NetworkDiagram.svelte';
export { default as FlowDiagram } from './FlowDiagram.svelte';
export {
  rowLayout,
  loopLayout,
  placeNodes,
  chainEdges,
  type FlowNode,
  type FlowEdge,
  type FlowMessage,
  type FlowPos,
  type FlowSide,
  type FlowShape,
} from './flow-layout';
export { default as Quiz } from './Quiz.svelte';
export { default as Scrolly } from './Scrolly.svelte';
export { readToken, kindColor, onThemeChange } from './canvas';

// Exercises: hands-on checks set on paper (Goal lives inside a Piece). Completion is saved
// in the browser through exercises/progress.ts. Gallery: /kit/, group "Exercises".
export { default as Predict } from './exercises/Predict.svelte';
export { default as OrderSteps } from './exercises/OrderSteps.svelte';
export { default as FillCode } from './exercises/FillCode.svelte';
export { default as WriteCode } from './exercises/WriteCode.svelte';
export { default as Goal } from './exercises/Goal.svelte';
export { default as ModuleTest } from './exercises/ModuleTest.svelte';
export { type FillBlank } from './exercises/fill';
export {
  defineQuestions,
  type TestQuestion,
  type ChoiceQuestion,
  type NumberQuestion,
  type OrderQuestion,
} from './exercises/questions';
