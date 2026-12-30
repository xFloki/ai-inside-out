<!--
  "A dungeon that builds itself": the game and its workshop. One of two builders makes maps, the
  workshop throws away those without a way out and measures the others with simulated players, and
  you play the one that fits. Nothing here needs code from the learner.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import { Button, ElementSize, Segmented, kindColor, onThemeChange, readToken } from '@kit';
  import { fmt } from '@core/format';
  import { clamp } from '@core/math';
  import { EXAMPLES } from './examples';
  import { Game, HEARTS, KINDS, type Dungeon, type Harm, type Kind, type Move } from './game';
  import { byExample, byRules, learn, read, route, type Floor } from './map';
  import MapEditor from './MapEditor.svelte';
  import MapThumb from './MapThumb.svelte';
  import { Bot, LEVELS, PLAYERS, pick, trials, type Trial } from './workshop';
  import type { DungeonWorld, Palette, Theme } from './world';

  const HURT: Record<Harm, string> = {
    spikes: 'Spikes: one heart. They show their tips a turn before.',
    fire: 'Fire: one heart. The floor glows a turn before.',
    blast: 'The blast takes two hearts. Two steps away is far enough.',
    arrow: 'An arrow: one heart. Leave the red line in time.',
  };
  const TRAPPED: Record<Harm, string> = {
    spikes: 'spikes',
    fire: 'fire',
    blast: 'blast',
    arrow: 'archer',
  };
  type Builder = 'rules' | 'learned';
  const TRIED = 300;

  // ── The two builders ──
  let builder = $state<Builder>('rules');
  let style = $state(EXAMPLES[0].id);
  let look = $state(10);
  let drawn = $state.raw<Record<string, boolean[]>>(
    Object.fromEntries(EXAMPLES.map((e) => [e.id, read(e.rows)])),
  );
  const example = $derived(drawn[style]);
  const habits = $derived(learn(example, look));
  const samples = $derived([1, 2, 3, 4, 5, 6].map((seed) => byExample(habits, look, seed)));
  const changed = $derived(
    EXAMPLES.some((e) => e.id === style && read(e.rows).some((open, i) => open !== example[i])),
  );
  function maker(): (seed: number) => Floor {
    if (builder === 'rules') return byRules;
    const [h, l] = [habits, look];
    return (seed) => byExample(h, l, seed);
  }

  // ── The workshop ──
  let level = $state<string>('easy');
  const wanted = $derived(LEVELS.find((l) => l.id === level)!);
  let seed = 2;
  let list = $state.raw<Trial[]>([]);
  let chosen = $state(-1);
  let building = $state(false);
  /** The difficulty and the builder of the maps in the list, which the controls may have left. */
  let made = $state.raw<{ level: (typeof LEVELS)[number]; builder: Builder; theme: Theme }>({
    level: LEVELS[0],
    builder: 'rules',
    theme: 'castle',
  });
  let job = 0;
  function build() {
    const mine = ++job;
    const goal = wanted;
    const run = trials(maker(), goal, seed++);
    made = { level: goal, builder, theme: builder === 'rules' ? 'castle' : (style as Theme) };
    building = true;
    watching = false;
    list = [];
    chosen = -1;
    const one = () => {
      if (mine !== job) return;
      const { value, done } = run.next();
      if (value) list = [...list, value];
      if (!done) return void setTimeout(one, 45);
      building = false;
      const best = pick(list, goal);
      if (best >= 0) enter(best);
    };
    one();
  }

  // ── The game ──
  let game = $state.raw<Game | null>(null);
  /** Grows with every turn: the game itself is a plain object. */
  let turn = $state(0);
  let watching = $state(false);
  /** Grows every time you lose hearts, for the red flash. */
  let ouch = $state(0);
  let news = $state('');
  let score = $state<Record<string, { played: number; lost: number }>>({});
  let games = 0;
  const now = $derived.by(() => {
    void turn;
    return (
      game && {
        you: game.you,
        hearts: game.hearts,
        gems: game.gems,
        over: game.over,
        turns: game.turn,
        monsters: [...game.monsters],
        barrels: [...game.barrels.keys()],
        sword: game.sword,
        shield: game.shield,

        left: game.monsters.length,
      }
    );
  });
  const trial = $derived(list[chosen]);

  function enter(k: number) {
    const dungeon = list[k]?.dungeon;
    if (!dungeon) return;
    chosen = k;
    watching = false;
    load(dungeon);
  }
  function load(dungeon: Dungeon) {
    game = new Game(dungeon, 900 + games++);
    turn = 0;
    news = '';
    ouch = 0;
    cut = true;
    world?.load(dungeon, made.theme);
  }
  function act(move: Move) {
    if (!game || game.over) return;
    const events = game.play(move);
    turn++;
    world?.show(events, move);
    if (events.some((e) => e.what === 'bite' || e.what === 'hurt')) ouch++;
    for (const e of events) {
      if (e.what === 'bite') {
        const m = game.monsters.find((x) => x.id === e.id);
        news = `${m ? KINDS[m.kind].name : 'Something'} bites: ${e.hearts === 1 ? 'one heart' : 'two hearts'}.`;
      } else if (e.what === 'hurt') news = HURT[e.by];
      else if (e.what === 'block')
        news = `Your shield takes it. ${game.shield ? 'It holds one more.' : 'It breaks.'}`;
      else if (e.what === 'sword') news = 'A sword! Your hits count double.';
      else if (e.what === 'shield') news = 'A shield! It takes the next two blows.';
      else if (e.what === 'light') news = 'The fuse burns. Get away!';
      else if (e.what === 'blast') news = 'Boom.';
      else if ((e.what === 'kill' || e.what === 'hit') && e.by) {
        if (e.what === 'kill') news = `The ${TRAPPED[e.by]} got one for you.`;
      } else if (e.what === 'kill') news = 'Got it.';
      else if (e.what === 'hit') news = 'It is still standing.';
      else if (e.what === 'gem') news = `Gem ${game.gems} of 3.`;
      else if (e.what === 'potion') news = 'Two hearts back.';
    }
    if (game.over && !watching) {
      const old = score[made.level.id] ?? { played: 0, lost: 0 };
      score[made.level.id] = {
        played: old.played + 1,
        lost: old.lost + (game.over === 'dead' ? 1 : 0),
      };
    }
  }
  function again() {
    if (game) load(game.dungeon);
    watching = false;
  }

  // ── A simulated player, at a speed you can follow ──
  let bot = new Bot(1);
  let botClock = 0;
  function watch() {
    if (!game) return;
    load(game.dungeon);
    bot = new Bot(500 + games);
    botClock = -0.5;
    watching = true;
  }

  // ── Hands ──
  let stage: HTMLElement | undefined = $state();
  let seen = true;
  let lastKey = 0;
  const KEYS: Record<string, Move> = {
    ArrowUp: 0, w: 0, W: 0,
    ArrowRight: 1, d: 1, D: 1,
    ArrowDown: 2, s: 2, S: 2,
    ArrowLeft: 3, a: 3, A: 3,
    ' ': 4,
  }; // prettier-ignore
  function yours(move: Move) {
    if (building || !game) return;
    if (watching) {
      again(); // An arrow takes the game back, from the door.
      return;
    }
    act(move);
  }
  function onkeydown(event: KeyboardEvent) {
    if (event.ctrlKey || event.metaKey || event.altKey || !seen) return;
    const target = event.target as Element | null;
    if (target?.closest?.('input, textarea, select, [role="application"], [contenteditable]'))
      return;
    const onButton = target?.closest?.('button, a, summary');
    if (event.key === 'Enter' && !onButton && game?.over) {
      event.preventDefault();
      if (!event.repeat) build();
      return;
    }
    const move = KEYS[event.key];
    if (move === undefined || (move === 4 && onButton)) return;
    event.preventDefault();
    // A key held down walks at a steady pace.
    const at = performance.now();
    if (event.repeat && at - lastKey < 130) return;
    lastKey = at;
    yours(move);
  }
  /** After a click on a control the arrow keys should walk, not change the control. */
  function release(event: MouseEvent) {
    // detail is 0 when the click came from the keyboard.
    if (event.detail > 0)
      requestAnimationFrame(() => (document.activeElement as HTMLElement | null)?.blur());
  }
  let swipe: { x: number; y: number } | null = null;
  function drag(event: PointerEvent) {
    if (!swipe || event.pointerType === 'mouse') return;
    const [dx, dy] = [event.clientX - swipe.x, event.clientY - swipe.y];
    if (Math.max(Math.abs(dx), Math.abs(dy)) < 26) return;
    swipe = { x: event.clientX, y: event.clientY };
    yours(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 1 : 3) : dy > 0 ? 2 : 0);
  }

  // ── Which builder is better: counted here, on this page ──
  let counts = $state.raw<{ name: string; share: number; learned: boolean }[]>([]);
  $effect(() => {
    const [maps, size] = [drawn, look];
    let gone = false;
    const jobs = [
      { name: 'Rules and dice', learned: false, make: () => byRules },
      ...EXAMPLES.map((e) => ({
        name: `Learned: ${e.name}`,
        learned: true,
        make: () => {
          const h = learn(maps[e.id], size);
          return (s: number) => byExample(h, size, s);
        },
      })),
    ];
    const out: typeof counts = [];
    const one = () => {
      if (gone) return;
      const { name, learned, make } = jobs[out.length];
      const f = make();
      let ok = 0;
      for (let s = 1; s <= TRIED; s++) if (route(f(s)) !== null) ok++;
      out.push({ name, learned, share: ok / TRIED });
      if (out.length < jobs.length) wait = setTimeout(one, 30);
      else counts = out;
    };
    let wait = setTimeout(one, 350);
    return () => ((gone = true), clearTimeout(wait));
  });

  // ── The picture ──
  let canvas: HTMLCanvasElement | undefined = $state();
  let world: DungeonWorld | null = null;
  let flat = $state(false);
  let cut = true;
  const box = new ElementSize(720, 460);
  const height = $derived(clamp(Math.round(box.width * (box.width < 520 ? 1 : 0.64)), 320, 560));
  const palette = (el: Element): Palette => ({
    dark: readToken(el, '--inst-bg'),
    edge: readToken(el, '--inst-edge'),
    light: readToken(el, '--inst-ink'),
    dim: readToken(el, '--inst-ink-3'),
    you: kindColor(el, 'token'),
    foe: kindColor(el, 'grad'),
    gem: kindColor(el, 'vector'),
    potion: kindColor(el, 'attention'),
    exit: kindColor(el, 'prob'),
    barrel: kindColor(el, 'tool'),
  });

  onMount(() => {
    let gone = false;
    let raf = 0;
    let before = 0;
    const stopTheme = onThemeChange(() => canvas && world?.setPalette(palette(canvas)));
    const eye = new IntersectionObserver(([e]) => (seen = e.isIntersecting), { threshold: 0.25 });
    if (stage) eye.observe(stage);
    build();
    const loop = (ms: number) => {
      raf = requestAnimationFrame(loop);
      const dt = Math.min(0.1, (ms - before) / 1000 || 0);
      before = ms;
      if (!game || !seen) return;
      if (watching && !game.over) {
        botClock += dt;
        if (botClock > 0.17) {
          botClock = 0;
          act(bot.decide(game));
        }
      }
      world?.draw(game, ms / 1000, dt, cut);
      cut = false;
    };
    raf = requestAnimationFrame(loop);
    import('./world').then(({ DungeonWorld, hasWebGL }) => {
      if (gone || !canvas) return;
      if (!hasWebGL()) return void (flat = true);
      try {
        world = new DungeonWorld(canvas, palette(canvas));
        world.resize(box.width, box.height, window.devicePixelRatio || 1);
        if (game) world.load(game.dungeon, made.theme);
        cut = true;
      } catch {
        flat = true;
      }
    });
    return () => {
      gone = true;
      job++;
      cancelAnimationFrame(raf);
      eye.disconnect();
      stopTheme();
      world?.dispose();
    };
  });
  $effect(() => {
    const [w, h] = [box.width, box.height];
    untrack(() => world?.resize(w, h, window.devicePixelRatio || 1));
  });

  const percent = (v: number) => `${fmt(100 * v, 0)}%`;
  const thrown = $derived(list.filter((t) => !t.dungeon).length);
  /** What is in this dungeon, for the strip under the game. */
  const guide = $derived.by(() => {
    const d = game?.dungeon;
    if (!d) return [];
    const list: { name: string; about: string; kind: string; count: number | null }[] = [];
    for (const k of Object.keys(KINDS) as Kind[]) {
      const count = d.monsters.filter((m) => m.kind === k).length;
      if (count) list.push({ name: KINDS[k].name, about: KINDS[k].about, kind: 'foe', count });
    }
    const spikes = d.traps.filter((t) => t.kind === 'spikes').length;
    const add = (when: boolean, name: string, about: string, kind: string) =>
      when && list.push({ name, about, kind, count: null });
    add(
      spikes > 0,
      'Spikes',
      'The tips show, and on the next turn they hurt. Monsters too, except bats.',
      'foe',
    );
    add(
      d.traps.length > spikes,
      'Fire',
      'The floor glows, and on the next turn it burns whoever is there.',
      'foe',
    );
    add(
      d.barrels.length > 0,
      'Barrels',
      'Hit one and take two steps away. It blows up everything around it.',
      'barrel',
    );
    add(true, 'Chest', 'A sword that hits twice as hard, or a shield for two blows.', 'you');
    add(true, 'Potion', 'Two hearts, if you have lost any.', 'potion');
    return list;
  });
  const mine = $derived(score[made.level.id]);
  const stale = $derived(
    !building && list.length > 0 && (made.level !== wanted || made.builder !== builder),
  );
</script>

<svelte:window {onkeydown} />

<div class="play on-instrument">
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div
    class="game"
    style:min-height="{height}px"
    use:box.observe
    bind:this={stage}
    onpointerdown={(e) => (swipe = { x: e.clientX, y: e.clientY })}
    onpointermove={drag}
    onpointerup={() => (swipe = null)}
    onpointercancel={() => (swipe = null)}
  >
    <canvas
      bind:this={canvas}
      class:is-hidden={flat}
      role="img"
      aria-label="A dungeon seen from above. You carry the lantern."
    ></canvas>
    <div class="shade"></div>
    {#key ouch}
      {#if ouch}<div class="ouch"></div>{/if}
    {/key}
    {#if game && now}
      <div class="map" class:is-big={flat}>
        <MapThumb
          floor={game.dungeon.floor}
          dungeon={{ ...game.dungeon, things: (void turn, new Map(game.things)) }}
          you={now.you}
          monsters={now.monsters}
          barrels={now.barrels}
          label="The whole dungeon, with you, the monsters and the way out"
        />
      </div>
      <div class="hud">
        <b class:is-bot={watching}>{watching ? 'A simulated player plays' : 'You play'}</b>
        <span class="hearts" role="img" aria-label="{now.hearts} of {HEARTS} hearts">
          {#each { length: HEARTS } as _, i (i)}<i class:is-gone={i >= now.hearts}>♥</i>{/each}
        </span>
        <span class="gems">◆ {now.gems} of 3</span>
        {#if now.sword}<span>Sword</span>{/if}
        {#if now.shield}<span>Shield ×{now.shield}</span>{/if}
      </div>
      {#if now.over && !building}
        <div class="over">
          <h2>
            {#if watching}{now.over === 'out'
                ? 'It got out'
                : 'It did not make it'}{:else if now.over === 'out'}You got out{:else}The dungeon
              wins{/if}
          </h2>
          <p>
            {now.turns} turns, {now.gems} of 3 gems.
            {percent(trial.lose)} of the simulated players lose here.
          </p>
          <div class="actions">
            <Button onclick={(e) => (release(e), build())}>Build the next one</Button>
            <Button variant="quiet" onclick={(e) => (release(e), again())}>
              {watching ? 'Play this one' : 'This one again'}
            </Button>
          </div>
        </div>
      {:else if now.turns === 0 && !watching && !building}
        <p class="invite">
          <span class="by-key">
            <kbd>←</kbd> <kbd>↑</kbd> <kbd>→</kbd> <kbd>↓</kbd> to walk to the green door
          </span>
          <span class="by-hand">Swipe, or use the arrows, to reach the green door</span>
        </p>
      {/if}
    {/if}
    {#if building}
      <p class="invite">Trying map {list.length + 1}…</p>
    {/if}
  </div>

  <div class="pad">
    {#each [[0, '↑', 'Up'], [3, '←', 'Left'], [4, '•', 'Wait a turn'], [1, '→', 'Right'], [2, '↓', 'Down']] as const as [move, sign, name] (move)}
      <button type="button" class="m{move}" aria-label={name} onclick={() => yours(move)}>
        {sign}
      </button>
    {/each}
  </div>

  <div class="panel" onclick={release} role="presentation">
    <p class="how">
      Walk into a monster to hit it. Everything moves when you move, so <b>take your time</b>, and
      <span class="by-key"><kbd>space</kbd></span><span class="by-hand">the middle button</span> waits
      one. The gems are optional.
    </p>
    <p class="status" role="status">{news}</p>
    <Segmented
      label="Who builds the maps"
      bind:value={builder}
      options={[
        { value: 'rules', label: 'Rules and dice' },
        { value: 'learned', label: 'Learned from a drawing' },
      ]}
    />
    <Segmented
      label="How hard"
      bind:value={level}
      options={LEVELS.map((l) => ({ value: l.id, label: l.name }))}
    />
    <div class="actions">
      <Button onclick={build} disabled={building}>
        {stale ? 'Build it' : 'Build another'}
      </Button>
      <Button variant="quiet" onclick={watch} disabled={building || !game}>
        Watch a simulated player
      </Button>
    </div>
    {#if mine}
      <p class="note">
        You have lost {mine.lost} of {mine.played} at “{made.level.name}”. The simulated players
        lose about {percent(made.level.lose)}.
      </p>
    {/if}
  </div>
  <dl class="guide">
    {#each guide as { name, about, kind, count } (name)}
      <div>
        <dt class={kind}>{count === null ? name : `${count} × ${name.toLowerCase()}`}</dt>
        <dd>{about}</dd>
      </div>
    {/each}
  </dl>
</div>

<section>
  <h2>What happened before you came in</h2>
  <p>
    The workshop made {list.length} maps.
    {#if thrown}It threw away {thrown}, because nobody could get from the door to the way out.{:else}All
      of them had a way out.{/if}
    In each map with a way out it put monsters, let {PLAYERS} simulated players try, and counted how many
    lost. You got the one closest to {percent(made.level.lose)}. Pick any other to play it.
  </p>
  <ol class="maps on-instrument">
    {#each list as t, k (t.seed)}
      <li class:is-chosen={k === chosen} class:is-out={!t.dungeon}>
        <button
          type="button"
          disabled={!t.dungeon || building}
          onclick={(e) => {
            release(e);
            enter(k);
            stage?.scrollIntoView({ block: 'nearest' });
          }}
        >
          <MapThumb floor={t.floor} dungeon={t.dungeon} label="Map {k + 1}" />
          <span>
            {#if t.dungeon}<b>{percent(t.lose)}</b> lose, {t.dungeon.monsters.length} monsters{:else}no
              way out{/if}
          </span>
        </button>
      </li>
    {/each}
  </ol>
  <p>
    Look for two maps with a similar number of monsters and very different results. The number alone
    does not tell you how hard a dungeon is, so the workshop measures it.
  </p>
</section>

<section>
  <h2>Two ways to build a map</h2>
  <div class="two">
    <div>
      <h3>Rules and dice</h3>
      <p>
        A person wrote the rules: put down up to nine rooms that do not touch, then dig a corridor
        from each one to the next. The dice only choose where. Each room is joined to the one
        before, so there is always a way out. This is not machine learning, and many games are built
        this way.
      </p>
    </div>
    <div>
      <h3>Learned from a drawing</h3>
      <p>
        Nobody wrote rules here. The program reads one drawing and counts: when the cells around
        look like this, how often is the next one floor? Then it writes a new map one cell at a time
        with those chances, like a language model writes one word after another.
      </p>
    </div>
  </div>

  <div class="learn on-instrument" onclick={release} role="presentation">
    <div>
      <div class="row">
        <Segmented
          label="The drawing it learns from"
          bind:value={style}
          options={EXAMPLES.map((e) => ({ value: e.id, label: e.name }))}
        />
        {#if changed}
          <Button
            variant="quiet"
            onclick={() =>
              (drawn = { ...drawn, [style]: read(EXAMPLES.find((e) => e.id === style)!.rows) })}
          >
            Undo my changes
          </Button>
        {/if}
      </div>
      <MapEditor floor={example} onpaint={(floor) => (drawn = { ...drawn, [style]: floor })} />
      <p class="note">Draw on it: click or drag to dig and to build.</p>
    </div>
    <div>
      <Segmented
        label="Cells it looks at before it writes one"
        bind:value={look}
        options={[1, 2, 4, 6, 10]}
      />
      <div class="samples">
        {#each samples as floor, i (i)}
          <figure class:is-out={route(floor) === null}>
            <MapThumb {floor} label="A map it wrote" />
            <figcaption>{route(floor) === null ? 'no way out' : 'you can get out'}</figcaption>
          </figure>
        {/each}
      </div>
      <Button
        onclick={() => {
          builder = 'learned';
          build();
          stage?.scrollIntoView({ block: 'nearest' });
        }}
        disabled={building}
      >
        Play in maps like these
      </Button>
    </div>
  </div>
  <p>
    Set it to 1 cell and the castle falls apart. With 10 it copies the look of the drawing, and
    still about one castle in four has no way through: it only sees the cells nearby, never the
    whole map.
  </p>
</section>

<section>
  <h2>So which one is better?</h2>
  <div class="count on-instrument">
    <p class="note">Maps with a way out, of {TRIED} built just now in your browser</p>
    {#each counts as { name, share, learned } (name)}
      <div class="bar-row">
        <span>{name}</span>
        <span class="bar"><i class:is-learned={learned} style:width="{100 * share}%"></i></span>
        <span class="value">{percent(share)}</span>
      </div>
    {/each}
  </div>
  <p>
    For most games I would start with rules: you decide everything, and you can guarantee a way out.
    The learned builder earns its place when you can draw what you want but cannot say it in rules.
    Try it: draw your own dungeon above and play in its relatives. Either way, something has to
    check the result, and that part is the same for both.
  </p>
</section>

<style>
  .play {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    border-radius: var(--r-inst);
    overflow: hidden;
    background: var(--surface);
    color: var(--text);
  }
  .game {
    position: relative;
    scroll-margin-top: 5rem;
    overflow: hidden;
    background: var(--surface-sunk);
    touch-action: none;
    user-select: none;
    -webkit-user-select: none;
  }
  canvas {
    position: absolute;
    inset: 0;
    display: block;
    width: 100%;
    height: 100%;
  }
  .is-hidden {
    visibility: hidden;
  }
  .map {
    position: absolute;
    top: var(--sp-3);
    right: var(--sp-3);
    width: clamp(6.5rem, 24%, 11rem);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    overflow: hidden;
    opacity: 0.9;
  }
  .map.is-big {
    inset: 3.5rem var(--sp-3) auto;
    width: auto;
  }
  /* Darker corners, and a red flash when you lose a heart. */
  .shade,
  .ouch {
    position: absolute;
    inset: 0;
    pointer-events: none;
    background: radial-gradient(ellipse at center, transparent 52%, var(--surface-sunk) 118%);
  }
  .ouch {
    background: radial-gradient(ellipse at center, transparent 45%, var(--c-grad) 130%);
    opacity: 0;
    animation: ouch 0.45s ease-out;
  }
  @keyframes ouch {
    from {
      opacity: 0.85;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .ouch {
      animation: none;
    }
  }
  .hud {
    position: absolute;
    top: var(--sp-3);
    left: var(--sp-3);
    display: grid;
    justify-items: start;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .hud > * {
    padding: 0.2em 0.6em;
    border-radius: var(--r-ctl);
    background: var(--surface);
  }
  .hud b {
    color: var(--c-token);
    font-weight: 600;
  }
  .hud .is-bot {
    color: var(--c-tool);
  }
  .hearts i {
    color: var(--c-grad);
    font-style: normal;
    font-size: 1.15em;
  }
  .hearts .is-gone {
    color: var(--line);
  }
  .gems {
    color: var(--c-vector);
  }
  .invite {
    position: absolute;
    inset: auto 0 var(--sp-4);
    width: fit-content;
    max-width: 92%;
    margin-inline: auto;
    padding: 0.35em 0.9em;
    border-radius: var(--r-ctl);
    background: var(--surface);
    font-size: var(--fs-1);
    text-align: center;
  }
  .over {
    position: absolute;
    inset: 0;
    display: grid;
    place-content: center;
    justify-items: center;
    gap: var(--sp-3);
    padding: var(--sp-4);
    background: color-mix(in srgb, var(--surface) 72%, transparent);
    text-align: center;
  }
  .over h2 {
    font-size: var(--fs-5);
  }
  kbd {
    background: none;
    color: inherit;
    padding: 0.05em 0.45em;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
    font-size: 0.9em;
  }
  .by-hand,
  .pad {
    display: none;
  }
  @media (hover: none) {
    .by-key {
      display: none;
    }
    .by-hand {
      display: inline;
    }
    .pad {
      display: grid;
      grid-template: repeat(3, 3.25rem) / repeat(3, 4.5rem);
      grid-template-areas: '. u .' 'l w r' '. d .';
      justify-content: center;
      gap: var(--sp-1);
      padding-top: var(--sp-3);
    }
  }
  .pad button {
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font-size: 1.4rem;
    touch-action: manipulation;
    cursor: pointer;
  }
  .m0 {
    grid-area: u;
  }
  .m1 {
    grid-area: r;
  }
  .m2 {
    grid-area: d;
  }
  .m3 {
    grid-area: l;
  }
  .m4 {
    grid-area: w;
  }
  .panel {
    display: grid;
    align-content: start;
    gap: var(--sp-4);
    padding: var(--sp-4);
    font-size: var(--fs-1);
  }
  .status {
    min-height: 1.5em;
    color: var(--c-token);
  }
  @media (min-width: 64rem) {
    .play {
      grid-template-columns: minmax(0, 1fr) 21rem;
    }
    .pad {
      grid-column: 1;
    }
    .panel {
      grid-column: 2;
      grid-row: 1;
    }
  }
  @media (min-width: 64rem) and (hover: none) {
    .panel {
      grid-row: 1 / span 2;
    }
  }
  .actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-3);
  }
  .guide {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 13rem), 1fr));
    grid-column: 1 / -1;
    gap: var(--sp-3) var(--sp-5);
    padding: var(--sp-4);
    border-top: 1px solid var(--line);
    margin: 0;
    font-size: var(--fs-0);
  }
  dt {
    font-family: var(--font-mono);
    color: var(--c-grad);
  }
  dt.barrel {
    color: color-mix(in srgb, var(--c-grad) 45%, var(--c-token));
  }
  dt.you {
    color: var(--c-token);
  }
  dt.potion {
    color: var(--c-attention);
  }
  dd {
    margin: 0;
    color: var(--text-2);
  }
  .note {
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  section {
    margin-top: var(--sp-7);
  }
  section > p,
  .two p {
    max-width: var(--w-text);
    margin-top: var(--sp-3);
  }
  h2 {
    font-size: var(--fs-4);
  }
  h3 {
    font-size: var(--fs-3);
  }
  .maps {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(8rem, 1fr));
    gap: var(--sp-3);
    margin: var(--sp-4) 0 0;
    padding: var(--sp-4);
    border-radius: var(--r-inst);
    background: var(--surface);
    color: var(--text);
    list-style: none;
  }
  .maps button {
    display: grid;
    gap: var(--sp-2);
    width: 100%;
    padding: var(--sp-1);
    border: 2px solid transparent;
    border-radius: var(--r-ctl);
    background: none;
    color: var(--text-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    text-align: left;
    cursor: pointer;
  }
  .maps b {
    color: var(--text);
  }
  .maps button:hover:not(:disabled) {
    border-color: var(--line-strong);
  }
  .maps .is-chosen button {
    border-color: var(--c-token);
  }
  .maps button:disabled {
    cursor: default;
  }
  .is-out :global(svg) {
    opacity: 0.45;
  }
  .is-out span,
  .is-out figcaption {
    color: var(--c-grad);
  }
  .two {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 22rem), 1fr));
    gap: var(--sp-4) var(--sp-6);
    margin-top: var(--sp-4);
  }
  .learn,
  .count {
    margin-top: var(--sp-5);
    padding: var(--sp-5) var(--sp-4);
    border-radius: var(--r-inst);
    background: var(--surface);
    color: var(--text);
  }
  .learn {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 26rem), 1fr));
    gap: var(--sp-5);
  }
  .learn > div {
    display: grid;
    align-content: start;
    justify-items: start;
    gap: var(--sp-3);
    min-width: 0;
  }
  .row {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    gap: var(--sp-3);
  }
  .samples {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(7.5rem, 1fr));
    gap: var(--sp-3);
    width: 100%;
  }
  figure {
    margin: 0;
  }
  figcaption {
    margin-top: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .count {
    display: grid;
    gap: var(--sp-2);
    max-width: 46rem;
    min-height: 11rem;
    align-content: start;
  }
  .bar-row {
    display: grid;
    grid-template-columns: 9.5rem minmax(0, 1fr) 3rem;
    align-items: center;
    gap: var(--sp-3);
    font-size: var(--fs-0);
  }
  .bar {
    height: 0.8rem;
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    overflow: hidden;
  }
  .bar i {
    display: block;
    height: 100%;
    background: var(--text-2);
  }
  .bar .is-learned {
    background: var(--c-param);
  }
  .value {
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    text-align: right;
  }
</style>
