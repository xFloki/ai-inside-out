<!--
  Controls: how you steer. The arrow keys, or A, W and D, anywhere on the page, and the two halves of
  the road for a finger.

    <Controls {game} {seen} />
-->
<script lang="ts">
  import type { GhostGame } from './ghost-game.svelte';
  import { sideOf, takeTheWheel } from './hands';

  interface Props {
    game: GhostGame;
    /** The road is on screen. */
    seen: boolean;
  }
  let { game, seen }: Props = $props();
  const hands = $derived(game.hands);

  const withOthers = (event: KeyboardEvent) => event.ctrlKey || event.metaKey || event.altKey;

  function ondown(event: KeyboardEvent) {
    if (!event.repeat && takesOver(event)) takeTheWheel(game.yourTurn!);
    const side = sideOf(event.key);
    if (!side || !game.steering || withOthers(event)) return;
    event.preventDefault();
    if (!event.repeat) hands.hold(side, true);
  }
  function onup(event: KeyboardEvent) {
    const side = sideOf(event.key);
    if (!side) return;
    hands.hold(side, false);
    if (game.steering && !withOthers(event)) event.preventDefault();
  }
  /** An arrow key drives whenever a car is in sight, unless you are writing code. */
  function takesOver(event: KeyboardEvent) {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return false;
    if (withOthers(event) || event.shiftKey) return false;
    if (!seen || !game.yourTurn || (game.mode !== 'idle' && game.mode !== 'watch')) return false;
    return !(event.target as Element | null)?.closest?.(
      '[contenteditable="true"], input, textarea, select',
    );
  }
</script>

<svelte:window onkeydown={ondown} onkeyup={onup} onblur={() => hands.letGo()} />

{#if game.steering}
  {#each ['left', 'right'] as const as side (side)}
    <button
      type="button"
      class="pad is-{side}"
      aria-label="Steer {side}"
      onpointerdown={(e) => {
        e.currentTarget.setPointerCapture(e.pointerId);
        hands.hold(side, true);
      }}
      onpointerup={() => hands.hold(side, false)}
      onpointercancel={() => hands.hold(side, false)}
      oncontextmenu={(e) => e.preventDefault()}
    >
      {side === 'left' ? '←' : '→'}
    </button>
  {/each}
{/if}

<style>
  .pad {
    position: absolute;
    bottom: 0;
    display: flex;
    align-items: flex-end;
    width: 50%;
    height: 72%;
    padding: var(--sp-4);
    border: 0;
    background: none;
    color: var(--text);
    font-size: 2rem;
    line-height: 1;
    opacity: 0.65;
    cursor: pointer;
    touch-action: none;
    -webkit-tap-highlight-color: transparent;
  }
  .pad.is-left {
    left: 0;
  }
  .pad.is-right {
    right: 0;
    justify-content: flex-end;
  }
  .pad:active {
    opacity: 1;
  }
</style>
