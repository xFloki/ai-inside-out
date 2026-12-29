<!-- An arrow from the origin of the plane (or any point) to a point, in pixel coordinates. -->
<script lang="ts">
  interface Props {
    x1: number;
    y1: number;
    x2: number;
    y2: number;
    /** A CSS color built from a design token, e.g. kindVar('vector'). */
    color: string;
    width?: number;
    dashed?: boolean;
    /** Text drawn just past the tip. */
    label?: string;
  }

  let { x1, y1, x2, y2, color, width = 2.5, dashed = false, label }: Props = $props();

  const HEAD = 10;
  const geometry = $derived.by(() => {
    const dx = x2 - x1;
    const dy = y2 - y1;
    const length = Math.hypot(dx, dy);
    if (length < 1e-6) return null;
    const ux = dx / length;
    const uy = dy / length;
    const head = Math.min(HEAD, length);
    // The shaft stops where the head starts, so a dashed shaft never pokes through the tip.
    const bx = x2 - ux * head;
    const by = y2 - uy * head;
    const half = head * 0.42;
    return {
      bx,
      by,
      points: `${x2},${y2} ${bx - uy * half},${by + ux * half} ${bx + uy * half},${by - ux * half}`,
      lx: x2 + ux * 22,
      ly: y2 + uy * 22 + 4,
    };
  });
</script>

{#if geometry}
  <g aria-hidden="true">
    <line
      {x1}
      {y1}
      x2={geometry.bx}
      y2={geometry.by}
      stroke={color}
      stroke-width={width}
      stroke-linecap="round"
      stroke-dasharray={dashed ? '5 5' : undefined}
    />
    <polygon points={geometry.points} fill={color} />
    {#if label}
      <text class="label" x={geometry.lx} y={geometry.ly} fill={color} text-anchor="middle">
        {label}
      </text>
    {/if}
  </g>
{:else}
  <circle cx={x1} cy={y1} r={width + 1} fill={color} aria-hidden="true" />
{/if}

<style>
  .label {
    font-family: var(--font-mono);
    font-size: 13px;
    font-weight: 700;
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 4px;
    stroke-linejoin: round;
  }
</style>
