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
    /** Shifts the label to one side of the arrow (1 or -1), so two arrows that overlap keep theirs apart. */
    labelSide?: -1 | 0 | 1;
    /**
     * Draw the label as the tag that names it in the prompt, clear of the handle on the tip, and
     * inside a square drawing with this side.
     */
    tagWithin?: number;
    /** Points, in pixels, that the tag must not cover: the tips of other arrows. */
    tagAvoid?: [number, number][];
    /** Which side of the arrow the tag tries first (1 or -1), so two arrows on one line keep theirs apart. */
    tagSide?: -1 | 1;
  }

  let {
    x1,
    y1,
    x2,
    y2,
    color,
    width = 2.5,
    dashed = false,
    label,
    labelSide = 0,
    tagWithin,
    tagAvoid = [],
    tagSide = 1,
  }: Props = $props();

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
    // A longer label sits a little further out so it clears the tip and any handle on it.
    const reach = labelSide ? 4 : 18 + (label?.length ?? 1) * 4;
    const ox = ux * reach - uy * labelSide * 18;
    const oy = uy * reach + ux * labelSide * 18;
    // A label pushed sideways grows away from the arrow instead of back over it.
    const sideways = labelSide !== 0 && Math.abs(ox) > Math.abs(oy);
    return {
      bx,
      by,
      points: `${x2},${y2} ${bx - uy * half},${by + ux * half} ${bx + uy * half},${by - ux * half}`,
      lx: x2 + ox,
      ly: y2 + oy * (labelSide && !sideways ? 1.25 : 1) + 4,
      anchor: sideways ? (ox > 0 ? 'start' : 'end') : 'middle',
    };
  });

  /** Center of the tag: past the tip, or beside it where the drawing ends. */
  const tag = $derived.by(() => {
    if (!geometry || !label || tagWithin === undefined) return null;
    const length = Math.hypot(x2 - x1, y2 - y1);
    const [ux, uy] = [(x2 - x1) / length, (y2 - y1) / length];
    const w = 14 + label.length * 8;
    const fits = (x: number, y: number) =>
      x > w / 2 - 2 && x < tagWithin - w / 2 + 2 && y > 9 && y < tagWithin - 9;
    const clear = (x: number, y: number) =>
      tagAvoid.every(([px, py]) => Math.abs(px - x) > w / 2 + 18 || Math.abs(py - y) > 11 + 12);
    // Far enough to clear the handle and its arrowheads, whichever way the tag lies.
    const spot = (dx: number, dy: number) => {
      const far = 24 + (Math.abs(dx) * w) / 2 + Math.abs(dy) * 11;
      return [x2 + dx * far, y2 + dy * far];
    };
    const middle = tagWithin / 2;
    const spots = [
      spot(ux, uy),
      spot(-uy * tagSide, ux * tagSide),
      spot(uy * tagSide, -ux * tagSide),
      // In a corner: back towards the middle.
      spot(0, y2 > middle ? -1 : 1),
      spot(x2 > middle ? -1 : 1, 0),
    ];
    const [x, y] =
      spots.find(([sx, sy]) => fits(sx, sy) && clear(sx, sy)) ??
      spots.find(([sx, sy]) => fits(sx, sy)) ??
      spots[0];
    return { x, y, w };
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
    {#if tag}
      <rect
        class="tag"
        x={tag.x - tag.w / 2}
        y={tag.y - 11}
        width={tag.w}
        height="22"
        rx="4"
        style:--tag={color}
      />
      <text class="label is-tag" x={tag.x} y={tag.y + 5} text-anchor="middle">{label}</text>
    {:else if label}
      <text class="label" x={geometry.lx} y={geometry.ly} text-anchor={geometry.anchor}>
        {label}
      </text>
    {/if}
  </g>
{:else}
  <circle cx={x1} cy={y1} r={width + 1} fill={color} aria-hidden="true" />
{/if}

<style>
  .tag {
    fill: color-mix(in oklab, var(--tag) 16%, var(--surface));
    stroke: var(--tag);
    stroke-width: 1.5;
  }
  .label.is-tag {
    font-size: 15px;
    stroke: none;
  }
  .label {
    font-family: var(--font-mono);
    font-size: 13px;
    font-weight: 700;
    /* Text wears a text token; the arrow it sits on carries the color. */
    fill: var(--text);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 4px;
    stroke-linejoin: round;
  }
</style>
