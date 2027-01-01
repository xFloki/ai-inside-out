<!--
  Buttons: what you can do in each step, in the row under the road.

    <Buttons {game} {garage} {practice} ran onchoose={…} />
-->
<script lang="ts">
  import { Button } from '@kit';
  import type { Garage } from './garage.svelte';
  import type { GhostGame } from './ghost-game.svelte';
  import { takeTheWheel } from './hands';
  import type { Practice } from './practice.svelte';

  interface Props {
    game: GhostGame;
    garage: Garage;
    practice: Practice;
    /** The learner pressed Run, and the code has not changed since. */
    ran: boolean;
    /** Shows a moment of step 2. */
    onchoose: (k: number) => void;
  }
  let { game, garage, practice, ran, onchoose }: Props = $props();
  const { show, mode, canGhost } = $derived(game);
</script>

<div class="actions">
  {#if mode !== 'idle'}
    <Button variant="quiet" onclick={game.stop}>Stop</Button>
    {#if mode === 'watch' || mode === 'duel'}
      <Button variant="quiet" onclick={() => (game.quick = !game.quick)}>
        {game.quick ? 'Normal speed' : 'Three times faster'}
      </Button>
    {:else if mode === 'coach'}
      <span class="note">{game.taken} moments at the wheel</span>
    {/if}
  {:else if show === 'hand' && game.fresh}
    <!-- The button on the road is enough. -->
  {:else if show === 'hand'}
    <Button onclick={() => takeTheWheel(game.driveLap)}>Drive it yourself</Button>
    <Button variant="quiet" onclick={game.watch} disabled={!canGhost || !ran}>
      Let my program drive
    </Button>
  {:else if show === 'moment'}
    {#each practice.film as { key }, k (k)}
      <Button variant={k === practice.chosen ? undefined : 'quiet'} onclick={() => onchoose(k)}>
        {['Bend to the left', 'Straight on', 'A touch to the right'][key]}
      </Button>
    {/each}
  {:else if show === 'lap'}
    <Button onclick={() => takeTheWheel(game.driveLap)}>
      {garage.ownLap ? 'Drive a new lap' : 'Drive a lap'}
    </Button>
    <Button variant="quiet" onclick={game.watch} disabled={!canGhost}>Watch the ghost</Button>
  {:else if show === 'coach'}
    <Button variant="quiet" onclick={game.watch} disabled={!canGhost}>Watch the ghost</Button>
    <Button onclick={() => takeTheWheel(game.coach)} disabled={!canGhost}>
      {garage.ownFixes ? 'Coach it again' : 'Coach it'}
    </Button>
    <Button variant="quiet" onclick={() => takeTheWheel(game.race)} disabled={!canGhost}>
      Race it
    </Button>
    {#if garage.ownFixes}
      <button
        type="button"
        class="plain"
        onclick={() => {
          garage.dropFixes();
          void game.learn(false);
        }}
      >
        Forget my corrections
      </button>
    {/if}
  {:else}
    <Button onclick={game.duel} disabled={!canGhost || !game.student.rival}>Let them race</Button>
    <Button variant="quiet" onclick={() => takeTheWheel(game.race)} disabled={!canGhost}>
      Race the first one
    </Button>
  {/if}
</div>

<style>
  .actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-3);
    margin-top: var(--sp-2);
  }
  .note {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  .plain {
    min-height: 2rem;
    padding: 0;
    border: 0;
    background: none;
    color: var(--text-2);
    font: inherit;
    font-size: var(--fs-0);
    text-decoration: underline;
    text-underline-offset: 0.2em;
    cursor: pointer;
  }
</style>
