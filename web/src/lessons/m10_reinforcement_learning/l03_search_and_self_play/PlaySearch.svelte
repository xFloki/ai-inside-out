<!--
  Play tic-tac-toe against the search and choose how much it may think. Its opinion about every
  cell is shown after it moves.
-->
<script lang="ts">
  import { Button, Goal, Piece, Readout, Segmented } from '@kit';
  import { createRng } from '@core/rng';
  import Board from './Board.svelte';
  import { EMPTY, bestMove, newNode, play, simulate, winner, type Player } from './mcts';

  let budget = $state(10);
  let you = $state<Player>('X');
  let board = $state(EMPTY);
  let thought = $state<Record<number, number>>({});
  let seed = 1;
  let beaten = $state(false);

  const result = $derived(winner(board));

  /** The search answers at once: 1,000 simulations take a few milliseconds. */
  function answer(position: string): string {
    if (winner(position)) return position;
    const rng = createRng((seed += 1));
    const root = newNode(position);
    for (let i = 0; i < budget; i++) simulate(root, rng, 1.4);
    thought = Object.fromEntries(root.children.map((c) => [c.move!, c.visits / budget]));
    return play(position, bestMove(root));
  }

  function pick(cell: number) {
    if (result) return;
    board = answer(play(board, cell));
    if (winner(board) === you && budget === 10) beaten = true;
  }

  function restart() {
    board = EMPTY;
    thought = {};
    if (you === 'O') board = answer(EMPTY);
  }
</script>

<Piece
  id="play-search"
  title="Play against the search"
  data="real"
  prompt="Beat it while it may only think for 10 simulations. Then give it 1,000 and try again."
  source="lessons/m10_reinforcement_learning/l03_search_and_self_play/mcts.py"
  width="text"
  onreset={() => {
    budget = 10;
    you = 'X';
    seed = 1;
    restart();
  }}
>
  <div class="game">
    <Board
      {board}
      size={228}
      onpick={pick}
      over={result !== null}
      label={`Your board. You play ${you}.`}
    />
    <div class="side">
      <p class="status" aria-live="polite">
        {#if result === 'draw'}
          A draw.
        {:else if result === you}
          You win.
        {:else if result}
          The search wins.
        {:else}
          Your move. You play {you}.
        {/if}
      </p>
      {#if Object.keys(thought).length}
        <p class="label">Where it spent its simulations on its last move</p>
        <Board
          board={EMPTY}
          size={132}
          shares={thought}
          label="Share of its simulations per cell, for its last move"
        />
      {:else}
        <p class="label">
          It has not moved yet. After each move you will see here what it was thinking about.
        </p>
      {/if}
    </div>
  </div>
  {#snippet readout()}
    <Readout label="it may think for" value={`${budget} simulations`} />
    <Goal
      id="m10-l03-beat-ten"
      label="Win a game against 10 simulations."
      met={beaten}
      success="Ten simulations over eight free cells is about one glance at each. It can miss a threat in plain sight."
    />
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="Simulations per move"
      options={[
        { value: 10, label: '10' },
        { value: 100, label: '100' },
        { value: 1000, label: '1,000' },
      ]}
      bind:value={budget}
      onchange={restart}
    />
    <Segmented label="You play" options={['X', 'O']} bind:value={you} onchange={restart} />
    <Button variant="quiet" onclick={restart}>New game</Button>
  {/snippet}
</Piece>

<style>
  .game {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-5);
  }
  .status {
    min-height: 1.6em;
    margin: 0 0 var(--sp-4);
    font-family: var(--font-body);
    color: var(--text);
  }
  .label {
    max-width: 12rem;
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
</style>
