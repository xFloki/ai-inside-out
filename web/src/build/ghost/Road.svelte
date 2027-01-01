<!--
  Road: the game on screen. The 3D meadow with the small map, the lamps of the keys and, before the
  first drive, an invitation over it. It moves the game's clock and draws what the game shows.

    <Road {game} still={null} invites />
-->
<script lang="ts">
  import { Button } from '@kit';
  import GameStage from '@/games/GameStage.svelte';
  import Controls from './Controls.svelte';
  import type { Look } from './game';
  import { KEY_NAMES } from './ghost';
  import type { GhostGame } from './ghost-game.svelte';
  import { takeTheWheel } from './hands';
  import MiniMap from './MiniMap.svelte';
  import type { Still } from './practice.svelte';
  import type { Meadow } from './world';

  interface Props {
    game: GhostGame;
    /** A moment of step 2, which stands on the road instead of a drive. */
    still: Still | null;
    /** Ask the reader to drive, before any code. */
    invites: boolean;
  }
  let { game, still, invites }: Props = $props();

  let world = $state.raw<Meadow | null>(null);
  let flat = $state(false);
  let seen = $state(true);
  let element: HTMLElement;
  let dots = $state.raw<{ x: number; y: number; look: Look }[]>([]);
  /** When the map was drawn last. It moves ten times a second, which is enough for dots. */
  let mapped = 0;

  // svelte-ignore state_referenced_locally
  game.onbegin = () => element.scrollIntoView({ block: 'nearest' });

  function frame(dt: number, t: number) {
    game.advance(dt);
    const sight = game.look(still);
    if (t - mapped > 0.09) {
      mapped = t;
      dots = sight.cars.map(({ car, look }) => ({ x: car.x, y: car.y, look }));
    }
    const { sheep, startled, cut } = game;
    world?.draw({ ...sight, t, dt, sheep, startled, cut });
    game.cut = false;
  }

  const who = $derived.by(() => {
    if (game.mode === 'drive' || (game.mode === 'coach' && game.wheel === 'you'))
      return 'You drive';
    if (game.mode === 'watch' && game.show === 'hand')
      return `Your program drives: ${game.pressed}, ${KEY_NAMES[game.pressed]}`;
    return game.mode === 'coach' || game.mode === 'watch' ? 'Ghost drives' : '';
  });
</script>

<div class="game" bind:this={element}>
  <GameStage
    load={() => import('./world').then((m) => m.Meadow)}
    {frame}
    always={game.mode !== 'idle'}
    label="A road through a meadow at dusk, seen from behind a small car."
    ratio={[0.62, 0.95]}
    limits={[300, 460]}
    bind:world
    bind:flat
    bind:seen
  >
    <div class="map" class:is-big={flat}>
      <MiniMap sheep={game.sheep} {dots} />
    </div>
    {#if game.show !== 'moment' && game.mode !== 'idle'}
      <div class="lamps" aria-hidden="true">
        {#each ['←', '↑', '→'] as arrow, k (k)}
          <span class:is-on={game.pressed === k}>{arrow}</span>
        {/each}
        {#if who}<b class:is-you={who.startsWith('You ')}>{who}</b>{/if}
      </div>
    {/if}
    {#if invites}
      <div class="invite">
        <Button onclick={() => takeTheWheel(game.driveLap)}>Drive the car</Button>
        <p>
          <span class="by-key">Press <kbd>←</kbd> or <kbd>→</kbd> to start. </span>No code needed.
        </p>
      </div>
    {/if}
    <Controls {game} {seen} />
  </GameStage>
</div>

<style>
  .game {
    margin: calc(-1 * var(--sp-4)) calc(-1 * var(--sp-4)) 0;
    background: var(--surface-sunk);
    touch-action: manipulation;
    user-select: none;
    -webkit-user-select: none;
  }
  .map {
    position: absolute;
    top: var(--sp-3);
    right: var(--sp-3);
    width: clamp(6rem, 22%, 9.5rem);
  }
  .map.is-big {
    inset: var(--sp-4);
    width: auto;
  }
  .lamps {
    position: absolute;
    top: var(--sp-3);
    left: var(--sp-3);
    display: flex;
    align-items: center;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-1);
  }
  .lamps span {
    display: grid;
    place-items: center;
    width: 2rem;
    height: 2rem;
    border-radius: var(--r-ctl);
    background: var(--surface);
    color: var(--text-2);
  }
  .lamps .is-on {
    background: var(--text);
    color: var(--surface);
  }
  .lamps b {
    margin-left: var(--sp-2);
    padding: 0.25em 0.6em;
    border-radius: var(--r-ctl);
    background: var(--surface);
    color: var(--c-prob);
    font-size: var(--fs-0);
    font-weight: 600;
  }
  .lamps .is-you {
    color: var(--c-token);
  }
  .invite {
    position: absolute;
    inset: auto 0 4%;
    display: grid;
    justify-items: center;
    gap: var(--sp-2);
    font-size: var(--fs-1);
    text-align: center;
  }
  .invite p {
    padding: 0.3em 0.8em;
    border-radius: var(--r-ctl);
    background: var(--surface);
  }
  @media (hover: none) {
    .by-key {
      display: none;
    }
  }
  kbd {
    padding: 0.05em 0.45em;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
  }
</style>
