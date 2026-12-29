<!--
  CartLane: one cart with its pole on a track, drawn from the side.
    <CartLane state={[0.2, 0, 0.05, 0]} width={300} p={0.7} push={0.4} fallen={false} />
-->
<script lang="ts">
  import { TRACK, type State } from './policy';

  interface Props {
    state: State;
    width: number;
    /** Probability of pushing right, averaged over the last moves. */
    p: number;
    /** Net push over the last moves, from -1 (all left) to 1 (all right); null when it is over. */
    push: number | null;
    fallen: boolean;
  }
  let { state, width, p, push, fallen }: Props = $props();

  const H = 118;
  const FLOOR = 94;
  const POLE = 62;
  const cx = $derived(width / 2 + (state[0] / TRACK) * (width / 2 - 26));
  const degrees = $derived((state[2] * 180) / Math.PI);
</script>

<svg {width} height={H} aria-hidden="true">
  <line class="track" x1="4" x2={width - 4} y1={FLOOR + 6} y2={FLOOR + 6} />
  <line class="stop" x1="5" x2="5" y1={FLOOR - 8} y2={FLOOR + 6} />
  <line class="stop" x1={width - 5} x2={width - 5} y1={FLOOR - 8} y2={FLOOR + 6} />
  <g transform={`translate(${cx},0)`} class:is-fallen={fallen}>
    <line
      class="pole"
      x1="0"
      y1={FLOOR - 14}
      x2="0"
      y2={FLOOR - 14 - POLE}
      transform={`rotate(${degrees} 0 ${FLOOR - 14})`}
    />
    <rect class="cart" x="-21" y={FLOOR - 16} width="42" height="16" rx="3" />
    <circle class="wheel" cx="-11" cy={FLOOR + 1} r="4.5" />
    <circle class="wheel" cx="11" cy={FLOOR + 1} r="4.5" />
    {#if push !== null && !fallen && Math.abs(push) > 0.05}
      <path
        class="push"
        d={`M26,0h${8 + 26 * Math.abs(push)}m-6,-6l6,6-6,6`}
        transform={`translate(0,${FLOOR - 8}) scale(${Math.sign(push)},1)`}
      />
    {/if}
  </g>
  <!-- How likely a push to the right is: the mark slides along the bar. -->
  <rect class="bar" x="4" y={H - 8} width={width - 8} height="4" rx="2" />
  <rect
    class="prob"
    class:is-fallen={fallen}
    x={4 + (width - 8) * Math.min(0.5, p)}
    y={H - 8}
    width={(width - 8) * Math.abs(p - 0.5)}
    height="4"
  />
  <line class="mid" x1={width / 2} x2={width / 2} y1={H - 11} y2={H - 1} />
</svg>

<style>
  svg {
    display: block;
  }
  .track,
  .stop,
  .mid {
    stroke: var(--line-strong);
    stroke-width: 1.5;
  }
  .pole {
    stroke: var(--c-token);
    stroke-width: 5;
    stroke-linecap: round;
  }
  .cart {
    fill: var(--text-2);
  }
  .wheel {
    fill: var(--surface);
    stroke: var(--text-2);
    stroke-width: 2;
  }
  .push {
    fill: none;
    stroke: var(--c-tool);
    stroke-width: 3;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .is-fallen {
    opacity: 0.35;
  }
  .bar {
    fill: var(--grid-strong);
  }
  .prob {
    fill: var(--c-prob);
  }
</style>
