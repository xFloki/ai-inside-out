<!--
  OpenModel: the drawing the landing page opens with. A language model taken apart into seven
  plates, one per kind of thing in the course. It opens by itself once, then the visitor can turn
  it, bring a plate forward to read it, close it, and send the sentence through.

    <OpenModel client:load data={opened} plates={plates} />

  The 3D scene lives in opened-scene.ts and arrives with a dynamic import. Until then, without
  WebGL and without JavaScript, the page shows the `fallback` slot: a flat drawing of the same
  seven plates. The names under the plates are real buttons, so it all works from the keyboard.
-->
<script lang="ts">
  import { onMount, type Snippet } from 'svelte';
  import { prefersReducedMotion } from '@kit';
  import { easeInOut, easeOut, clamp } from '@core/math';
  import type { OpenedData, OpenedScene, PlatePlace, PlateKind } from './opened-scene';

  export interface PlateInfo {
    kind: PlateKind;
    name: string;
    /** What the visitor is looking at, in two or three sentences. */
    text: string;
    module: string;
    href: string;
  }

  interface Props {
    data: OpenedData;
    plates: readonly PlateInfo[];
    children?: Snippet;
  }
  let { data, plates, children }: Props = $props();

  const N = 7;
  let canvas = $state<HTMLCanvasElement>();
  let stage = $state<HTMLDivElement>();
  let ready = $state(false);
  let places = $state<PlatePlace[]>([]);
  let selected = $state<number | null>(null);
  let hovered = $state<number | null>(null);
  let opened = $state(true);
  let running = $state(false);
  let done = $state(false);
  let tall = $state(false);

  // Where things are, and where they are going. Drawn only while something changes.
  const now = {
    open: 0,
    focus: Array<number>(N).fill(0),
    lift: Array<number>(N).fill(0),
    yaw: 0,
    pitch: 0,
    pulse: null as number | null,
    joined: 0,
  };
  let turn = { yaw: 0, pitch: 0 };
  let scene: OpenedScene | undefined;
  let frame = 0;
  let last = 0;
  let still = false;
  let opening = 0;
  const OPEN_TIME = 1.7;
  const RUN_TIME = 4.6;
  let runTime = 0;

  const active = $derived(selected === null ? null : plates[selected]);

  function wake() {
    if (!frame && scene) {
      last = performance.now();
      frame = requestAnimationFrame(tick);
    }
  }

  /** Moves a value toward its target; returns whether it still has some way to go. */
  function approach(from: number, to: number, dt: number, speed: number): [number, boolean] {
    if (still) return [to, false];
    const next = to + (from - to) * Math.exp(-speed * dt);
    return Math.abs(next - to) < 0.0008 ? [to, false] : [next, true];
  }

  function tick(time: number) {
    frame = 0;
    if (!scene) return;
    const dt = Math.min(0.05, (time - last) / 1000);
    last = time;
    let moving = false;

    const goal = opened ? 1 : 0;
    if (still) opening = goal;
    if (opening !== goal) {
      opening = clamp(opening + (Math.sign(goal - opening) * dt) / OPEN_TIME, 0, 1);
      moving = true;
    }
    now.open = easeInOut(opening);

    for (let i = 0; i < N; i++) {
      let more: boolean;
      [now.focus[i], more] = approach(now.focus[i], selected === i ? 1 : 0, dt, 6);
      moving ||= more;
      [now.lift[i], more] = approach(now.lift[i], hovered === i ? 1 : 0, dt, 12);
      moving ||= more;
    }
    let more: boolean;
    [now.yaw, more] = approach(now.yaw, turn.yaw, dt, 9);
    moving ||= more;
    [now.pitch, more] = approach(now.pitch, turn.pitch, dt, 9);
    moving ||= more;

    if (running) {
      runTime = still ? RUN_TIME : runTime + dt;
      const u = runTime / RUN_TIME;
      now.pulse = u < 0.85 ? -0.4 + (u / 0.85) * 4.4 : 4;
      now.joined = easeOut(clamp((u - 0.85) / 0.15, 0, 1));
      if (u >= 1) {
        running = false;
        done = true;
        now.pulse = null;
      }
      moving = true;
    }

    places = scene.draw(now);
    if (moving) frame = requestAnimationFrame(tick);
  }

  onMount(() => {
    still = prefersReducedMotion();
    let gone = false;
    let observer: ResizeObserver | undefined;
    (async () => {
      const probe = document.createElement('canvas');
      if (!canvas || !stage || !probe.getContext('webgl2')) return;
      const css = getComputedStyle(stage);
      const read = (name: string) => css.getPropertyValue(name).trim();
      const mono = read('--font-mono');
      const [module] = await Promise.all([
        import('./opened-scene'),
        // A font that fails to load must not stop the model: the fallback font will do.
        document.fonts.load(`500 20px ${mono}`).catch(() => []),
      ]);
      if (gone) return;
      try {
        scene = new module.OpenedScene(canvas, data, {
          plate: read('--surface'),
          ink: read('--text'),
          line: read('--line'),
          kinds: Object.fromEntries(
            module.PLATES.map((kind) => [kind, read(`--c-${kind}`)]),
          ) as Record<PlateKind, string>,
          param: read('--c-param'),
          mono,
        });
      } catch {
        return; // No 3D here: the flat drawing stays.
      }
      observer = new ResizeObserver(() => {
        if (!stage || !scene) return;
        tall = stage.clientWidth < 640;
        scene.resize(stage.clientWidth, stage.clientHeight);
        places = scene.draw(now);
        wake();
      });
      ready = true;
      observer.observe(stage);
      wake();
    })();
    return () => {
      gone = true;
      observer?.disconnect();
      cancelAnimationFrame(frame);
      scene?.dispose();
    };
  });

  // ── Hands ──
  let drag: { x: number; y: number; yaw: number; pitch: number; moved: boolean } | null = null;

  const local = (event: PointerEvent) => {
    const box = canvas!.getBoundingClientRect();
    return [event.clientX - box.left, event.clientY - box.top] as const;
  };
  function down(event: PointerEvent) {
    drag = { x: event.clientX, y: event.clientY, ...turn, moved: false };
    canvas?.setPointerCapture(event.pointerId);
  }
  function move(event: PointerEvent) {
    if (drag) {
      const dx = event.clientX - drag.x;
      const dy = event.clientY - drag.y;
      if (Math.hypot(dx, dy) > 5) drag.moved = true;
      if (drag.moved) {
        turn = {
          yaw: clamp(drag.yaw + dx * 0.004, -0.75, 0.75),
          pitch: clamp(drag.pitch + (event.pointerType === 'touch' ? 0 : dy * 0.003), -0.3, 0.45),
        };
        wake();
      }
    } else if (event.pointerType === 'mouse' && scene) {
      const next = scene.pick(...local(event));
      if (next !== hovered) {
        hovered = next;
        wake();
      }
    }
  }
  function up(event: PointerEvent) {
    const wasDrag = drag?.moved;
    drag = null;
    if (wasDrag || !scene) return;
    const hit = scene.pick(...local(event));
    if (!opened) toggle();
    else choose(hit === selected ? null : hit);
  }
  function leave() {
    hovered = null;
    wake();
  }

  function choose(i: number | null) {
    selected = i;
    hovered = null;
    if (i !== null) {
      opened = true;
      turn = { yaw: 0, pitch: 0 };
    }
    wake();
  }
  function toggle() {
    selected = null;
    opened = !opened;
    turn = { yaw: 0, pitch: 0 };
    wake();
  }
  function run() {
    selected = null;
    opened = true;
    done = false;
    now.joined = 0;
    runTime = 0;
    running = true;
    wake();
  }
  function keys(event: KeyboardEvent) {
    if (selected === null) return;
    if (event.key === 'Escape') choose(null);
    else if (event.key === 'ArrowRight') choose((selected + 1) % N);
    else if (event.key === 'ArrowLeft') choose((selected + N - 1) % N);
    else return;
    event.preventDefault();
  }
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div
  class="open-model"
  class:is-ready={ready}
  class:is-reading={selected !== null}
  onkeydown={keys}
>
  <div class="stage on-instrument" bind:this={stage}>
    {#if !ready}
      <div class="fallback">{@render children?.()}</div>
    {/if}
    <canvas
      bind:this={canvas}
      class:is-over={hovered !== null}
      aria-hidden="true"
      onpointerdown={down}
      onpointermove={move}
      onpointerup={up}
      onpointercancel={() => (drag = null)}
      onpointerleave={leave}
    ></canvas>
    {#if ready}
      <div class="names" class:is-tall={tall} class:is-off={selected !== null || !opened}>
        {#each plates as plate, i (plate.kind)}
          {@const place = places[i]}
          {#if place}
            <button
              type="button"
              tabindex={selected !== null || !opened ? -1 : 0}
              style:left={`${tall ? place.right + 10 : place.x}px`}
              style:top={`${tall ? (place.top + place.bottom) / 2 : place.y + 12}px`}
              onclick={() => choose(i)}
              onpointerenter={() => ((hovered = i), wake())}
              onpointerleave={leave}
            >
              <strong>{plate.name}</strong>
              <span>{plate.module}</span>
            </button>
          {/if}
        {/each}
      </div>
    {/if}
  </div>
  {#if active}
    <div class="about" aria-live="polite">
      <h2>{active.name}</h2>
      <p>{active.text}</p>
      <p class="go"><a href={active.href}>{active.module}</a></p>
      <div class="steps">
        <button type="button" class="ctl" onclick={() => choose((selected! + N - 1) % N)}>
          Previous
        </button>
        <button type="button" class="ctl" onclick={() => choose((selected! + 1) % N)}>Next</button>
        <button type="button" class="ctl" onclick={() => choose(null)}>Back to the model</button>
      </div>
    </div>
  {/if}
  {#if ready}
    <div class="bar">
      <button type="button" class="ctl" onclick={run} disabled={running}>
        Send the sentence through
      </button>
      <button type="button" class="ctl" onclick={toggle}>
        {opened ? 'Close the model' : 'Open the model'}
      </button>
      <p aria-live="polite">
        {#if done}
          GPT-2 added “{data.next[0].token.trim()}”. To write more, it does this again for every
          token.
        {:else}
          Drag to turn it. Pick a plate to look closer.
        {/if}
      </p>
    </div>
  {/if}
</div>

<style>
  .open-model {
    position: relative;
  }
  .stage {
    position: relative;
    height: clamp(20rem, 31vw, 28rem);
    background: none;
  }
  .fallback {
    position: absolute;
    inset: 0;
    display: grid;
    align-items: center;
  }
  canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    max-width: none;
    touch-action: pan-y;
    cursor: grab;
    opacity: 0;
  }
  .is-ready canvas {
    opacity: 1;
  }
  canvas:active {
    cursor: grabbing;
  }
  canvas.is-over {
    cursor: pointer;
  }

  .names {
    transition: opacity var(--t-med) var(--ease);
  }
  .names.is-off {
    opacity: 0;
    pointer-events: none;
  }
  .names button {
    position: absolute;
    transform: translateX(-50%);
    display: grid;
    padding: var(--sp-1) var(--sp-2);
    border: 0;
    border-radius: var(--r-ctl);
    background: none;
    color: var(--ink);
    font: inherit;
    font-size: var(--fs-1);
    line-height: 1.3;
    text-align: center;
    white-space: nowrap;
    cursor: pointer;
  }
  .names strong {
    font-weight: 650;
    font-size: 1.0625rem;
  }
  .names span {
    color: var(--ink-3);
    font-size: var(--fs-0);
  }
  .names button:hover strong {
    text-decoration: underline;
    text-underline-offset: 0.2em;
  }
  .names.is-tall span {
    max-width: 8.5rem;
    white-space: normal;
    line-height: 1.2;
  }
  .names.is-tall button {
    transform: translateY(-50%);
    text-align: left;
  }

  .about {
    position: absolute;
    top: 50%;
    left: 50%;
    width: min(27rem, 46%);
    transform: translateY(-58%);
  }
  .about h2 {
    font-size: clamp(2rem, 1.4rem + 2vw, 3rem);
  }
  .about p {
    margin-top: var(--sp-3);
    color: var(--ink-2);
  }
  .about .go a {
    color: var(--ink);
    font-weight: 600;
  }
  .steps {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
    margin-top: var(--sp-5);
  }

  .bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-3);
    margin-top: var(--sp-5);
  }
  .bar p {
    margin-left: var(--sp-2);
    color: var(--ink-2);
    font-size: var(--fs-1);
  }
  .ctl {
    min-height: 2.75rem;
    padding: var(--sp-2) var(--sp-4);
    border: 1px solid var(--rule);
    border-radius: var(--r-ctl);
    background: none;
    color: var(--ink);
    font: inherit;
    font-size: var(--fs-1);
    line-height: 1.2;
    cursor: pointer;
  }
  .ctl:hover {
    border-color: var(--ink-3);
    background: var(--paper-raised);
  }
  .ctl:disabled {
    color: var(--ink-3);
    cursor: default;
  }

  @media (max-width: 40rem) {
    .stage {
      height: 41rem;
    }
    .is-reading .stage {
      height: 24rem;
    }
    .about {
      position: static;
      width: auto;
      transform: none;
    }
  }
</style>
