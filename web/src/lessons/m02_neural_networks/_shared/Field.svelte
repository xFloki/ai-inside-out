<!--
  Field: a square grid of numbers drawn as a smooth colored surface.
  Used for "what a neuron responds to" over the input plane.

    <Field values={map} size={40} lo={0} hi={1} token="--c-prob" version={step} />

  `values` may be a view into a larger array: `offset` and `stride` pick one
  neuron out of a row-major (points, neurons) block. Typed arrays are mutated
  in place by the trainers, so bump `version` to ask for a repaint.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { onThemeChange } from '@kit';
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
    /** How far the ramp goes toward the token's full color, 0 to 1. Lower it for large flat areas. */
    strength?: number;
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
    strength = 1,
    label,
  }: Props = $props();

  let canvas: HTMLCanvasElement | undefined = $state();
  /** Bumped when the theme changes, so the token colors are read again. */
  let theme = $state(0);

  onMount(() => onThemeChange(() => theme++));

  $effect(() => {
    void version;
    void theme;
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
      strength,
    );
  });
</script>

<canvas
  bind:this={canvas}
  width={size}
  height={size}
  role={label ? 'img' : undefined}
  aria-label={label}
  aria-hidden={label ? undefined : true}
></canvas>

<style>
  canvas {
    display: block;
    width: 100%;
    height: 100%;
    border-radius: inherit;
  }
</style>
