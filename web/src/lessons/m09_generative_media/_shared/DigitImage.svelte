<!--
  DigitImage: a small grayscale image (pixel values in [0, 1]) painted in the
  color of its kind, brighter where the value is higher. Inputs are `token`
  (what goes into a model), decoded or generated images are `prob` (what a
  model outputs).

    <DigitImage pixels={decoded} kind="prob" size={168} label="The decoded digit, a 7" />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { onThemeChange, readToken, type ColorKind } from '@kit';

  interface Props {
    /** side * side values in [0, 1], row by row from the top. Null draws an empty frame. */
    pixels: ArrayLike<number> | null;
    /** Pixels per side of the image. */
    side?: number;
    /** Drawn size in CSS pixels. */
    size?: number;
    kind?: ColorKind;
    /** What the image shows, for screen readers. */
    label: string;
  }

  let { pixels, side = 28, size = 112, kind = 'prob', label }: Props = $props();

  let canvas: HTMLCanvasElement | undefined = $state();
  let theme = $state(0);

  onMount(() => onThemeChange(() => (theme += 1)));

  /** Any CSS color as [r, g, b], by letting a canvas normalize it. */
  function rgbOf(color: string): [number, number, number] {
    const probe = document.createElement('canvas').getContext('2d');
    if (!probe || !color) return [128, 128, 128];
    probe.fillStyle = color;
    probe.fillRect(0, 0, 1, 1);
    const [r, g, b] = probe.getImageData(0, 0, 1, 1).data;
    return [r, g, b];
  }

  $effect(() => {
    void theme;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    if (canvas.width !== side) {
      canvas.width = side;
      canvas.height = side;
    }
    const from = rgbOf(readToken(canvas, '--surface'));
    const to = rgbOf(readToken(canvas, `--c-${kind}`));
    const image = ctx.createImageData(side, side);
    for (let i = 0; i < side * side; i++) {
      const v = pixels ? Math.min(1, Math.max(0, pixels[i])) : 0;
      image.data[i * 4] = from[0] + (to[0] - from[0]) * v;
      image.data[i * 4 + 1] = from[1] + (to[1] - from[1]) * v;
      image.data[i * 4 + 2] = from[2] + (to[2] - from[2]) * v;
      image.data[i * 4 + 3] = 255;
    }
    ctx.putImageData(image, 0, 0);
  });
</script>

<canvas
  bind:this={canvas}
  style:width={`${size}px`}
  style:height={`${size}px`}
  role="img"
  aria-label={label}
></canvas>

<style>
  canvas {
    display: block;
    border-radius: var(--r-chip);
    outline: 1px solid var(--line);
    image-rendering: pixelated;
    flex: none;
  }
</style>
