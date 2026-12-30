<!--
  Grip: marks a point of a drawing that can be dragged, before anyone touches it.

  Small arrowheads around the point say which ways it moves, and a ring spreads from it a few
  times when it first comes into view. It is decoration: the element you drag, its keyboard
  support and its name stay with the piece. Draw it inside the parent's <svg>.

    <Grip x={px} y={py} color={kindVar('vector')} used={touched} />
    <Grip x={px} y={py} axis="x" />
-->
<script lang="ts">
  import { getPieceContext } from './context';

  interface Props {
    /** Center, in the pixels of the svg. */
    x: number;
    y: number;
    /** The ways it moves: both, or only sideways. */
    axis?: 'both' | 'x';
    /** Color of the ring that spreads, as CSS. */
    color?: string;
    /** Radius of the mark that the arrowheads surround. */
    r?: number;
    /** True once it has been dragged: the ring stops, the arrowheads stay. */
    used?: boolean;
  }

  let { x, y, axis = 'both', color = 'var(--text)', r = 9, used = false }: Props = $props();

  const piece = getPieceContext();
  const turns = $derived(axis === 'x' ? [0, 180] : [0, 90, 180, 270]);
  let seen = $state(false);

  function watch(node: SVGGElement) {
    const observer = new IntersectionObserver(
      (entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) return;
        seen = true;
        observer.disconnect();
      },
      { threshold: 1 },
    );
    observer.observe(node);
    return { destroy: () => observer.disconnect() };
  }
</script>

{#if !piece?.capturing}
  <g class="grip" transform={`translate(${x} ${y})`} aria-hidden="true" use:watch>
    {#if seen && !used}
      <circle class="wave" {r} style:stroke={color} />
    {/if}
    {#each turns as turn (turn)}
      <path
        class="way"
        d={`M${r + 4} -4.5 L${r + 9} 0 L${r + 4} 4.5`}
        transform={`rotate(${turn})`}
      />
    {/each}
  </g>
{/if}

<style>
  .grip {
    pointer-events: none;
  }
  .way {
    fill: none;
    stroke: var(--text);
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .wave {
    fill: none;
    stroke-width: 2.5;
    vector-effect: non-scaling-stroke;
    opacity: 0;
    transform-origin: 0 0;
    /* Three times and under five seconds: it points, it does not keep moving. */
    animation: grip-wave 1.5s var(--ease) 3;
  }
  @keyframes grip-wave {
    from {
      opacity: 0.9;
      transform: scale(1);
    }
    to {
      opacity: 0;
      transform: scale(3);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .wave {
      animation: none;
    }
  }
</style>
