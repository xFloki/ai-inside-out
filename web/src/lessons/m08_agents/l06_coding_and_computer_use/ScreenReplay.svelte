<!--
  Screen replay: an agent operates a settings screen by looking and clicking.

  Left: the screen as it is. Right: the last screenshot the model received. The two
  differ whenever the model has acted without looking, which is where clicks go wrong.

  The run is in screen.json, written by
  lessons/m08_agents/l06_coding_and_computer_use/export.py. The model is scripted; the
  screen, its hit testing and its state are the code in computer_use.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Readout, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import MiniScreen from './MiniScreen.svelte';
  import { actionText, isStale, lastSeen, type ScreenRun } from './replay';

  const LESSON = 'm08_agents/l06_coding_and_computer_use';
  const STEPS = 9;
  const tl = new Timeline({ duration: STEPS * 1.5, steps: STEPS });

  let run = $state<ScreenRun | null>(null);
  onMount(async () => {
    run = await loadData<ScreenRun>(LESSON, 'screen');
  });

  const steps = $derived(run?.steps ?? []);
  // The picture turns at the start of a step, so pressing "next" answers at once.
  const at = $derived(Math.ceil(tl.t / tl.stepDuration - 1e-6));
  const k = $derived(Math.min(at, Math.max(0, steps.length - 1)));
  const step = $derived(steps[k]);
  const missed = $derived(step?.action === 'left_click' && step.hit === 'dark_label');
  const click = $derived(
    step?.coordinate ? { x: step.coordinate[0], y: step.coordinate[1], missed } : null,
  );
  const stale = $derived(isStale(steps, k));
  const count = (action: string) => steps.slice(0, k + 1).filter((s) => s.action === action).length;

  function explain(): string {
    if (!run || !step) return '';
    if (missed)
      return 'The click lands on the words, not on the box. Nothing happens, and nothing tells the model.';
    if (step.action === 'screenshot') {
      if (steps[k - 1]?.hit === 'dark_label')
        return 'The new picture shows the box still empty. Now the model can notice.';
      return k === steps.length - 1
        ? `The picture confirms it. The agent answers: “${run.answer}”`
        : 'A screenshot goes into the context. For the model, this picture is the screen.';
    }
    if (stale) return 'The screen changed. The model is still working from its last picture.';
    return 'The click moves the focus. The model assumes it worked and goes on.';
  }
</script>

<Piece
  id="screen-replay"
  title="The same loop on a screen"
  data="scripted"
  prompt="Step to action 4. The click misses. Which later action finds out?"
  source="lessons/m08_agents/l06_coding_and_computer_use/export.py"
  grid={false}
  onreset={() => tl.reset()}
>
  <Scene timeline={tl} ready={run !== null}>
    {#snippet children()}
      {#if !run || !step}
        <p class="loading">Loading…</p>
      {:else}
        <p class="task">Task: {run.task}</p>
        <div class="screens">
          <figure>
            <figcaption>the screen</figcaption>
            <MiniScreen
              label="The screen as it is now"
              size={run.size}
              elements={run.elements}
              state={step.state}
              {click}
            />
          </figure>
          <figure>
            <figcaption>
              what the model last saw {#if stale}<span class="stale">out of date</span>{/if}
            </figcaption>
            <MiniScreen
              label="The last screenshot the model received"
              size={run.size}
              elements={run.elements}
              state={lastSeen(steps, k)}
            />
          </figure>
        </div>
        <p class="thought">{step.thought}</p>
        <p class="call">{actionText(step)}{step.action === 'screenshot' ? '' : ' → OK'}</p>
      {/if}
    {/snippet}

    {#snippet caption()}
      {explain()}
    {/snippet}

    {#snippet position()}
      action {k + 1}/{STEPS}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="screenshots" value={String(count('screenshot'))} kind="token" />
    <Readout label="clicks" value={String(count('left_click'))} kind="tool" />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 18rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
  .task {
    margin: 0 0 var(--sp-3);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .screens {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--sp-4);
  }
  @media (max-width: 560px) {
    .screens {
      grid-template-columns: minmax(0, 1fr);
    }
  }
  figure {
    margin: 0;
    min-width: 0;
  }
  figcaption {
    margin: 0 0 var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .stale {
    margin-left: var(--sp-2);
    padding: 0 var(--sp-1);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    color: var(--text);
  }
  .thought {
    margin: var(--sp-3) 0 var(--sp-1);
    font-family: var(--font-body);
    min-height: 1.6em;
    color: var(--text);
  }
  .call {
    margin: 0;
    padding: 2px var(--sp-2);
    border-left: 3px solid var(--c-tool);
    background: color-mix(in oklab, var(--c-tool) 14%, var(--surface));
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text);
  }
</style>
