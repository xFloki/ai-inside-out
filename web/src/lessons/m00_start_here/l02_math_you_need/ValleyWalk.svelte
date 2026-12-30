<!--
  A ball in a valley. The straight line shows the slope under it, and the button takes one step
  downhill: gradient descent before it has a name.
-->
<script lang="ts">
  import { Button, ElementSize, Grip, Legend, Piece, Readout, kindVar } from '@kit';
  import { clamp, linspace } from '@core/math';
  import { num } from '../_shared/plane';
  import { START, height, slope, stepDown } from './valley';

  const X: [number, number] = [-3, 3];
  const TOP = 10.4;
  const PAD = { left: 28, right: 28, top: 16, bottom: 30 };

  let x = $state(START);
  let trail = $state<number[]>([]);
  let dragging = $state(false);
  let touched = $state(false);

  const box = new ElementSize(640, 320);
  const width = $derived(Math.max(260, box.width));
  const tall = $derived(Math.round(clamp(width * 0.5, 230, 330)));
  const sx = (v: number) =>
    PAD.left + ((v - X[0]) / (X[1] - X[0])) * (width - PAD.left - PAD.right);
  const sy = (v: number) => tall - PAD.bottom - (v / TOP) * (tall - PAD.top - PAD.bottom);

  const ground = $derived(
    linspace(X[0], X[1], 121)
      .map((v, i) => `${i ? 'L' : 'M'}${sx(v).toFixed(1)},${sy(height(v)).toFixed(1)}`)
      .join(''),
  );
  const steep = $derived(slope(x));
  // The line reaches 80 pixels to each side of the ball, or less where the drawing ends.
  const line = $derived.by(() => {
    const dx = sx(1) - sx(0);
    const dy = (sy(0) - sy(1)) * steep;
    const half = 80 / Math.hypot(dx, dy);
    const end = (way: 1 | -1) => {
      const side = (way * steep > 0 ? TOP - height(x) : Infinity) / Math.max(Math.abs(steep), 1e-9);
      const at = x + way * Math.min(half, side, 3.2 - way * x);
      return { x: sx(at), y: sy(height(x) + (at - x) * steep) };
    };
    return [end(-1), end(1)];
  });

  const flat = $derived(Math.abs(steep) < 0.1);
  const verdict = $derived.by(() => {
    if (steep === 0)
      return 'Slope 0: the ground is flat. You are at the bottom, and there is nowhere lower to go.';
    if (flat) return 'Almost flat: you are very near the bottom, and the steps are tiny.';
    const uphill = steep > 0 ? 'right' : 'left';
    const down = steep > 0 ? 'left' : 'right';
    return `The ground climbs to the ${uphill}, so the next step goes ${down}. ${
      Math.abs(steep) > 3 ? 'It is steep: a long step.' : 'It is gentle: a short step.'
    }`;
  });

  function place(value: number) {
    x = clamp(Math.round(value * 20) / 20, X[0], X[1]);
    trail = [];
    touched = true;
  }
  function moveTo(event: PointerEvent) {
    const svg = (event.currentTarget as SVGGElement).ownerSVGElement;
    if (!svg) return;
    const share =
      (event.clientX - svg.getBoundingClientRect().left - PAD.left) /
      (width - PAD.left - PAD.right);
    place(X[0] + share * (X[1] - X[0]));
  }
  function onpointerdown(event: PointerEvent) {
    (event.currentTarget as SVGGElement).setPointerCapture(event.pointerId);
    dragging = true;
  }
  function onkeydown(event: KeyboardEvent) {
    const move = { ArrowLeft: -0.1, ArrowDown: -0.1, ArrowRight: 0.1, ArrowUp: 0.1 }[event.key];
    if (move === undefined) return;
    event.preventDefault();
    place(x + move);
  }
  function step() {
    trail = [...trail, x];
    x = stepDown(x);
  }
  function reset() {
    x = START;
    trail = [];
  }
</script>

<Piece
  id="valley"
  title="Which way is down?"
  data="real"
  prompt="Press “Take a step” a few times. Then drag the ball to the other side: which way does it step now?"
  source="lessons/m00_start_here/l02_math_you_need/slopes.py"
  width="text"
  grid={false}
  onreset={reset}
>
  <div use:box.observe>
    <svg {width} height={tall} role="group" aria-label="A valley with a ball on its side">
      <path class="ground" d={ground} />
      <text class="lowest" x={sx(0)} y={tall - 8} text-anchor="middle">0, the lowest</text>
      <text class="lowest" x={sx(0)} y={PAD.top + 12} text-anchor="middle">height: how wrong</text>
      {#each [-2, 2] as tick (tick)}
        <text class="lowest" x={sx(tick)} y={tall - 8} text-anchor="middle">{num(tick)}</text>
      {/each}
      {#each trail as place, i (i)}
        <circle class="trail" cx={sx(place)} cy={sy(height(place))} r="4" />
      {/each}
      <line class="slope" x1={line[0].x} y1={line[0].y} x2={line[1].x} y2={line[1].y} />
      <g
        class="ball"
        class:is-dragging={dragging}
        role="slider"
        tabindex="0"
        aria-label="The ball. Drag, or use the arrow keys."
        aria-valuemin={X[0]}
        aria-valuemax={X[1]}
        aria-valuenow={x}
        aria-valuetext={`Slope ${num(steep)}, height ${num(height(x))}`}
        {onpointerdown}
        onpointermove={(event) => dragging && moveTo(event)}
        onpointerup={() => (dragging = false)}
        onpointercancel={() => (dragging = false)}
        {onkeydown}
      >
        <circle class="hit" cx={sx(x)} cy={sy(height(x))} r="22" />
        <circle class="disc" cx={sx(x)} cy={sy(height(x))} r="10" />
        <Grip x={sx(x)} y={sy(height(x))} axis="x" r={11} color={kindVar('param')} used={touched} />
      </g>
    </svg>
  </div>
  <p class="verdict">{verdict}</p>

  {#snippet readout()}
    <Readout label="slope" value={num(steep)} kind="grad" large />
    <Readout label="position" value={num(x)} kind="param" />
    <Readout label="height" value={num(height(x))} />
    <Readout label="steps" value={String(trail.length)} />
    <Legend items={[{ kind: 'grad', label: 'the slope under the ball', mark: 'line' }]} />
  {/snippet}

  {#snippet controls()}
    <Button onclick={step}>Take a step</Button>
  {/snippet}
</Piece>

<style>
  svg {
    display: block;
  }
  .ground {
    fill: none;
    stroke: var(--text-2);
    stroke-width: 2.5;
  }
  .lowest {
    fill: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .slope {
    stroke: var(--c-grad);
    stroke-width: 3;
    stroke-linecap: round;
  }
  .trail {
    fill: var(--c-param);
    opacity: 0.45;
  }
  .ball {
    cursor: grab;
    touch-action: none;
    outline: none;
  }
  .ball.is-dragging {
    cursor: grabbing;
  }
  .hit {
    fill: transparent;
  }
  .disc {
    fill: var(--c-param);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .ball:focus-visible .disc {
    stroke: var(--text);
    stroke-width: 3;
  }
  .verdict {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text-2);
    min-height: 2.9em;
  }
</style>
