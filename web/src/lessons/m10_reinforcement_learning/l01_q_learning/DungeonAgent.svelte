<!--
  The star piece: an agent plays the same dungeon 400 times and fills in its table.

  Ten of the 400 games are shown, one per step of the timeline; inside a step the agent walks that
  game's real path and every value changes at the move that changed it. The run is trained in the
  browser by qlearning.ts, which reproduces the Python run exactly for the default settings.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Button,
    ElementSize,
    Goal,
    Legend,
    Piece,
    Readout,
    Scene,
    Slider,
    Timeline,
    Toggle,
    isCapturing,
    prefersReducedMotion,
  } from '@kit';
  import { loadData } from '@core/data';
  import { clamp, lerp } from '@core/math';
  import { fmt, fmtPct } from '@core/format';
  import DungeonTiles from './DungeonTiles.svelte';
  import {
    ACTION_NAMES,
    cols,
    greedyPath,
    outcomeBlocks,
    outcomeOf,
    startOf,
    tableAt,
    tileAt,
    train,
    type Settings,
    type World,
  } from './qlearning';

  const LESSON = 'm10_reinforcement_learning/l01_q_learning';
  const SHOWN = [1, 2, 3, 5, 10, 25, 50, 100, 200, 400];
  const BLOCK = 10;

  let exported = $state.raw<(World & Settings) | null>(null);
  let epsilon = $state(1);
  let fade = $state(true);
  let gamma = $state(0.9);
  let seed = $state(3);
  let picked = $state<number | null>(null);

  const tl = new Timeline({
    duration: SHOWN.length * 2.4,
    steps: SHOWN.map((n) => `game ${n}`),
  });
  const box = new ElementSize(520, 330);

  onMount(async () => {
    exported = await loadData<World & Settings>(LESSON, 'run');
  });

  const run = $derived(
    exported ? train(exported, { ...exported, epsilon, fade, gamma, seed }, SHOWN) : null,
  );
  const game = $derived(run?.games[clamp(tl.step, 0, SHOWN.length - 1)] ?? null);

  // The walk takes the first 85% of a step; then the picture rests on the result.
  const walked = $derived(
    game ? (tl.atEnd ? 1 : clamp(tl.stepT / 0.85, 0, 1)) * game.moves.length : 0,
  );
  const done = $derived(Math.floor(walked + 1e-9));
  const finished = $derived(game !== null && done >= game.moves.length);
  const table = $derived(game ? tableAt(game, done) : []);
  const current = $derived(game && !finished ? game.moves[done] : null);

  const place = (state: number): [number, number] => {
    const n = exported ? cols(exported) : 1;
    return [Math.floor(state / n), state % n];
  };
  const agent = $derived.by((): [number, number] | null => {
    if (!game) return null;
    if (!current) return place(game.moves[game.moves.length - 1].next);
    const [r0, c0] = place(current.state);
    const [r1, c1] = place(current.next);
    const t = walked - done;
    return [lerp(r0, r1, t), lerp(c0, c1, t)];
  });
  const trail = $derived(
    game && exported
      ? [startOf(exported), ...game.moves.slice(0, done).map((m) => m.next)].slice(-14)
      : [],
  );

  const inspected = $derived(picked ?? (current ? current.state : (trail.at(-2) ?? 0)));
  const blocks = $derived(run && exported ? outcomeBlocks(exported, run.returns, BLOCK) : []);
  const now = $derived(Math.ceil((game?.number ?? 1) / BLOCK) - 1);
  const ending = $derived.by(() => {
    if (!run || !exported) return null;
    const path = greedyPath(exported, run.q);
    return { tile: tileAt(exported, path[path.length - 1]), moves: path.length - 1 };
  });

  const size = $derived(
    Math.floor(clamp(box.width / (exported ? cols(exported) : 8), 32, isCapturing() ? 84 : 64)),
  );

  const RESULT = {
    big: 'opens the big chest',
    small: 'opens the small chest',
    lava: 'falls into the lava',
    none: 'runs out of time',
  };
  const PARTS = [
    { key: 'big', label: 'big chest' },
    { key: 'small', label: 'small chest' },
    { key: 'lava', label: 'lava' },
    { key: 'none', label: 'time up' },
  ] as const;

  /** A new agent has been trained: show its last game. */
  function showLast() {
    tl.pause();
    if (prefersReducedMotion()) {
      tl.seek(tl.duration);
      return;
    }
    tl.seek(tl.duration - tl.stepDuration);
    tl.play();
  }

  function reset() {
    epsilon = 1;
    fade = true;
    gamma = 0.9;
    seed = 3;
    picked = null;
    tl.reset();
  }
</script>

<Piece
  id="dungeon-agent"
  title="An agent learns a dungeon by playing it"
  data="real"
  prompt="Press play and watch the values spread. Then set random moves to 0% and see which chest it settles for."
  source="lessons/m10_reinforcement_learning/l01_q_learning/q_learning.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={run !== null} speeds>
    {#snippet children()}
      <div class="layout">
        <div class="level" use:box.observe>
          {#if exported && game}
            <DungeonTiles
              world={exported}
              q={table}
              {size}
              {agent}
              {trail}
              bind:picked
              exploring={current?.explored ?? false}
            />
          {/if}
        </div>
        <div class="side">
          <section aria-label="How the games ended">
            <h4>How each block of {BLOCK} games ended</h4>
            <div class="history">
              {#each blocks as block, i (i)}
                <span
                  class="bar"
                  class:is-now={now === i}
                  class:is-ahead={i > now}
                  title={`Games ${i * BLOCK + 1} to ${(i + 1) * BLOCK}: ${PARTS.filter(
                    (p) => block[p.key],
                  )
                    .map((p) => `${p.label} ${block[p.key]}`)
                    .join(', ')}`}
                >
                  {#each PARTS as part (part.key)}
                    <i class={part.key} style:flex-grow={block[part.key]}></i>
                  {/each}
                </span>
              {/each}
            </div>
            <p class="ends"><span>game 1</span><span>game 400</span></p>
            <ul class="key">
              {#each PARTS as part (part.key)}
                <li><i class={part.key} aria-hidden="true"></i>{part.label}</li>
              {/each}
            </ul>
          </section>
          <section aria-label="Values of one cell">
            <h4>
              What it expects from {picked === null ? 'this cell' : 'the cell you picked'}
            </h4>
            <dl class="values">
              {#each ACTION_NAMES as name, a (name)}
                <div>
                  <dt>{name}</dt>
                  <dd>{fmt(table[inspected]?.[a] ?? 0)}</dd>
                </div>
              {/each}
            </dl>
          </section>
        </div>
      </div>
    {/snippet}

    {#snippet caption()}
      {#if !game || !exported}
        Loading the level…
      {:else if !finished}
        Game {game.number}: {fmtPct(game.epsilon, 0)} of its moves are random{game.number === 1
          ? ', and its table starts empty'
          : ''}.
      {:else}
        Game {game.number}: after {game.moves.length} moves it {RESULT[
          outcomeOf(exported, game.total)
        ]}.
        {#if game.number === 400 && ending}
          {#if ending.tile === 'C'}
            It has learned a route of {ending.moves} moves to the big chest.
          {:else if ending.tile === 'c'}
            Its best route now ends at the small chest, {ending.moves} moves away.
          {/if}
        {/if}
      {/if}
    {/snippet}

    {#snippet position()}
      game {game?.number ?? 1}/400
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="move" value={String(done)} kind="tool" />
    <Readout label="random moves" value={fmtPct(game?.epsilon ?? 1, 0)} />
    <Legend
      items={[
        { kind: 'prob', label: 'on the map: expects reward', mark: 'box' },
        { kind: 'neg', label: 'on the map: expects a loss', mark: 'box' },
      ]}
    />
    <Goal
      id="m10-l01-impatient"
      label="Leave exploration alone and make the agent settle for the small chest."
      met={ending?.tile === 'c' && epsilon === 1 && fade}
      success="It found both chests. With low patience, 10 points nine moves away are worth less than 1 point five moves away."
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Random moves"
      bind:value={epsilon}
      min={0}
      max={1}
      step={0.05}
      format={(v) => fmtPct(v, 0)}
      oninput={showLast}
    />
    <Toggle label="Fade to 0% over the games" bind:checked={fade} onchange={showLast} />
    <Slider
      label="Patience (γ)"
      bind:value={gamma}
      min={0.3}
      max={0.99}
      step={0.01}
      oninput={showLast}
    />
    <Button
      variant="quiet"
      onclick={() => {
        seed += 1;
        showLast();
      }}
    >
      New agent
    </Button>
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 32rem) minmax(13rem, 1fr);
    gap: var(--sp-5);
  }
  @media (max-width: 760px) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-4);
    }
  }
  .level {
    min-width: 0;
  }
  .side {
    display: grid;
    gap: var(--sp-4);
    align-content: start;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font: inherit;
    letter-spacing: 0;
    color: var(--text-2);
  }
  .history {
    display: flex;
    gap: 1px;
    height: 5.5rem;
  }
  .bar {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 1px;
    opacity: 0.85;
  }
  .bar.is-ahead {
    opacity: 0.25;
  }
  :global(html.is-capture) .layout {
    grid-template-columns: minmax(0, 42rem) minmax(13rem, 1fr);
  }
  .bar.is-now {
    opacity: 1;
    outline: 1.5px solid var(--text);
    outline-offset: 1px;
  }
  .bar i {
    flex-basis: 0;
  }
  .big {
    background: var(--c-token);
  }
  .small {
    background: color-mix(in oklab, var(--c-token) 45%, var(--surface));
  }
  .lava {
    background: var(--c-neg);
  }
  .none {
    background: var(--c-neutral);
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: var(--sp-2) 0 0;
    padding: 0;
    list-style: none;
    color: var(--text-2);
  }
  .key li {
    margin: 0;
  }
  .key i {
    display: inline-block;
    width: 0.7rem;
    height: 0.7rem;
    margin-right: var(--sp-2);
    border-radius: 2px;
  }
  .ends {
    display: flex;
    justify-content: space-between;
    margin: var(--sp-1) 0 0;
    color: var(--text-3);
  }
  .values {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: var(--sp-2);
    margin: 0;
  }
  dt {
    color: var(--text-3);
  }
  dd {
    margin: 0;
    font-size: var(--fs-0);
    color: var(--text);
  }
</style>
