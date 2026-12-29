<!--
  MazeRounds: a network of 5,977 parameters finds the way out of a maze by rewriting its own
  answer, round after round. Each cell is shaded by the probability the model gives it.

  Data: mazes.json, written by lessons/m11_beyond_transformers/l03_frontier_tour/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Legend, Piece, Readout, Scene, Segmented, Timeline } from '@kit';
  import { loadData } from '@core/data';

  type Size = 'small' | 'medium' | 'large';
  interface Maze {
    side: number;
    /** 0 floor, 1 wall, 2 start, 3 exit. */
    maze: number[];
    route: number[];
    /** Percent per cell, one row per round. */
    answers: number[][];
  }
  const WALL = 1;
  const START_CELL = 2;
  const EXIT = 3;
  const SIZES: { value: Size; label: string }[] = [
    { value: 'small', label: '11 × 11' },
    { value: 'medium', label: '15 × 15' },
    { value: 'large', label: '21 × 21' },
  ];
  const ROUNDS: Record<Size, number> = { small: 12, medium: 24, large: 60 };

  const timeline = (size: Size) =>
    new Timeline({
      duration: 2 + ROUNDS[size] * (size === 'large' ? 0.12 : 0.35),
      steps: ROUNDS[size] + 1,
    });

  let data = $state<Record<Size, Maze[]> | null>(null);
  let size = $state<Size>('medium');
  let which = $state(0);
  let tl = $state.raw(timeline('medium'));
  onMount(async () => {
    data = await loadData<Record<Size, Maze[]>>(
      'm11_beyond_transformers/l03_frontier_tour',
      'mazes',
    );
  });

  function choose(nextSize: Size, nextWhich: number) {
    tl.pause();
    size = nextSize;
    which = nextWhich;
    tl = timeline(nextSize);
  }

  const maze = $derived(data?.[size][which] ?? null);
  const round = $derived(tl.step);
  const answer = $derived(round > 0 ? (maze?.answers[round - 1] ?? null) : null);
  const isWrong = (i: number) =>
    answer !== null && maze !== null && answer[i] > 50 !== (maze.route[i] === 1);
  /** How many cells of one kind (1 = route, 0 = dead end) the model has lit, out of how many. */
  function lit(kind: 0 | 1): [number, number] {
    const cells = maze?.route.flatMap((r, i) => (r === kind && maze.maze[i] !== WALL ? [i] : []));
    return [cells?.filter((i) => (answer?.[i] ?? 0) > 50).length ?? 0, cells?.length ?? 0];
  }
  const route = $derived(lit(1));
  const deadEnds = $derived(lit(0));
  const wrong = $derived(maze && answer ? maze.route.filter((_, i) => isWrong(i)).length : null);
</script>

<Piece
  id="maze-rounds"
  title="Thinking in rounds"
  data="real"
  prompt="Press play and watch the first guess being corrected. Then try the 21 × 21 mazes."
  source="lessons/m11_beyond_transformers/l03_frontier_tour/recursive.py"
  onreset={() => choose('medium', 0)}
  grid={false}
>
  <!-- A Scene keeps the timeline it starts with, so a new maze needs a new Scene. -->
  {#key tl}
    <Scene timeline={tl} ready={data !== null} speeds>
      {#snippet children()}
        <div class="layout">
          {#if maze}
            <svg
              viewBox={`0 0 ${maze.side} ${maze.side}`}
              role="img"
              aria-label={wrong === null
                ? 'A maze, before the first round'
                : `The model's answer after round ${round}: ${wrong} cells wrong`}
            >
              <rect class="floor" width={maze.side} height={maze.side} />
              {#each maze.maze as cell, i (i)}
                {@const x = i % maze.side}
                {@const y = Math.floor(i / maze.side)}
                {#if cell === WALL}
                  <rect class="wall" {x} {y} width="1.02" height="1.02" />
                {:else}
                  {#if answer}
                    <rect
                      class="route"
                      {x}
                      {y}
                      width="1.02"
                      height="1.02"
                      opacity={answer[i] / 100}
                    />
                  {/if}
                  {#if isWrong(i)}
                    <circle class="wrong" cx={x + 0.5} cy={y + 0.5} r="0.16" />
                  {/if}
                  {#if cell === START_CELL || cell === EXIT}
                    <rect
                      class="end"
                      x={x + 0.08}
                      y={y + 0.08}
                      width="0.84"
                      height="0.84"
                      rx="0.2"
                    />
                    <text x={x + 0.5} y={y + 0.74}>{cell === EXIT ? 'E' : 'S'}</text>
                  {/if}
                {/if}
              {/each}
            </svg>
          {:else}
            <div class="loading">Loading the mazes…</div>
          {/if}
          <div class="side">
            <Readout label="round" value={String(round)} large />
            <Readout
              label="cells wrong"
              value={wrong === null ? '–' : String(wrong)}
              kind="grad"
              large
            />
            <Legend
              items={[
                { kind: 'prob', label: 'probably on the route' },
                { kind: 'grad', label: 'wrong for now' },
              ]}
            />
          </div>
        </div>
      {/snippet}
      {#snippet caption()}
        {#if round === 0}
          A new maze: S is the start, E the exit.
        {:else if wrong === 0}
          Solved. Every cell is right.
        {:else if round === ROUNDS[size]}
          Not solved this time: {wrong} cells are still wrong.
        {:else if round <= 3}
          A first guess: {route[0]} of {route[1]} route cells are lit, and so are {deadEnds[0]} of {deadEnds[1]}
          dead-end cells.
        {:else}
          Every round corrects the last answer. Pieces of the real route can go dark on the way.
        {/if}
      {/snippet}
      {#snippet position()}
        round {round}/{ROUNDS[size]}
      {/snippet}
    </Scene>
  {/key}
  {#snippet controls()}
    <Segmented label="Maze" options={SIZES} bind:value={() => size, (v) => choose(v, 0)} />
    <Button onclick={() => choose(size, (which + 1) % 3)}>Next maze ({which + 1} of 3)</Button>
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 28rem) minmax(10rem, 14rem);
    justify-content: center;
    gap: var(--sp-5) var(--sp-6);
    align-items: center;
  }
  svg,
  .loading {
    display: block;
    width: 100%;
    aspect-ratio: 1;
    border-radius: var(--r-chip);
  }
  .floor {
    fill: var(--surface-sunk);
  }
  .wall {
    fill: color-mix(in oklab, var(--text) 38%, var(--surface));
  }
  .route {
    fill: var(--c-prob);
  }
  .wrong {
    fill: var(--c-grad);
    stroke: var(--surface);
    stroke-width: 0.06;
  }
  .end {
    fill: var(--text);
  }
  text {
    fill: var(--surface);
    font-family: var(--font-mono);
    font-size: 0.7px;
    font-weight: 700;
    text-anchor: middle;
  }
  .side {
    display: grid;
    gap: var(--sp-4);
    justify-items: start;
  }
  @media (max-width: 40rem) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
    }
    .side {
      grid-template-columns: auto auto;
      justify-content: start;
      gap: var(--sp-3) var(--sp-6);
    }
    .side > :global(:last-child) {
      grid-column: 1 / -1;
    }
  }
</style>
