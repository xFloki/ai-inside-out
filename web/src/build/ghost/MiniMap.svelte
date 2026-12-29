<!-- The whole road from above, with the sheep and the cars. -->
<script lang="ts">
  import type { Sheep } from './game';
  import { HALF, ROAD } from './track';

  interface Props {
    sheep: readonly Sheep[];
    dots: { x: number; y: number; look: 'you' | 'ghost' | 'rival' }[];
  }
  let { sheep, dots }: Props = $props();

  const xs = ROAD.middle.map((p) => p[0]);
  const ys = ROAD.middle.map((p) => p[1]);
  const pad = HALF + 2;
  const [left, top] = [Math.min(...xs) - pad, -Math.max(...ys) - pad];
  const box = `${left} ${top} ${Math.max(...xs) + pad - left} ${-Math.min(...ys) + pad - top}`;
  const path = `M${ROAD.middle.map(([x, y]) => `${x.toFixed(1)} ${(-y).toFixed(1)}`).join('L')}Z`;
</script>

<svg viewBox={box} aria-hidden="true">
  <path class="road" d={path} stroke-width={2 * HALF} />
  {#each sheep as s (s.index)}
    <circle class="sheep" cx={s.x} cy={-s.y} r="2" />
  {/each}
  {#each dots as d (d.look)}
    <circle class={d.look} cx={d.x} cy={-d.y} r="3.4" />
  {/each}
</svg>

<style>
  svg {
    display: block;
    width: 100%;
    max-height: 100%;
  }
  .road {
    fill: none;
    stroke: var(--surface);
    stroke-opacity: 0.8;
  }
  .sheep {
    fill: var(--text);
  }
  .you {
    fill: var(--c-token);
  }
  .ghost {
    fill: var(--c-prob);
  }
  .rival {
    fill: var(--c-attention);
  }
</style>
