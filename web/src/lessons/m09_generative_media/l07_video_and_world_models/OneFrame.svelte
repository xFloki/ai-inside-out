<!--
  Why a world model needs memory. One frame shows where the ball is, not where it is going, so the
  one-frame model spreads its bets. The learner places the ball and picks its direction.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented } from '@kit';
  import { loadTensors, type Tensor } from '@core/data';
  import { fmtPct } from '@core/format';
  import Board from './Board.svelte';
  import { LESSON, SIZE, pickNetwork, predict, render } from './world';

  let tensors = $state.raw<Record<string, Tensor> | null>(null);
  let x = $state(10);
  let y = $state(5);
  let direction = $state('↘');
  let model = $state<'one_frame' | 'long'>('one_frame');
  const PADDLE_AT = 2;
  const VELOCITY: Record<string, [number, number]> = {
    '↖': [-1, -1],
    '↗': [1, -1],
    '↙': [-1, 1],
    '↘': [1, 1],
  };

  onMount(async () => {
    tensors = await loadTensors(LESSON, 'weights');
  });

  const velocity = $derived(VELOCITY[direction]!);
  const at = (px: number, py: number) => render({ x: px, y: py, vx: 1, vy: 1, paddle: PADDLE_AT });
  const now = $derived(at(x, y));
  const beforeX = $derived(x - velocity[0]);
  const beforeY = $derived(y - velocity[1]);
  const guess = $derived(
    tensors ? predict(pickNetwork(tensors, model), at(beforeX, beforeY), now, 0) : null,
  );
  const surest = $derived(guess ? Math.max(...guess.subarray(0, SIZE * (SIZE - 1))) : 0);

  /** Keeps the ball away from the edges, so that all four directions are possible. */
  function place(pixel: number) {
    const keep = (v: number, high: number) => Math.min(high, Math.max(2, v));
    x = keep(pixel % SIZE, SIZE - 3);
    y = keep(Math.floor(pixel / SIZE), SIZE - 5);
  }
  function key(event: KeyboardEvent) {
    const move = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -SIZE, ArrowDown: SIZE }[event.key];
    if (!move) return;
    event.preventDefault();
    place(y * SIZE + x + move);
  }
</script>

<Piece
  id="one-frame"
  title="Where will the ball be next?"
  data="real"
  prompt="Look at the four bets of the one-frame network. Give it two frames. Then drag the ball around."
  source="lessons/m09_generative_media/l07_video_and_world_models/model.py"
  onreset={() => {
    x = 10;
    y = 5;
    direction = '↘';
    model = 'one_frame';
  }}
>
  <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
  <div
    class="pair"
    role="application"
    tabindex="0"
    aria-label="Arrow keys move the ball. It is in column {x + 1}, row {y + 1}."
    onkeydown={key}
  >
    <figure>
      <figcaption>
        What the network sees{model === 'long' ? ': now, and one frame ago (dashed)' : ''}
      </figcaption>
      <Board
        pixels={now}
        kind="token"
        label="The current frame. Click to place the ball."
        ghost={model === 'long' ? beforeY * SIZE + beforeX : null}
        onpick={place}
        grip={y * SIZE + x}
      />
    </figure>
    <figure>
      <figcaption>Its prediction, in percent</figcaption>
      <Board pixels={guess} kind="prob" label="Probability of each pixel being lit next" numbers />
    </figure>
  </div>

  {#snippet readout()}
    <Readout label="most likely pixel for the ball" value={fmtPct(surest, 0)} kind="prob" large />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="The network sees"
      bind:value={model}
      options={[
        { value: 'one_frame', label: '1 frame' },
        { value: 'long', label: '2 frames' },
      ]}
    />
    <Segmented
      label="The ball is really moving"
      bind:value={direction}
      options={Object.keys(VELOCITY)}
    />
  {/snippet}
</Piece>

<style>
  .pair {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 22rem));
    justify-content: center;
    gap: var(--sp-6);
  }
  @media (max-width: 640px) {
    .pair {
      grid-template-columns: minmax(0, 22rem);
      gap: var(--sp-3);
    }
  }
  .pair:focus-visible {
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
</style>
