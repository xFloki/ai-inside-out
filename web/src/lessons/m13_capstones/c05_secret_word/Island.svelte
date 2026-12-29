<!--
  Island: the fire, the four keepers, and everything written around them.

  Draws exactly what its props say. The 3D world is loaded on demand; names, speech
  bubbles and votes are ordinary DOM placed over the canvas, so they stay sharp,
  selectable and readable by a screen reader. Without WebGL it shows a flat plan.

    <Island players={['Pip', …]} t={tl.t} said={{ Pip: 'steam' }} speaker="Pip" speakT={0.4}
            roles={null} votes={{}} label="…" bind:ready />
-->
<script lang="ts">
  import { onMount, type Snippet } from 'svelte';
  import { ElementSize, kindColor, onThemeChange, readToken } from '@kit';
  import { clamp, easeInOut } from '@core/math';
  import { placeBubbles } from './bubbles';
  import type { Palette, Projection, World } from './world';

  interface Props {
    /** Names in seat order. */
    players: readonly string[];
    /** Scene time in seconds. The picture is a function of it. */
    t: number;
    /** The word above each keeper: its latest clue. */
    said: Record<string, string>;
    /** Second line of a bubble: what the keeper keeps to itself. */
    thoughts?: Record<string, string>;
    /** Who is talking, and 0 to 1 how far through its turn it is. */
    speaker?: string | null;
    speakT?: number;
    /** Votes on show, voter -> target. */
    votes?: Record<string, string>;
    /** Player -> role once the viewer may know, or null while the lanterns are shut. */
    roles: Record<string, 'lit' | 'unlit'> | null;
    /** 0 to 1: how far the shutters are open. Only matters when `roles` is set. */
    open?: number;
    /** The keeper with a ring under it. */
    selected?: string | null;
    onselect?: (name: string) => void;
    /** Describes the picture for a screen reader. */
    label: string;
    /** Tallest the picture may get, in pixels. */
    maxHeight?: number;
    /** True once the first frame can be drawn. */
    ready?: boolean;
    /** Shown on top of the world, for a question to the viewer. */
    children?: Snippet;
  }

  let {
    players,
    t,
    said,
    thoughts = {},
    speaker = null,
    speakT = 0,
    votes = {},
    roles,
    open = 1,
    selected = null,
    onselect,
    label,
    maxHeight = 470,
    ready = $bindable(false),
    children,
  }: Props = $props();

  /** Fraction of a turn after which the word has been said. */
  const SAID_AT = 0.3;

  const uid = $props.id();
  const box = new ElementSize(640, 440);
  let canvas: HTMLCanvasElement | undefined = $state();
  let world = $state.raw<World | null>(null);
  let flat = $state(false);
  let theme = $state(0);
  let projection = $state.raw<Projection | null>(null);
  let azimuth = $state(0);

  onMount(() => {
    let disposed = false;
    const stopTheme = onThemeChange(() => (theme += 1));
    import('./world').then(({ World, hasWebGL }) => {
      if (disposed || !canvas) return;
      if (hasWebGL()) {
        try {
          world = new World(canvas, palette(canvas));
        } catch {
          flat = true;
        }
      } else {
        flat = true;
      }
      ready = true;
    });
    return () => {
      disposed = true;
      stopTheme();
      world?.dispose();
    };
  });

  function palette(element: Element): Palette {
    return {
      ground: readToken(element, '--inst-raised'),
      rock: readToken(element, '--inst-edge'),
      dark: readToken(element, '--inst-bg'),
      light: readToken(element, '--inst-ink'),
      dim: readToken(element, '--inst-ink-3'),
      token: kindColor(element, 'token'),
    };
  }

  const height = $derived(
    clamp(Math.round(box.width * (box.width < 520 ? 0.88 : 0.7)), 290, maxHeight),
  );

  $effect(() => {
    void theme;
    if (world && canvas) world.setPalette(palette(canvas));
  });

  $effect(() => {
    void theme;
    const turn = speaker ? envelope(speakT) : 0;
    const keepers = players.map((name) => ({
      hop: name === speaker ? clamp(speakT / SAID_AT, 0, 1) : 0,
      open: roles ? open : 0,
      lit: roles?.[name] === 'lit',
      selected: name === selected,
      // Everyone turns to whoever is talking; a voter turns to whoever it accuses.
      lookAt: votes[name]
        ? players.indexOf(votes[name])
        : speaker
          ? players.indexOf(speaker)
          : null,
      look: votes[name] ? 1 : name === speaker ? 0 : turn,
    }));
    if (world) {
      world.resize(box.width, height, window.devicePixelRatio || 1);
      projection = world.draw({ t, keepers, azimuth });
    } else if (flat) {
      projection = plan(box.width, height);
    }
  });

  /** Up in the first fifth of the turn, down in the last sixth, so steps join smoothly. */
  function envelope(x: number): number {
    return easeInOut(clamp(Math.min(x / 0.2, (1 - x) / 0.16), 0, 1));
  }

  /** Positions for the flat plan shown when WebGL is not available. */
  function plan(width: number, h: number): Projection {
    const xs = [0.17, 0.37, 0.63, 0.83];
    const ys = [0.7, 0.42, 0.42, 0.7];
    const at = (i: number, dy: number) => ({ x: xs[i] * width, y: ys[i] * h + dy });
    return {
      heads: xs.map((_, i) => at(i, -20)),
      feet: xs.map((_, i) => at(i, 14)),
      chests: xs.map((_, i) => at(i, 0)),
      fire: { x: width / 2, y: h * 0.72 },
    };
  }

  const seat = (name: string) => players.indexOf(name);
  const words = $derived(
    players.map((name) => (name === speaker && speakT < SAID_AT ? '…' : (said[name] ?? ''))),
  );
  // Second lines need room: on a narrow screen only the speaker's (or the selected one's) is shown.
  const seconds = $derived(
    players.map((name) =>
      box.width >= 520 || name === (speaker ?? selected) ? (thoughts[name] ?? '') : '',
    ),
  );
  const bubbles = $derived(
    projection
      ? placeBubbles(
          projection.heads
            .slice(0, players.length)
            .map((head, i) => ({ ...head, word: words[i], second: seconds[i] })),
          box.width,
        )
      : [],
  );
  const tally = $derived.by(() => {
    const counts: Record<string, number> = {};
    for (const target of Object.values(votes)) counts[target] = (counts[target] ?? 0) + 1;
    return counts;
  });

  // ── Dragging sideways turns the island a little ──
  let drag: { x: number; azimuth: number } | null = null;
  function onDragStart(event: PointerEvent) {
    if ((event.target as Element).closest('button, input, select')) return;
    drag = { x: event.clientX, azimuth };
    (event.currentTarget as Element).setPointerCapture(event.pointerId);
  }
  function onDragMove(event: PointerEvent) {
    if (drag) azimuth = clamp(drag.azimuth - (event.clientX - drag.x) * 0.005, -0.7, 0.7);
  }
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div
  class="world"
  class:is-flat={flat}
  style:height={`${height}px`}
  use:box.observe
  onpointerdown={onDragStart}
  onpointermove={onDragMove}
  onpointerup={() => (drag = null)}
  onpointercancel={() => (drag = null)}
>
  <canvas bind:this={canvas} role="img" aria-label={label}></canvas>

  {#if projection}
    {@const at = projection}
    {#if flat}
      <div class="flat-fire" style:left={`${at.fire.x}px`} style:top={`${at.fire.y}px`}></div>
    {/if}
    <svg class="over" width={box.width} {height} aria-hidden="true">
      <defs>
        <marker
          id={`${uid}-head`}
          viewBox="0 0 10 10"
          refX="7"
          refY="5"
          markerWidth="6"
          markerHeight="6"
          orient="auto-start-reverse"
        >
          <path d="M1 1 9 5 1 9z" />
        </marker>
      </defs>
      {#each bubbles as bubble, i (players[i])}
        {#if bubble && bubble.lifted}
          <path class="leader" d={`M${bubble.x},${bubble.y} L${at.heads[i].x},${at.heads[i].y}`} />
        {/if}
      {/each}
      {#each Object.entries(votes) as [voter, target] (voter)}
        {@const a = at.chests[seat(voter)]}
        {@const c = at.chests[seat(target)]}
        {@const b = {
          x: c.x + clamp((a.x - c.x) * 0.1, -20, 20),
          y: c.y + (seat(voter) - 1.5) * 9,
        }}
        {@const side = seat(voter) < seat(target) ? 1 : -1}
        {@const bend = -30 - Math.abs(a.x - b.x) * 0.2 - (side > 0 ? 0 : 26)}
        <path
          class="vote"
          d={`M${a.x},${a.y} Q${(a.x + b.x) / 2},${(a.y + b.y) / 2 + bend} ${b.x},${b.y}`}
          marker-end={`url(#${uid}-head)`}
        />
      {/each}
    </svg>

    {#each players as name, i (name)}
      {@const bubble = bubbles[i]}
      {#if bubble}
        <div
          class="bubble"
          class:is-new={name === speaker}
          style:left={`${bubble.x}px`}
          style:top={`${bubble.y}px`}
          aria-hidden="true"
        >
          {words[i]}
          {#if seconds[i]}<span class="thought">{seconds[i]}</span>{/if}
        </div>
      {/if}
      <svelte:element
        this={onselect ? 'button' : 'div'}
        class="tag"
        role={onselect ? 'button' : undefined}
        class:is-selected={name === selected}
        style:left={`${at.feet[i].x}px`}
        style:top={`${at.feet[i].y}px`}
        aria-pressed={onselect ? name === selected : undefined}
        onclick={onselect ? () => onselect(name) : undefined}
      >
        <span class="name">{name}</span>
        {#if (roles && open > 0.5) || tally[name]}
          <span class="facts">
            {#if roles && open > 0.5}
              <span class="role" class:is-lit={roles[name] === 'lit'}>{roles[name]}</span>
            {/if}
            {#if tally[name]}
              <span class="count" aria-label="{tally[name]} votes">
                {tally[name]}{box.width < 480 ? '' : tally[name] === 1 ? ' vote' : ' votes'}
              </span>
            {/if}
          </span>
        {/if}
      </svelte:element>
    {/each}
  {/if}

  {@render children?.()}
</div>

<style>
  .world {
    position: relative;
    overflow: hidden;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--inst-bg);
    touch-action: pan-y;
    cursor: grab;
    user-select: none;
  }
  canvas {
    display: block;
    width: 100%;
    height: 100%;
  }
  .is-flat canvas {
    visibility: hidden;
  }
  .flat-fire {
    position: absolute;
    width: 3rem;
    height: 3rem;
    transform: translate(-50%, -50%);
    border-radius: 50%;
    border: 2px solid var(--c-token);
    background: color-mix(in oklab, var(--c-token) 30%, transparent);
  }
  .over {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }
  .vote {
    fill: none;
    stroke: var(--c-prob);
    stroke-width: 2.5;
    stroke-linecap: round;
  }
  marker path {
    fill: var(--c-prob);
  }
  .leader {
    stroke: var(--line-strong);
    stroke-width: 1;
  }
  .bubble {
    position: absolute;
    transform: translate(-50%, -100%);
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 2px var(--sp-2);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--inst-panel);
    color: var(--text);
    font-size: var(--fs-1);
    font-weight: 600;
    line-height: 1.4;
    white-space: nowrap;
    pointer-events: none;
  }
  .bubble.is-new {
    border-color: var(--c-token);
    box-shadow: inset 0 -2px 0 var(--c-token);
  }
  .thought {
    border-top: 1px dashed var(--line-strong);
    color: var(--text-2);
    font-size: var(--fs-00);
    font-weight: 400;
  }
  .tag {
    position: absolute;
    transform: translate(-50%, 0);
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 1px var(--sp-2);
    border: 1px solid transparent;
    border-radius: var(--r-ctl);
    background: color-mix(in oklab, var(--inst-bg) 80%, transparent);
    color: var(--text);
    font: inherit;
    font-size: var(--fs-00);
    line-height: 1.4;
    white-space: nowrap;
  }
  button.tag {
    cursor: pointer;
  }
  button.tag:hover,
  .tag.is-selected {
    border-color: var(--line-strong);
  }
  .tag:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .name {
    font-weight: 600;
  }
  .facts {
    display: flex;
    gap: 0.6em;
  }
  .role {
    color: var(--text-2);
  }
  .role.is-lit {
    box-shadow: inset 0 -2px 0 var(--c-token);
  }
  .count {
    box-shadow: inset 0 -2px 0 var(--c-prob);
  }
</style>
