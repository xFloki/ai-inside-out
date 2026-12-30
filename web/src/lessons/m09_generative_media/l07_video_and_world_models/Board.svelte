<!-- A 16 × 16 screen. Each pixel's strength is its value from 0 to 1. -->
<script lang="ts">
  import { Grip, kindVar, type ColorKind } from '@kit';

  interface Props {
    pixels: ArrayLike<number> | null;
    kind: ColorKind;
    label: string;
    /** Print the value on pixels above 5%, except in the paddle's row. */
    numbers?: boolean;
    /** A pixel to outline, for example where the ball was one frame ago. */
    ghost?: number | null;
    onpick?: (pixel: number) => void;
    /** With `onpick`: the pixel that can be dragged. */
    grip?: number | null;
  }
  let { pixels, kind, label, numbers = false, ghost = null, onpick, grip = null }: Props = $props();

  let touched = $state(false);

  function pick(event: PointerEvent) {
    if (!onpick || (event.type === 'pointermove' && event.buttons === 0)) return;
    touched = true;
    const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
    const col = Math.floor(((event.clientX - box.left) / box.width) * 16);
    const row = Math.floor(((event.clientY - box.top) / box.height) * 16);
    if (col >= 0 && col < 16 && row >= 0 && row < 16) onpick(row * 16 + col);
  }
</script>

<div
  class="board"
  class:is-live={onpick}
  role="img"
  aria-label={label}
  onpointerdown={pick}
  onpointermove={pick}
>
  {#each { length: 256 } as _, i (i)}
    {@const v = pixels?.[i] ?? 0}
    <i
      style:background={v < 0.01
        ? null
        : `color-mix(in oklab, ${kindVar(kind)} ${(v * 100).toFixed(1)}%, var(--off))`}
      class:is-ghost={i === ghost}
      class:is-bright={v > 0.5}
    >
      {#if numbers && i < 240 && v > 0.05}{Math.round(v * 100)}{/if}
    </i>
  {/each}
  {#if grip !== null}
    <svg class="grip" viewBox="0 0 320 320" aria-hidden="true">
      <Grip
        x={(grip % 16) * 20 + 10}
        y={Math.floor(grip / 16) * 20 + 10}
        r={11}
        color={kindVar(kind)}
        used={touched}
      />
    </svg>
  {/if}
</div>

<style>
  .board {
    position: relative;
    --off: color-mix(in oklab, var(--inst-ink) 5%, var(--surface));
    display: grid;
    grid-template-columns: repeat(16, minmax(0, 1fr));
    grid-template-rows: repeat(16, minmax(0, 1fr));
    gap: 1px;
    width: 100%;
    aspect-ratio: 1;
    padding: 1px;
    border: 1px solid var(--inst-edge);
    border-radius: var(--r-chip);
    background: var(--surface);
  }
  .grip {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }
  .is-live {
    cursor: crosshair;
    touch-action: none;
  }
  i {
    display: grid;
    place-items: center;
    min-width: 0;
    min-height: 0;
    background: var(--off);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-style: normal;
    line-height: 1;
    color: var(--inst-ink);
    white-space: nowrap;
    overflow: visible;
  }
  .is-bright {
    color: var(--surface);
  }
  .is-ghost {
    outline: 1.5px dashed var(--inst-ink-2);
    outline-offset: -1.5px;
  }
</style>
