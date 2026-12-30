<!-- A drawing on the glass, as a small line. -->
<script lang="ts">
  import type { Drawing } from './rune';
  let { drawing, label = '' }: { drawing: Drawing; label?: string } = $props();
  const d = $derived(
    drawing.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(2)} ${y.toFixed(2)}`).join(''),
  );
</script>

<svg
  viewBox="-1 -1 2 2"
  role={label ? 'img' : undefined}
  aria-label={label || undefined}
  aria-hidden={!label}
>
  <path {d} />
</svg>

<style>
  svg {
    display: block;
    width: 100%;
    aspect-ratio: 1;
  }
  path {
    fill: none;
    stroke: currentColor;
    stroke-width: 0.13;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
</style>
