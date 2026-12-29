<!--
  Goal: "reach a target by moving the controls". Unlike the exercises set on paper, it
  lives inside an instrument, next to the readouts or controls of a lesson's own piece.
  The lesson decides whether the target is reached and passes that in as `met`.

    import { Piece, Slider, Readout, Goal } from '@kit';

    const loss = $derived(mseLoss(POINTS, w, b));

    <Piece id="fit-by-hand" …>
      …the screen…
      {#snippet readout()}
        <Readout label="loss" value={fmt(loss)} kind="grad" />
        <Goal
          id="fit-under-0-6"
          label="Get the loss under 0.60 by moving `w` and `b`."
          met={loss < 0.6}
          progress={(START_LOSS - loss) / (START_LOSS - 0.6)}
          success="The best line passes between the points, not through them."
        />
      {/snippet}
    </Piece>

  The goal latches: it is reached the first time `met` turns true after having been
  false since the page loaded, and it stays reached when the learner moves away again.
  A piece that starts in the met state therefore does not complete itself, so choose
  start values that miss the target. Reaching it is saved for the lesson (localStorage);
  on a later visit the goal starts with a "done" mark and can be reached again.

  The text is `label` (`backticks` become inline code) or, for richer markup, children:

    <Goal id="…" met={…}>Get the loss under <strong>0.60</strong>.</Goal>

  `progress` (0 to 1) draws a thin track that shows how close the learner is right now.
  The root carries `data-exercise`, so the lesson layout counts it with the other exercises.
-->
<script lang="ts">
  import { onMount, untrack, type Snippet } from 'svelte';
  import { isDone, lessonIdOf, markDone, onProgress } from './progress';
  import { richParts } from './rich';

  interface Props {
    /** Unique on the page; the key under which reaching the goal is saved. Lowercase, digits, dashes. */
    id: string;
    /** Whether the target is reached right now. Computed by the lesson from its own state. */
    met: boolean;
    /** The goal, in one sentence. `Backticks` become inline code. */
    label?: string;
    /** The goal as markup. Replaces `label`. */
    children?: Snippet;
    /** How close the learner is right now, from 0 to 1. Draws a thin track. */
    progress?: number;
    /** One line shown once the goal is reached: what the learner should notice. */
    success?: string;
    /** Called once, the moment the goal is reached. */
    onreached?: () => void;
  }

  let { id, met, label, children, progress, success, onreached }: Props = $props();

  let root = $state<HTMLElement | null>(null);
  /** Reached during this visit. */
  let reached = $state(false);
  /** Saved as reached, now or on an earlier visit. */
  let done = $state(false);
  /** `met` has been false at least once since the page loaded. */
  let armed = false;

  const share = $derived(
    met ? 1 : Math.min(1, Math.max(0, Number.isFinite(progress) ? (progress as number) : 0)),
  );

  onMount(() => {
    const lessonId = lessonIdOf(root);
    done = isDone(lessonId, id);
    return onProgress(() => {
      done = isDone(lessonId, id);
    });
  });

  $effect(() => {
    if (!met) {
      armed = true;
      return;
    }
    untrack(() => {
      if (!armed || reached) return;
      reached = true;
      done = true;
      markDone(lessonIdOf(root), id);
      onreached?.();
    });
  });
</script>

<div
  class="goal"
  bind:this={root}
  role="group"
  aria-label="Goal"
  data-exercise={id}
  data-state={reached ? 'reached' : 'open'}
  data-met={met ? '' : undefined}
  data-done={done ? '' : undefined}
>
  <svg class="mark" viewBox="0 0 18 18" width="18" height="18" aria-hidden="true">
    <circle class="ring" cx="9" cy="9" r="7.25" />
    <circle class="ring" cx="9" cy="9" r="3.75" />
    <circle class="dot" cx="9" cy="9" r="1.25" />
    <circle class="disc" cx="9" cy="9" r="8" />
    <path class="tick" d="M5.3 9.3 8 11.9l4.8-5.7" />
  </svg>

  <div class="body">
    <p class="task">
      <span class="kind">Goal</span>
      <span class="text">
        {#if children}
          {@render children()}
        {:else if label}
          {#each richParts(label) as part, i (i)}{#if part.code}<code>
                {part.text}
              </code>{:else}{part.text}{/if}{/each}
        {/if}
      </span>
    </p>
    {#if progress !== undefined}
      <span
        class="track"
        role="progressbar"
        aria-label="How close you are to the goal"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow={Math.round(share * 100)}
        style={`--p: ${share.toFixed(4)}`}
      >
        <span class="fill"></span>
      </span>
    {/if}
    <p class={['success', reached && success && 'has-text']} aria-live="polite">
      {#if reached}<span class="sr-only">{'Goal reached. '}</span>{success ?? ''}{/if}
    </p>
  </div>

  {#if reached || done}
    <span class="state">
      <svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">
        <path d="M2.5 6.4 5 8.8l4.5-5.4" />
      </svg>
      {reached ? 'reached' : 'done'}
    </span>
  {/if}
</div>

<style>
  .goal {
    flex: 1 1 100%;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-3);
    min-width: 0;
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.4;
  }

  /* The mark is drawn in ink: a target while open, a filled disc with a tick once reached. */
  .mark {
    flex: none;
    align-self: flex-start;
    margin-top: 0.1rem;
    color: var(--text);
  }
  .ring {
    fill: none;
    stroke: currentColor;
    stroke-width: 1.5;
  }
  .dot,
  .disc {
    fill: currentColor;
  }
  .tick {
    fill: none;
    stroke: var(--surface-raised);
    stroke-width: 1.9;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .disc,
  .tick {
    opacity: 0;
    transition: opacity var(--t-med) var(--ease);
  }
  [data-state='reached'] .disc,
  [data-state='reached'] .tick {
    opacity: 1;
  }

  .body {
    flex: 1 1 13rem;
    min-width: 0;
  }
  .task,
  .success {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.4;
    text-wrap: pretty;
  }
  .kind {
    margin-right: 0.6em;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .success {
    color: var(--text-2);
  }
  .success.has-text {
    margin-top: var(--sp-2);
  }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
  .goal :global(code) {
    padding: 0.1em 0.35em;
    border-radius: var(--r-chip);
    background: var(--surface);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 0.86em;
  }

  /* A thin track under the sentence: how close the controls are right now. */
  .track {
    display: block;
    width: min(100%, 12rem);
    height: 4px;
    margin-top: var(--sp-2);
    border-radius: 2px;
    background: color-mix(in oklab, var(--text) 24%, transparent);
    overflow: hidden;
  }
  .fill {
    display: block;
    width: calc(var(--p) * 100%);
    height: 100%;
    border-radius: 2px;
    background: var(--text);
    transition: width var(--t-fast) linear;
  }

  .state {
    flex: none;
    margin-left: auto;
    display: inline-flex;
    align-items: center;
    gap: 0.35em;
    color: var(--text-2);
    white-space: nowrap;
  }
  .state svg {
    flex: none;
  }
  .state path {
    fill: none;
    stroke: currentColor;
    stroke-width: 1.6;
    stroke-linecap: round;
    stroke-linejoin: round;
  }

  @media (prefers-reduced-motion: reduce) {
    .disc,
    .tick,
    .fill {
      transition: none;
    }
  }
  :global(html.is-capture) .disc,
  :global(html.is-capture) .tick,
  :global(html.is-capture) .fill {
    transition: none;
  }
</style>
