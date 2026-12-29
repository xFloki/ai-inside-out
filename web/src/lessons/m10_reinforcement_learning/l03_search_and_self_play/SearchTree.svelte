<!--
  The star piece: Monte Carlo tree search grows its tree from the trap position. The first six
  simulations are shown part by part; after that the tree grows quickly up to 500. The search runs
  in the browser (mcts.ts) and, with the default settings, is the exported Python one.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Button,
    ElementSize,
    Legend,
    Piece,
    Readout,
    Scene,
    Slider,
    Timeline,
    Toggle,
    prefersReducedMotion,
  } from '@kit';
  import { loadData } from '@core/data';
  import { clamp } from '@core/math';
  import { createRng } from '@core/rng';
  import Board from './Board.svelte';
  import { grow, legalMoves, perfectValue, play, statsAt, toMove, other } from './mcts';

  const LESSON = 'm10_reinforcement_learning/l03_search_and_self_play';
  interface Tree {
    board: string;
    simulations: number;
    seed: number;
    c: number;
  }
  const SLOW = 6;
  // How many simulations are done at the end of each step.
  const ENDS = [1, 2, 3, 4, 5, SLOW, 20, 40, 80, 150, 300, 500];
  const PARTS = ['Walk down', 'Add a position', 'Finish at random', 'Report back'];

  let tree = $state.raw<Tree | null>(null);
  let c = $state(1.4);
  let seed = $state(29);
  let reveal = $state(false);
  const tl = new Timeline({ duration: ENDS.length * 2, steps: ENDS.map((n) => `${n}`) });
  const box = new ElementSize(620, 340);

  onMount(async () => {
    tree = await loadData<Tree>(LESSON, 'tree');
  });

  const growth = $derived(tree ? grow(tree.board, tree.simulations, createRng(seed), c) : null);
  const k = $derived(clamp(tl.step, 0, ENDS.length - 1));
  const inside = $derived(tl.atEnd ? 1 : clamp(tl.stepT, 0, 1));
  const slow = $derived(k < SLOW);
  /** The part of the current simulation being shown, 0 to 3. */
  const part = $derived(slow ? Math.min(3, Math.floor(inside * 4)) : 3);
  /** Simulations whose result has been counted. */
  const counted = $derived(
    slow
      ? part === 3
        ? ENDS[k]
        : ENDS[k] - 1
      : Math.floor(ENDS[k - 1] + (ENDS[k] - ENDS[k - 1]) * inside + 1e-9),
  );
  /** The simulation on screen. */
  const current = $derived(slow ? ENDS[k] : Math.max(1, counted));
  const stats = $derived(growth ? statsAt(growth, counted) : null);
  const trace = $derived(growth?.traces[current - 1] ?? null);
  const route = $derived(growth?.routes[current - 1] ?? []);
  const shownRoute = $derived(slow && part === 0 ? route.slice(0, -1) : route);
  const alive = (born: number) => born <= counted || (slow && part >= 1 && born === current);

  const width = $derived(Math.max(280, box.width));
  const HEIGHT = 330;
  const px = (x: number) => 14 + x * (width - 28);
  const py = $derived.by(() => {
    const gap = (HEIGHT - 44) / Math.max(1, growth?.maxDepth ?? 6);
    return (depth: number) => 16 + depth * gap;
  });
  /** Dots start large, while there are few, and shrink as the tree fills up. */
  const small = $derived(clamp(4.5 - Math.log2(Math.max(1, counted / SLOW)) * 0.7, 1.8, 4.5));
  const radius = (visits: number) => small + Math.sqrt(visits) * 0.62;
  const cornersSeen = $derived(
    (stats?.moves ?? [])
      .filter((m) => m.move === 2 || m.move === 6)
      .reduce((sum, m) => sum + m.visits, 0),
  );

  const shares = $derived.by(() => {
    const out: Record<number, number> = {};
    if (tree) for (const m of legalMoves(tree.board)) out[m] = 0;
    if (stats && counted) for (const m of stats.moves) out[m.move] = m.visits / counted;
    return out;
  });
  const losing = $derived(
    tree && reveal
      ? legalMoves(tree.board).filter((m) => perfectValue(play(tree!.board, m)) === 1)
      : [],
  );
  const favorite = $derived.by(() => {
    if (!stats || counted < 1) return null;
    const best = Math.max(...stats.moves.map((m) => m.visits));
    return stats.moves.find((m) => m.visits === best)!.move;
  });
  const isCorner = $derived(favorite === 2 || favorite === 6);
  const mover = $derived(trace && tree ? other(toMove(trace.path.reduce(play, tree.board))) : 'O');
  const KIND: Record<string, string> = { X: 'X wins', O: 'O wins', draw: 'a draw' };

  function rerun() {
    tl.pause();
    if (prefersReducedMotion()) return tl.seek(tl.duration);
    tl.seek(SLOW * tl.stepDuration);
    tl.play();
  }
  function reset() {
    c = 1.4;
    seed = 29;
    reveal = false;
    tl.reset();
  }
</script>

<Piece
  id="search-tree"
  title="A search grows its tree"
  data="real"
  prompt="Press play. The corners look good at first. Watch where the attention is after 500 simulations, then reveal who was right."
  source="lessons/m10_reinforcement_learning/l03_search_and_self_play/mcts.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={growth !== null} speeds>
    {#snippet children()}
      <div class="layout">
        <section class="now">
          <h4>O to move: share of the simulations</h4>
          {#if tree}
            <Board
              board={tree.board}
              size={204}
              {shares}
              {losing}
              marked={favorite}
              label="The position. Each free cell shows the share of simulations that started there."
            />
          {/if}
        </section>
        <section class="tree" use:box.observe>
          <h4>The tree: one dot per position, larger for more visits</h4>
          {#if growth && stats}
            <svg
              {width}
              height={HEIGHT}
              role="img"
              aria-label={`Search tree after ${counted} simulations`}
            >
              {#each growth.nodes as node (node.id)}
                {#if node.parent >= 0 && alive(node.born)}
                  {@const up = growth.nodes[node.parent]}
                  <line
                    class="edge"
                    x1={px(up.x)}
                    y1={py(up.depth)}
                    x2={px(node.x)}
                    y2={py(node.depth)}
                    stroke-width={0.6 + Math.sqrt(stats.visits[node.id]) * 0.28}
                  />
                {/if}
              {/each}
              {#if counted < SLOW}
                <text class="root" x={px(growth.nodes[0].x) + 14} y={py(0) + 4}>
                  the position on the board
                </text>
              {/if}
              {#each growth.nodes as node (node.id)}
                {#if node.parent === 0 && !alive(node.born)}
                  <circle class="ghost" cx={px(node.x)} cy={py(1)} r="5" />
                {/if}
              {/each}
              {#each shownRoute.slice(1) as id, i (i)}
                {@const node = growth.nodes[id]}
                {@const up = growth.nodes[shownRoute[i]]}
                <line
                  class="route"
                  x1={px(up.x)}
                  y1={py(up.depth)}
                  x2={px(node.x)}
                  y2={py(node.depth)}
                />
              {/each}
              {#each growth.nodes as node (node.id)}
                {#if alive(node.born)}
                  <circle
                    class="dot"
                    class:on-route={shownRoute.includes(node.id)}
                    cx={px(node.x)}
                    cy={py(node.depth)}
                    r={radius(stats.visits[node.id])}
                  />
                {/if}
              {/each}
            </svg>
          {/if}
        </section>
      </div>
      <ol class="parts" class:is-fast={!slow}>
        {#each PARTS as name, i (name)}
          <li class:is-on={slow && part === i} class:is-past={slow && i < part}>
            <span>{i + 1}</span>{name}
          </li>
        {/each}
        <li class="finish">
          {#if trace && (part >= 2 || !slow)}
            <Board
              board={trace.final}
              size={52}
              mini
              label={`Random finish: ${KIND[trace.result]}`}
            />
            <span>random finish: {KIND[trace.result]}</span>
          {/if}
        </li>
      </ol>
    {/snippet}

    {#snippet caption()}
      {#if !trace}
        Growing the tree…
      {:else if slow && part === 0}
        Simulation {current}: start at the position on the board{route.length > 2
          ? ' and follow the most promising moves'
          : ''}.
      {:else if slow && part === 1}
        Simulation {current}: try a move that is not in the tree yet, and add the position it leads
        to.
      {:else if slow && part === 2}
        Simulation {current}: finish the game with random moves. This one ends in {trace.result ===
        'draw'
          ? 'a draw'
          : `a win for ${trace.result}`}.
      {:else if slow}
        Simulation {current}: the new position scores {trace.value} for {mover}, who moved there.
        Every position on the way back counts it.
      {:else if counted < 500}
        {counted} simulations. The search {isCorner
          ? 'likes a corner: random opponents rarely punish it'
          : 'prefers an edge'}.
      {:else}
        500 simulations. The most visited move is {isCorner ? 'still a corner' : 'an edge'}. {isCorner
          ? 'With this setting the search has not seen through the trap.'
          : cornersSeen >= 60
            ? "X's best reply now gets enough simulations to show how the corners lose."
            : 'But it hardly looked at the corners, so this is luck more than insight.'}
      {/if}
    {/snippet}
    {#snippet position()}
      {counted}/500
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="simulations" value={String(counted)} />
    <Legend
      items={[
        { kind: 'tool', label: 'share of simulations', mark: 'box' },
        { kind: 'tool', label: 'this simulation', mark: 'line' },
      ]}
    />
  {/snippet}
  {#snippet controls()}
    <Slider label="Curiosity (c)" bind:value={c} min={0} max={3} step={0.1} oninput={rerun} />
    <Toggle label="Reveal which moves lose" bind:checked={reveal} />
    <Button
      variant="quiet"
      onclick={() => {
        seed += 1;
        rerun();
      }}
    >
      Other random games
    </Button>
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: 13.5rem minmax(0, 1fr);
    gap: var(--sp-5);
  }
  @media (max-width: 700px) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-4);
    }
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 400;
    letter-spacing: 0;
    color: var(--text-2);
  }
  .tree {
    min-width: 0;
  }
  svg {
    display: block;
  }
  .edge {
    stroke: var(--line-strong);
  }
  .route {
    stroke: var(--c-tool);
    stroke-width: 2.5;
    stroke-linecap: round;
  }
  .ghost {
    fill: none;
    stroke: var(--text-3);
    stroke-dasharray: 2 3;
  }
  .root {
    font-family: var(--font-mono);
    font-size: 12px;
    fill: var(--text-2);
  }
  .dot {
    fill: var(--text-2);
    stroke: var(--surface);
    stroke-width: 0.75;
  }
  .dot.on-route {
    fill: var(--c-tool);
  }
  .parts {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-4);
    min-height: 3.75rem;
    margin: var(--sp-3) 0 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .parts li {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
  }
  .parts li > span:first-child:not(:only-child) {
    display: grid;
  }
  .parts li:not(.finish) > span {
    display: grid;
    place-items: center;
    width: 1.35rem;
    height: 1.35rem;
    border: 1px solid var(--line-strong);
    border-radius: 50%;
  }
  .parts li.is-on {
    color: var(--text);
  }
  .parts li.is-on > span {
    background: var(--c-tool);
    border-color: var(--c-tool);
    color: var(--surface);
  }
  .parts li.is-past > span {
    border-color: var(--c-tool);
  }
  .finish {
    margin-left: auto;
    min-width: 12rem;
    min-height: 52px;
  }
</style>
