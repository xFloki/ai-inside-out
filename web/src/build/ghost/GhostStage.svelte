<!--
  GhostStage: the right side of "Teach a ghost to drive like you". It puts the game together and
  tells it when the step or the learner's code changes. The parts:

    ghost-game.svelte.ts   who drives, and how a drive ends     Road.svelte      the picture
    student.svelte.ts      the ghost's weights, from Python     Controls.svelte  keys and fingers
    practice.svelte.ts     the three moments of step 2          Buttons.svelte   the row below
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import type { Bench } from '../exercise';
  import Buttons from './Buttons.svelte';
  import Chances from './Chances.svelte';
  import type { Garage } from './garage.svelte';
  import { KEY_NAMES, type GhostStageSpec } from './ghost';
  import { GhostGame } from './ghost-game.svelte';
  import { Practice } from './practice.svelte';
  import Road from './Road.svelte';
  import Scores from './Scores.svelte';
  import WeightTable from './WeightTable.svelte';

  let { bench, garage }: { bench: Bench<GhostStageSpec>; garage: Garage } = $props();
  const show = $derived(bench.step.stage.show);

  // The workbench hands over one bench for as long as the page lives.
  // svelte-ignore state_referenced_locally
  const game = new GhostGame(bench, garage);
  // svelte-ignore state_referenced_locally
  const practice = new Practice(bench);
  const { student } = game;

  function choose(k: number) {
    practice.choose(k);
    game.cut = true;
  }

  // Another step: the road is empty again.
  $effect(() => {
    void bench.step.id;
    untrack(() => {
      game.newStep();
      if (show === 'moment') choose(0);
    });
  });
  // Python holds new functions.
  $effect(() => {
    if (bench.version > 0) untrack(() => void (show === 'moment' ? practice.read() : game.learn()));
  });
  // The code changed or failed: what is on the road belongs to the old code.
  $effect(() => {
    if (bench.result?.error) untrack(game.stop);
  });
  onMount(() => () => student.cancel());

  /** What the line under the road says when nothing has happened yet. */
  const waiting = $derived.by(() => {
    const { lap, ownLap } = garage;
    switch (show) {
      case 'moment':
        return `The person at the wheel pressed “${KEY_NAMES[practice.moment.key]}” here.`;
      case 'hand':
        return 'This is your car. Take it for a lap, and then press Run to see your program drive.';
      case 'lap':
        return ownLap
          ? `Your lap is ready: ${lap.length} moments.`
          : `A borrowed lap is ready: ${lap.length} moments. Your own is more fun.`;
      case 'coach':
        return 'Your ghost from step 3, and five sheep.';
      case 'score':
        return 'Two ghosts, trained on the same moments.';
    }
  });
</script>

<Road
  {game}
  still={show === 'moment' ? practice.moment : null}
  invites={game.mode === 'idle' &&
    game.fresh &&
    (show === 'hand' || (show === 'lap' && !garage.ownLap))}
/>

<p class="status" role="status">
  {student.training ? 'Training with your code…' : game.status || waiting}
</p>

<Buttons {game} {garage} {practice} ran={bench.result !== null} onchoose={choose} />

{#if show === 'moment'}
  <Chances {practice} canLearn={bench.version > 0} onagain={() => choose(practice.chosen)} />
{:else if show === 'score'}
  <Scores scores={student.scores} ends={game.ends} />
{:else if show !== 'hand' && student.weights && bench.version > 0}
  <WeightTable weights={student.weights} />
{/if}

<style>
  .status {
    min-height: 3em;
    margin-top: var(--sp-3);
    font-size: var(--fs-1);
    line-height: 1.5;
  }
</style>
