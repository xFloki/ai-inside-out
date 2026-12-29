<!--
  A small ball game next to a neural network's dream of it. Both get the same key presses. The
  network saw two real frames at the start; everything after that it makes up from its own output.
  The learner can take the paddle, cover the real game and play inside the dream.

  The network runs here, in the browser, with the weights exported by the lesson.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import { Goal, Piece, Readout, Scene, Segmented, Timeline, Toggle } from '@kit';
  import { loadTensors, type Tensor } from '@core/data';
  import Board from './Board.svelte';
  import {
    LESSON,
    Rollout,
    autopilot,
    pickNetwork,
    sameFrame,
    type Action,
    type ModelName,
    type State,
  } from './world';

  const START: State = { x: 3, y: 2, vx: 1, vy: 1, paddle: 6 };
  const FRAMES = 240;
  const RATE = 8;

  const tl = new Timeline({ duration: FRAMES / RATE });
  let tensors = $state.raw<Record<string, Tensor> | null>(null);
  let rollout: Rollout | null = null;
  /** Goes up when the rollout changed in a way that `frame` does not show. */
  let version = $state(0);
  let model = $state<ModelName>('long');
  let player = $state<'auto' | 'you'>('auto');
  let held = $state<Action>(0);
  let covered = $state(false);
  /** The frame since which a person plays with the real game covered. */
  let blindSince = $state(0);

  onMount(async () => {
    const loaded = await loadTensors(LESSON, 'weights');
    rollout = new Rollout(START, pickNetwork(loaded, 'long'));
    tensors = loaded;
  });

  const frame = $derived(Math.max(1, Math.min(FRAMES, Math.floor(tl.t * RATE + 1e-6))));
  const view = $derived.by(() => {
    void version;
    if (!tensors || !rollout) return null;
    const game = rollout;
    const you = untrack(() => player === 'you');
    const key = untrack(() => held);
    game.ensure(frame, (state, n) => (you ? key : autopilot(state, n)));
    const right = game.dream.slice(0, frame + 1).map((d, i) => sameFrame(d, game.real[i]!));
    const events = game.states.slice(0, frame + 1).map((s) => s.event);
    return { real: game.real[frame]!, dream: game.dream[frame]!, right, events };
  });
  const lastRight = $derived.by(() => {
    const first = view?.right.indexOf(false) ?? -1;
    return first < 0 ? frame : first - 1;
  });
  const caught = $derived(view?.events.filter((e) => e === 'caught').length ?? 0);
  const missed = $derived(view?.events.filter((e) => e === 'missed').length ?? 0);
  const caughtBlind = $derived(
    covered && player === 'you'
      ? (view?.events.filter((e, i) => e === 'caught' && i > blindSince).length ?? 0)
      : 0,
  );

  let stage = $state<HTMLElement>();
  /** Whether the paddle is held by a key, and not by an on-screen button. */
  let keyHeld = false;
  /** Give the arrow keys to the game. Otherwise the control pressed last keeps them. */
  const takeKeys = () => requestAnimationFrame(() => stage?.focus({ preventScroll: true }));
  const ballLost = $derived(
    view !== null && !view.dream.subarray(0, 15 * 16).some((lit) => lit > 0.5),
  );

  function restart() {
    if (!tensors) return;
    rollout = new Rollout(START, pickNetwork(tensors, model));
    blindSince = 0;
    version++;
    tl.reset();
  }

  function press(action: Action) {
    if (action === held && player === 'you') return;
    if (player === 'auto') {
      player = 'you';
      blindSince = frame;
    }
    held = action;
    rollout?.rewind(frame);
    version++;
    if (action !== 0 && !tl.playing && !tl.atEnd) tl.play();
  }

  const KEYS: Record<string, Action> = { ArrowLeft: -1, ArrowRight: 1, a: -1, d: 1 };
  function key(event: KeyboardEvent, down: boolean) {
    const action = KEYS[event.key];
    if (action === undefined) return;
    event.preventDefault();
    event.stopPropagation();
    keyHeld = down;
    if (down) press(action);
    else if (held === action) press(0);
  }
</script>

<Piece
  id="dream-game"
  title="A game, and a neural network dreaming it"
  data="real"
  prompt="Watch the dream follow the game. Then take the paddle, cover the real game, and keep playing in the dream."
  source="lessons/m09_generative_media/l07_video_and_world_models/model.py"
  onreset={() => {
    model = 'long';
    player = 'auto';
    held = 0;
    covered = false;
    restart();
    takeKeys();
  }}
>
  <Scene timeline={tl} ready={view !== null} autoplay>
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div
      class="stage"
      bind:this={stage}
      role="application"
      tabindex="0"
      aria-label="The game. Hold the left and right arrow keys to move the paddle."
      onkeydown={(e) => key(e, true)}
      onkeyup={(e) => key(e, false)}
      onblur={() => {
        // Pressing an on-screen button also takes the focus. That hold must go on.
        if (keyHeld) press(0);
        keyHeld = false;
      }}
    >
      <figure>
        <figcaption>The real game</figcaption>
        <div class="screen">
          <Board
            pixels={covered ? null : (view?.real ?? null)}
            kind="token"
            label="The real game: a ball and a paddle"
          />
          {#if covered}<span class="cover">covered</span>{/if}
        </div>
      </figure>
      <figure>
        <figcaption>The network’s dream of it</figcaption>
        <Board pixels={view?.dream ?? null} kind="prob" label="The frame the network imagines" />
      </figure>
      <div class="band">
        <span>dream equal to the game?</span>
        <div class="ticks" aria-hidden="true">
          {#each { length: FRAMES } as _, i (i)}
            <i
              class:is-right={i <= frame && view?.right[i]}
              class:is-wrong={i <= frame && view?.right[i] === false}
            ></i>
          {/each}
        </div>
      </div>
    </div>
    {#snippet caption()}
      {#if lastRight === frame}
        The dream matches the game. Hold ← or → on the keyboard, or the buttons below.
      {:else if ballLost}
        The network has lost the ball. The dream went wrong at frame {lastRight + 1}. Reset to try
        again.
      {:else}
        The dream went its own way at frame {lastRight + 1}.
      {/if}
    {/snippet}
    {#snippet position()}frame {frame}{/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="dream exactly right until frame" value={String(lastRight)} kind="prob" large />
    <Readout label="balls caught in the real game" value={String(caught)} kind="token" />
    <Readout label="missed" value={String(missed)} kind="token" />
    <Goal
      id="m09-l07-play-blind"
      label="Take the paddle, cover the real game and catch 3 balls, playing only from the dream."
      met={caughtBlind >= 3}
      progress={caughtBlind / 3}
      success="You steered by a picture that no game engine drew. That is what a world model is for."
    />
  {/snippet}

  {#snippet controls()}
    <div class="pad" role="group" aria-label="Move the paddle">
      {#each [{ a: -1, t: '←', n: 'left' }, { a: 1, t: '→', n: 'right' }] as const as b (b.a)}
        <button
          type="button"
          class:is-held={held === b.a}
          aria-label="Hold to move the paddle {b.n}"
          onpointerdown={(e) => {
            e.currentTarget.setPointerCapture(e.pointerId);
            press(b.a);
          }}
          onpointerup={() => press(0)}
          onpointercancel={() => press(0)}
          onkeydown={(e) => (e.key === ' ' || e.key === 'Enter') && press(b.a)}
          onkeyup={(e) => (e.key === ' ' || e.key === 'Enter') && press(0)}
        >
          {b.t}
        </button>
      {/each}
    </div>
    <Segmented
      label="Who plays"
      bind:value={player}
      options={[
        { value: 'auto', label: 'autopilot' },
        { value: 'you', label: 'you' },
      ]}
      onchange={() => {
        blindSince = frame;
        rollout?.rewind(frame);
        version++;
        if (player === 'you') takeKeys();
      }}
    />
    <Segmented
      label="The network: memory and training"
      bind:value={model}
      options={[
        { value: 'one_frame', label: '1 frame' },
        { value: 'short', label: '2 frames, 2,000 steps' },
        { value: 'long', label: '2 frames, 8,000 steps' },
      ]}
      onchange={(name) => {
        if (tensors) rollout?.swap(pickNetwork(tensors, name));
        version++;
      }}
    />
    <Toggle
      label="Cover the real game"
      bind:checked={covered}
      onchange={() => {
        blindSince = frame;
        takeKeys();
      }}
    />
  {/snippet}
</Piece>

<style>
  .stage {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 20rem));
    justify-content: center;
    gap: var(--sp-3) var(--sp-6);
    border-radius: var(--r-chip);
  }
  @media (max-width: 560px) {
    .stage {
      gap: var(--sp-2);
    }
  }
  .stage:focus-visible {
    outline: 2px solid var(--inst-ink);
    outline-offset: 6px;
  }
  figure {
    margin: 0;
    min-width: 0;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
  }
  figcaption {
    margin-bottom: var(--sp-1);
    font-size: var(--fs-0);
    color: var(--inst-ink-2);
  }
  .screen {
    position: relative;
  }
  .cover {
    position: absolute;
    inset: 0;
    display: grid;
    place-items: center;
    font-size: var(--fs-0);
    color: var(--inst-ink-2);
  }
  .band {
    grid-column: 1 / -1;
    font-size: var(--fs-00);
    color: var(--inst-ink-2);
  }
  .ticks {
    display: flex;
    height: 10px;
    margin-top: var(--sp-1);
  }
  .ticks i {
    flex: 1;
    background: color-mix(in oklab, var(--inst-ink) 8%, var(--surface));
  }
  .ticks .is-right {
    background: var(--c-prob);
  }
  .ticks .is-wrong {
    background: var(--c-grad);
    height: 5px;
    align-self: flex-end;
  }
  .pad {
    display: flex;
    gap: var(--sp-2);
  }
  .pad button {
    width: 3.5rem;
    height: 3rem;
    border: 1px solid var(--inst-edge);
    border-radius: var(--r-chip);
    background: none;
    color: var(--inst-ink);
    font-size: var(--fs-1);
    cursor: pointer;
    touch-action: none;
    user-select: none;
  }
  .pad .is-held {
    background: color-mix(in oklab, var(--inst-ink) 25%, var(--surface));
  }
  .pad button:focus-visible {
    outline: 2px solid var(--inst-ink);
    outline-offset: 2px;
  }
</style>
