<!--
  Field: a square grid of numbers drawn as a smooth colored surface.
  Used for "what a neuron responds to" over the input plane.

    <Field values={map} size={40} lo={0} hi={1} token="--c-prob" version={step} />

  `values` may be a view into a larger array: `offset` and `stride` pick one
  neuron out of a row-major (points, neurons) block. Typed arrays are mutated
  in place by the trainers, so bump `version` to ask for a repaint.
-->
<script lang="ts">
  import { paintField, tokenRgb } from './canvas';

  interface Props {
    values: ArrayLike<number> | null;
    /** The grid is size × size. */
    size: number;
    /** Values at `lo` take the surface color, values at `hi` the token's color. */
    lo?: number;
    hi?: number;
    /** Design token of the "high" color, e.g. "--c-prob". */
    token: string;
    offset?: number;
    stride?: number;
    /** Change it to repaint when `values` was mutated in place. */
    version?: number;
    label?: string;
  }

  let {
    values,
    size,
    lo = 0,
    hi = 1,
    token,
    offset = 0,
    stride = 1,
    version = 0,
    label,
  }: Props = $props();

  let canvas: HTMLCanvasElement | undefined = $state();

  $effect(() => {
    void version;
    if (!canvas || !values) return;
    paintField(
      canvas,
      values,
      size,
      lo,
      hi,
      tokenRgb(canvas, '--surface'),
      tokenRgb(canvas, token),
      offset,
      stride,
    );
  });
</script>

<canvas bind:this={canvas} width={size} height={size} role="img" aria-label={label}></canvas>

<style>
  canvas {
    display: block;
    width: 100%;
    height: 100%;
    border-radius: inherit;
  }
</style>
