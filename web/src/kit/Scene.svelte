<!--
  Scene: a timeline with transport controls. The picture inside is a function
  of the timeline's time and step, so the same scene can be played, paused,
  stepped, scrubbed, driven by the keyboard, and captured frame by frame.

    <Scene duration={12} steps={['Scores', 'Softmax', 'Mix']}>
      {#snippet children(tl)}
        <MyPicture step={tl.step} progress={tl.stepT} />
      {/snippet}
      {#snippet caption(tl)}
        <Step at={0}>Each token scores every other token.</Step>
        <Step at={1}>Softmax turns scores into weights.</Step>
      {/snippet}
    </Scene>

  Keyboard (when the scene has focus): Space play/pause, ←/→ step, Home/End.
  Inside a Piece, the scene registers itself for capture under the piece's id.
-->
<script lang="ts">
  import { onMount, tick, type Snippet } from 'svelte';
  import { Timeline, prefersReducedMotion } from './timeline.svelte';
  import { getPieceContext, setSceneContext } from './context';
  import { fmt } from '@core/format';

  interface Props {
    /** Length in seconds. Ignored when `timeline` is given. */
    duration?: number;
    /** Number of steps, or their labels. Ignored when `timeline` is given. */
    steps?: number | readonly string[];
    loop?: boolean;
    /** Bring your own Timeline to control the scene from outside. */
    timeline?: Timeline;
    /** Start playing when the scene scrolls into view (never with reduced motion). */
    autoplay?: boolean;
    /** False while data is still loading: capture waits for it. */
    ready?: boolean;
    /** Hide the transport bar (for scenes driven from outside, e.g. by Scrolly). */
    transport?: boolean;
    /** Offer 0.5× / 1× / 2× speeds. */
    speeds?: boolean;
    children: Snippet<[Timeline]>;
    /** Text under the stage; usually a few <Step> blocks. */
    caption?: Snippet<[Timeline]>;
    /** Replaces the "3/8 Label" position text at the right of the transport. */
    position?: Snippet<[Timeline]>;
  }

  let {
    duration = 8,
    steps,
    loop = false,
    timeline,
    autoplay = false,
    ready = true,
    transport = true,
    speeds = false,
    children,
    caption,
    position,
  }: Props = $props();

  // svelte-ignore state_referenced_locally
  const tl = timeline ?? new Timeline({ duration, steps, loop });
  setSceneContext(tl);

  const piece = getPieceContext();
  let root: HTMLDivElement | undefined = $state();
  const stepped = $derived(tl.stepCount > 1);
  const RATES = [0.5, 1, 2];

  onMount(() => {
    const unregister = piece?.register({
      duration: tl.duration,
      async seek(t: number) {
        tl.pause();
        tl.seek(t);
        await tick();
      },
      get ready() {
        return ready;
      },
    });

    let observer: IntersectionObserver | undefined;
    if (autoplay && !prefersReducedMotion() && !piece?.capturing && root) {
      let started = false;
      observer = new IntersectionObserver(
        ([entry]) => {
          if (entry.isIntersecting && !started) {
            started = true;
            tl.play();
          } else if (!entry.isIntersecting && tl.playing) {
            tl.pause();
          }
        },
        { threshold: 0.6 },
      );
      observer.observe(root);
    }

    return () => {
      unregister?.();
      observer?.disconnect();
      tl.destroy();
    };
  });

  function onkeydown(event: KeyboardEvent) {
    const target = event.target as HTMLElement;
    // Leave keys alone inside controls that use them (sliders, text inputs).
    if (target.closest('input, textarea, select, [contenteditable="true"]')) return;
    const fine = tl.duration / 40;
    switch (event.key) {
      case ' ':
      case 'k':
        if (target.closest('button')) return;
        tl.toggle();
        break;
      case 'ArrowRight':
        if (stepped) tl.next(event.shiftKey);
        else tl.seek(tl.t + fine);
        break;
      case 'ArrowLeft':
        if (stepped) tl.prev();
        else tl.seek(tl.t - fine);
        break;
      case 'Home':
        tl.reset();
        break;
      case 'End':
        tl.pause();
        tl.seek(tl.duration);
        break;
      default:
        return;
    }
    event.preventDefault();
  }

  function onscrub(event: Event) {
    tl.pause();
    tl.seek(Number((event.currentTarget as HTMLInputElement).value));
  }

  function cycleRate() {
    tl.rate = RATES[(RATES.indexOf(tl.rate) + 1) % RATES.length];
  }
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div
  class="scene"
  bind:this={root}
  role="group"
  aria-label="Animated scene"
  tabindex="0"
  {onkeydown}
>
  <div class="stage">
    {@render children(tl)}
  </div>

  {#if caption}
    <div class="caption" aria-live="polite">
      {@render caption(tl)}
    </div>
  {/if}

  {#if transport}
    <div class="transport">
      <button
        type="button"
        class="btn play"
        onclick={() => tl.toggle()}
        aria-label={tl.playing ? 'Pause' : tl.atEnd ? 'Play again' : 'Play'}
      >
        {#if tl.playing}
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
            <path d="M4 3h3v10H4zM9 3h3v10H9z" fill="currentColor" />
          </svg>
        {:else if tl.atEnd}
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
            <path
              d="M2.5 8a5.5 5.5 0 1 0 1.7-4M2.5 2.5V5H5"
              fill="none"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        {:else}
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
            <path d="M4.5 2.5v11l9-5.5z" fill="currentColor" />
          </svg>
        {/if}
      </button>

      {#if stepped}
        <button
          type="button"
          class="btn"
          onclick={() => tl.t > 0 && tl.prev()}
          aria-disabled={tl.t <= 0}
          aria-label="Previous step"
        >
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
            <path
              d="M11 3 5.5 8l5.5 5M4 3v10"
              fill="none"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </button>
        <button
          type="button"
          class="btn"
          onclick={() => !tl.atEnd && tl.next()}
          aria-disabled={tl.atEnd}
          aria-label="Next step"
        >
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
            <path
              d="M5 3l5.5 5L5 13M12 3v10"
              fill="none"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </button>
      {/if}

      <div class="scrub" style:--p={tl.progress}>
        {#if stepped && tl.stepCount <= 16}
          <div class="ticks" aria-hidden="true">
            {#each { length: tl.stepCount - 1 } as _, i (i)}
              <span style:left={`${((i + 1) / tl.stepCount) * 100}%`}></span>
            {/each}
          </div>
        {/if}
        <input
          type="range"
          min="0"
          max={tl.duration}
          step="any"
          value={tl.t}
          oninput={onscrub}
          aria-label="Scrub through the scene"
          aria-valuetext={stepped
            ? `Step ${tl.step + 1} of ${tl.stepCount}${tl.stepLabel ? `: ${tl.stepLabel}` : ''}`
            : `${fmt(tl.t, 1)} of ${fmt(tl.duration, 1)} seconds`}
        />
      </div>

      <span class="where">
        {#if position}
          {@render position(tl)}
        {:else if stepped}
          <span class="where-n">{tl.step + 1}/{tl.stepCount}</span>
          {#if tl.stepLabel}<span class="where-label">{tl.stepLabel}</span>{/if}
        {:else}
          {fmt(tl.t, 1)}s
        {/if}
      </span>

      {#if speeds}
        <button
          type="button"
          class="btn rate"
          onclick={cycleRate}
          aria-label={`Speed ${tl.rate}×. Change speed`}
        >
          {tl.rate}×
        </button>
      {/if}
    </div>
  {/if}
</div>

<style>
  .scene {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    min-width: 0;
    border-radius: var(--r-ctl);
  }
  .scene:focus-visible {
    outline: var(--focus);
    outline-offset: 6px;
  }
  .stage {
    min-width: 0;
  }
  .caption {
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text);
    min-height: 2.9em;
    max-width: 46rem;
  }
  .transport {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .btn {
    flex: none;
    display: inline-grid;
    place-items: center;
    min-width: 2rem;
    height: 2rem;
    padding: 0 var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font: inherit;
    cursor: pointer;
    transition: background var(--t-fast) var(--ease);
  }
  .btn:hover:not([aria-disabled='true']) {
    background: color-mix(in oklab, var(--text) 16%, var(--surface-raised));
  }
  /* Not `disabled`: a button that turns off under the focus would drop it, and the arrow keys. */
  .btn[aria-disabled='true'] {
    opacity: 0.4;
    cursor: default;
  }
  .btn.play {
    background: var(--text);
    color: var(--surface);
    border-color: var(--text);
    min-width: 2.5rem;
  }
  .btn.play:hover {
    background: color-mix(in oklab, var(--text) 85%, var(--surface));
  }
  .scrub {
    position: relative;
    flex: 1 1 auto;
    min-width: 3rem;
    height: 2rem;
    display: flex;
    align-items: center;
  }
  .scrub::before,
  .scrub::after {
    content: '';
    position: absolute;
    left: 0;
    height: 4px;
    border-radius: 2px;
    pointer-events: none;
  }
  .scrub::before {
    right: 0;
    background: var(--line);
  }
  .scrub::after {
    width: calc(var(--p) * 100%);
    background: var(--text);
  }
  .ticks span {
    position: absolute;
    top: 50%;
    width: 2px;
    height: 10px;
    margin: -5px 0 0 -1px;
    background: var(--surface);
    z-index: 1;
    pointer-events: none;
  }
  .scrub input {
    position: relative;
    z-index: 2;
    width: 100%;
    height: 2rem;
    margin: 0;
    appearance: none;
    background: transparent;
    cursor: pointer;
  }
  .scrub input::-webkit-slider-runnable-track {
    height: 4px;
    background: transparent;
  }
  .scrub input::-moz-range-track {
    height: 4px;
    background: transparent;
  }
  .scrub input::-webkit-slider-thumb {
    appearance: none;
    width: 6px;
    height: 18px;
    margin-top: -7px;
    border-radius: 2px;
    background: var(--text);
    border: 0;
  }
  .scrub input::-moz-range-thumb {
    width: 6px;
    height: 18px;
    border-radius: 2px;
    background: var(--text);
    border: 0;
  }
  .where {
    flex: none;
    display: inline-flex;
    gap: 0.7em;
    min-width: 2.6rem;
    justify-content: flex-end;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .where-label {
    color: var(--text);
  }
  .rate {
    min-width: 2.6rem;
  }
  /* In a film the transport would only be noise: the picture and its caption stay. */
  :global(.instrument.is-capture) .transport {
    display: none;
  }
  :global(.instrument.is-capture) .caption {
    font-size: 1.25rem;
    min-height: 3.2em;
  }
  @media (max-width: 34rem) {
    .where-label {
      display: none;
    }
  }
  /* On a phone one row leaves the scrubber about 80px. It gets a row of its own,
     above the buttons, and the position moves to the right end of the button row. */
  @media (max-width: 30rem) {
    .transport {
      flex-wrap: wrap;
    }
    .scrub {
      order: -1;
      flex: 1 0 100%;
    }
    .where {
      margin-left: auto;
    }
  }
</style>
