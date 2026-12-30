<!--
  Six carts start in exactly the same position. Each is driven by the same policy at a different
  moment of its training. The games are played in the browser with the exported numbers
  (policies.json) and replayed as a function of the timeline: 500 moves, ten seconds.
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
    Segmented,
    Slider,
    Timeline,
    prefersReducedMotion,
  } from '@kit';
  import { loadData } from '@core/data';
  import { mean } from '@core/math';
  import { fmt } from '@core/format';
  import CartLane from './CartLane.svelte';
  import { MAX_STEPS, play, type Play } from './policy';

  const LESSON = 'm10_reinforcement_learning/l02_policy_gradients';
  type Method = 'reinforce' | 'baseline' | 'actor_critic';
  interface Checkpoint {
    game: number;
    theta: number[];
  }
  const METHODS = [
    { value: 'reinforce', label: 'REINFORCE' },
    { value: 'baseline', label: '+ baseline' },
    { value: 'actor_critic', label: 'actor-critic' },
  ] as const;

  let policies = $state.raw<Record<Method, Checkpoint[]> | null>(null);
  let method = $state<Method>('actor_critic');
  let seed = $state(1);
  let shove = $state(0);
  const SHOVE_AT = 150;

  const tl = new Timeline({ duration: 10, steps: 10 });
  const box = new ElementSize(1060, 300);

  onMount(async () => {
    policies = (await loadData<{ policies: Record<Method, Checkpoint[]> }>(LESSON, 'policies'))
      .policies;
  });

  const games = $derived(
    policies
      ? policies[method].map((c) => ({ ...c, ...play(c.theta, seed, shove, SHOVE_AT) }))
      : [],
  );
  const now = $derived(Math.min(MAX_STEPS, Math.max(0, Math.floor(tl.t / 0.02 + 1e-6))));
  /**
   * The policy decides 50 times a second and often alternates, which the eye reads as flicker.
   * The bar and the arrow show the average of the last 10 moves (0.2 s) instead.
   */
  function recent(game: Play, at: number, over: boolean) {
    const from = Math.max(0, at - 9);
    const right = mean(game.actions.slice(from, at + 1));
    return { p: mean(game.p.slice(from, at + 1)), push: over ? null : 2 * right - 1 };
  }

  const lanes = $derived(
    games.map((g) => {
      const at = Math.min(now, g.states.length - 1);
      const over = now >= g.actions.length;
      return {
        game: g.game,
        state: g.states[at],
        fallen: over && g.lost,
        ...recent(g, Math.min(at, g.p.length - 1), over),
        seconds: Math.min(now, g.actions.length) * 0.02,
      };
    }),
  );
  const standing = $derived(lanes.filter((l) => !l.fallen).length);
  const survivors = $derived(games.filter((g) => !g.lost).length);
  const columns = $derived(box.width >= 900 ? 3 : 2);
  const laneWidth = $derived(Math.floor((box.width - (columns - 1) * 16) / columns));

  function replay() {
    tl.pause();
    if (prefersReducedMotion()) return tl.seek(tl.duration);
    tl.seek(0);
    tl.play();
  }

  function reset() {
    method = 'actor_critic';
    seed = 1;
    shove = 0;
    tl.reset();
  }
</script>

<Piece
  id="cart-race"
  title="One policy at six moments of its training"
  data="real"
  prompt="Press play and see who is still standing after ten seconds. Then switch to REINFORCE and play again."
  source="lessons/m10_reinforcement_learning/l02_policy_gradients/policy_gradients.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={policies !== null} autoplay>
    {#snippet children()}
      <div use:box.observe>
        <ol class="lanes" style:grid-template-columns={`repeat(${columns}, minmax(0, 1fr))`}>
          {#each lanes as lane (lane.game)}
            <li>
              <p>
                <span>after {lane.game} games</span>
                <b>
                  {lane.fallen
                    ? `lost at ${fmt(lane.seconds, lane.seconds > 9.9 ? 2 : 1)} s`
                    : `${fmt(lane.seconds, 1)} s`}
                </b>
              </p>
              <CartLane
                state={lane.state}
                width={laneWidth}
                p={lane.p}
                push={lane.push}
                fallen={lane.fallen}
              />
            </li>
          {/each}
        </ol>
      </div>
    {/snippet}
    {#snippet caption()}
      {#if now === 0}
        All six carts start in the same position. The untrained one pushes left or right like a coin
        toss.
      {:else if now < MAX_STEPS}
        {standing} of 6 are still standing. A cart is out when the pole leans more than 12° or it leaves
        the track.
      {:else}
        {survivors === 0 ? 'None' : survivors} of the six kept the pole up for all ten seconds.
      {/if}
    {/snippet}
    {#snippet position()}
      {fmt(tl.t, 1)} s
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="still standing" value={`${standing} of 6`} large />
    <Legend
      items={[
        { kind: 'tool', label: 'pushes made, last 0.2 s', mark: 'line' },
        { kind: 'prob', label: 'chance of right, from 50% at the center', mark: 'line' },
      ]}
    />
    <Goal
      id="m10-l02-shove"
      label="Shove the poles at 3 seconds, just hard enough that not even the fully trained policy lasts."
      met={policies !== null &&
        shove > 0 &&
        (games.at(-1)?.actions.length ?? 0) > SHOVE_AT &&
        (lanes.at(-1)?.fallen ?? false)}
      success="Nobody ever shoved it in training, so nothing there checked how it reacts to one. Try the same shove on another method: they do not fail alike, and a quiz below says why."
    />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Trained with" options={METHODS} bind:value={method} onchange={replay} />
    <Slider
      label="Shove at 3 s"
      bind:value={shove}
      min={0}
      max={4}
      step={0.25}
      format={(v) => (v === 0 ? 'none' : `${fmt(v, 2)} rad/s`)}
      oninput={replay}
    />
    <Button
      variant="quiet"
      onclick={() => {
        seed += 1;
        replay();
      }}
    >
      New start
    </Button>
  {/snippet}
</Piece>

<style>
  .lanes {
    display: grid;
    gap: var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  li {
    min-width: 0;
  }
  p {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    column-gap: var(--sp-2);
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  b {
    font-weight: 600;
    color: var(--text);
  }
</style>
