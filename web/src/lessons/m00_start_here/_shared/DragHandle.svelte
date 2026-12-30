<!--
  A point of the plane that can be dragged with the pointer or moved with the arrow keys
  (Shift for whole units). Drawn inside the parent's <svg>; `value` is in plane coordinates.
-->
<script lang="ts">
  import { clamp } from '@core/math';
  import { Grip, kindVar, type ColorKind } from '@kit';
  import { snap, type Vec2 } from './linalg';
  import { vecLabel, type PlaneScale } from './plane';

  interface Props {
    value: Vec2;
    scale: PlaneScale;
    /** Spoken name, e.g. "Vector a". */
    label: string;
    kind?: ColorKind;
    step?: number;
    /** Where the handle is drawn, when that differs from `value` (for example mid-animation). */
    at?: Vec2;
    onchange?: (value: Vec2) => void;
  }

  let {
    value = $bindable(),
    scale,
    label,
    kind = 'vector',
    step = 0.25,
    at,
    onchange,
  }: Props = $props();

  let dragging = $state(false);
  let used = $state(false);
  const shown = $derived(at ?? value);

  function set(x: number, y: number) {
    const r = scale.range;
    used = true;
    value = [clamp(snap(x, step), -r, r) + 0, clamp(snap(y, step), -r, r) + 0];
    onchange?.(value);
  }

  function moveTo(event: PointerEvent) {
    const svg = (event.currentTarget as SVGGElement).ownerSVGElement;
    if (!svg) return;
    const rect = svg.getBoundingClientRect();
    const k = scale.size / rect.width; // the svg may be scaled by CSS
    const [x, y] = scale.toPlane((event.clientX - rect.left) * k, (event.clientY - rect.top) * k);
    set(x, y);
  }

  function onpointerdown(event: PointerEvent) {
    (event.currentTarget as SVGGElement).setPointerCapture(event.pointerId);
    dragging = true;
    moveTo(event);
  }

  function onpointermove(event: PointerEvent) {
    if (dragging) moveTo(event);
  }

  function onpointerup() {
    dragging = false;
  }

  function onkeydown(event: KeyboardEvent) {
    const d = event.shiftKey ? 1 : step;
    const moves: Record<string, Vec2> = {
      ArrowLeft: [-d, 0],
      ArrowRight: [d, 0],
      ArrowUp: [0, d],
      ArrowDown: [0, -d],
    };
    const move = moves[event.key];
    if (!move) return;
    event.preventDefault();
    event.stopPropagation(); // the arrow keys also step the enclosing scene
    set(value[0] + move[0], value[1] + move[1]);
  }
</script>

<g
  class="handle"
  class:is-dragging={dragging}
  role="slider"
  tabindex="0"
  aria-label={`${label}. Drag, or use the arrow keys.`}
  aria-valuenow={value[0]}
  aria-valuetext={vecLabel(value)}
  style:--handle={kindVar(kind)}
  {onpointerdown}
  {onpointermove}
  {onpointerup}
  onpointercancel={onpointerup}
  {onkeydown}
>
  <Grip x={scale.x(shown[0])} y={scale.y(shown[1])} color={kindVar(kind)} {used} />
  <circle class="hit" cx={scale.x(shown[0])} cy={scale.y(shown[1])} r="20" />
  <circle class="ring" cx={scale.x(shown[0])} cy={scale.y(shown[1])} r="9" />
  <circle class="dot" cx={scale.x(shown[0])} cy={scale.y(shown[1])} r="4" />
</g>

<style>
  .handle {
    cursor: grab;
    touch-action: none;
    outline: none;
  }
  .handle.is-dragging {
    cursor: grabbing;
  }
  .hit {
    fill: transparent;
  }
  .ring {
    fill: color-mix(in oklab, var(--handle) 22%, var(--surface));
    stroke: var(--handle);
    stroke-width: 2;
    transition: r var(--t-fast) var(--ease);
  }
  .dot {
    fill: var(--handle);
  }
  .handle:hover .ring,
  .handle.is-dragging .ring {
    r: 11px;
  }
  .handle:focus-visible .ring {
    stroke: var(--text);
    stroke-width: 3;
  }
</style>
