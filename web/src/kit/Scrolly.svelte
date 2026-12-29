<!--
  Scrolly: scrollytelling. A graphic stays pinned while short text steps scroll
  past; the graphic is told which step is being read and how far through it
  the reader is.

    <Scrolly steps={['Text is cut into tokens.', 'Each token becomes a vector.']}>
      {#snippet graphic({ index, progress })}
        <Piece id="tokens-to-vectors" title="…" data="illustrative">
          <MyPicture step={index} t={progress} />
        </Piece>
      {/snippet}
    </Scrolly>

  With richer step content, pass a count and a `step` snippet:

    <Scrolly steps={3} side="left" bind:index>
      {#snippet graphic({ index, progress })} … {/snippet}
      {#snippet step(i)} <h4>{titles[i]}</h4> <p>{texts[i]}</p> {/snippet}
    </Scrolly>

  NOT for direct use in MDX: the graphic is a snippet that must react to the
  step, so a Scrolly always lives inside a lesson-owned Svelte component
  (src/lessons/<id>/MyStory.svelte), which the MDX then mounts with
  `<MyStory client:visible />`.

  Layout. From 52rem up, the graphic and the text sit side by side (`side` says
  where the text goes) and the graphic is pinned in the middle of the screen.
  Below that, the graphic pins under the site header and the steps travel over
  it as small paper cards. The active step is the last one whose top edge has
  passed the trigger line (half-way down a wide screen, four fifths down a
  narrow one); `progress` runs 0 → 1 until the next step takes over. Both come
  from scroll position alone, so they never flicker and need no animation.

  Keep the graphic's height the same in every step, and no taller than about
  half a phone screen, so the cards have room. Set `--scrolly-top` on a parent
  to change the pin offset (default: just under the 3.5rem site header).
-->
<script lang="ts">
  import { onMount, type Snippet } from 'svelte';
  import { clamp } from '@core/math';

  interface Props {
    /** The step texts, or how many steps there are when the `step` snippet renders them. */
    steps: readonly string[] | number;
    /** The pinned graphic. Receives the active step index and the progress (0..1) through it. */
    graphic: Snippet<[{ index: number; progress: number }]>;
    /** Renders the content of step `i` instead of the plain text. */
    step?: Snippet<[number]>;
    /** Which side the text column takes on wide screens. */
    side?: 'left' | 'right';
    /** The active step (from 0). Bindable, to read it outside the graphic. */
    index?: number;
  }

  let { steps, graphic, step, side = 'right', index = $bindable(0) }: Props = $props();

  const count = $derived(typeof steps === 'number' ? steps : steps.length);

  let progress = $state(0);
  /** Becomes true once scroll tracking runs; until then no step is dimmed. */
  let live = $state(false);
  /** Height of the graphic in px, used to centre it and to place the first card. */
  let graphicHeight = $state(0);

  let root = $state<HTMLElement>();
  let graphicEl = $state<HTMLElement>();
  let stepEls = $state<HTMLElement[]>([]);

  onMount(() => {
    if (!root || !graphicEl) return;
    const rootEl = root;
    const pinned = graphicEl;
    let frame = 0;
    let near = true;
    let measuredWidth = 0;

    function update() {
      frame = 0;
      const els = stepEls.filter(Boolean);
      if (els.length === 0) return;
      const style = getComputedStyle(rootEl);
      const trigger =
        window.innerHeight * (Number(style.getPropertyValue('--scrolly-trigger')) || 0.5);

      const tops = els.map((el) => el.getBoundingClientRect().top);
      let active = 0;
      for (let i = 1; i < tops.length; i++) if (tops[i] <= trigger) active = i;

      // A step lasts until the next one reaches the trigger; the last one
      // lasts until the graphic lets go at the end of the block.
      let span: number;
      if (active + 1 < tops.length) {
        span = tops[active + 1] - tops[active];
      } else {
        const pinTop = Number.parseFloat(getComputedStyle(pinned).top) || 0;
        const release = pinTop + pinned.offsetHeight;
        span = rootEl.getBoundingClientRect().bottom - release + trigger - tops[active];
      }
      const travelled = trigger - tops[active];
      const p = span > 1 ? clamp(travelled / span, 0, 1) : travelled >= 0 ? 1 : 0;

      if (active !== index) index = active;
      progress = Math.round(p * 1000) / 1000;
    }

    function schedule() {
      if (near && !frame) frame = requestAnimationFrame(update);
    }

    // The height only ever grows at a given width, so a graphic whose height
    // wobbles between steps cannot push the steps back and forth.
    const sizes = new ResizeObserver(() => {
      const width = rootEl.clientWidth;
      const height = pinned.offsetHeight;
      if (width !== measuredWidth) {
        measuredWidth = width;
        graphicHeight = height;
      } else if (height > graphicHeight) {
        graphicHeight = height;
      }
      schedule();
    });
    sizes.observe(rootEl);
    sizes.observe(pinned);

    // Track scrolling only while the block is on (or close to) the screen.
    const visibility = new IntersectionObserver(
      (entries) => {
        near = entries[entries.length - 1].isIntersecting;
        schedule();
      },
      { rootMargin: '50% 0px 50% 0px' },
    );
    visibility.observe(rootEl);

    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule, { passive: true });
    update();
    live = true;

    return () => {
      if (frame) cancelAnimationFrame(frame);
      sizes.disconnect();
      visibility.disconnect();
      window.removeEventListener('scroll', schedule);
      window.removeEventListener('resize', schedule);
    };
  });
</script>

<div
  class="scrolly"
  class:is-left={side === 'left'}
  class:is-live={live}
  bind:this={root}
  style:--gh={graphicHeight > 0 ? `${graphicHeight}px` : undefined}
  data-step={index}
>
  <div class="graphic" bind:this={graphicEl}>
    {@render graphic({ index, progress })}
  </div>

  <div class="steps">
    {#each { length: count } as _, i (i)}
      <div
        class="step"
        class:is-active={i === index}
        aria-current={live && i === index ? 'step' : undefined}
        bind:this={stepEls[i]}
      >
        <div class="card">
          <div class="content">
            {#if step}
              {@render step(i)}
            {:else if typeof steps !== 'number'}
              <p>{steps[i]}</p>
            {/if}
          </div>
        </div>
      </div>
    {/each}
  </div>
</div>

<style>
  /* Narrow screens first: the graphic pins to the top and the steps, stacked
     in the same grid cell, travel over it as paper cards. */
  .scrolly {
    --scrolly-trigger: 0.8;
    position: relative;
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    max-width: var(--w-piece);
    margin: var(--sp-7) auto;
  }
  .graphic {
    grid-area: 1 / 1;
    align-self: start;
    position: sticky;
    top: var(--scrolly-top, calc(3.5rem + var(--sp-2)));
    min-width: 0;
  }
  /* The frame brings its own margins for prose; inside a scrolly it has none. */
  .graphic > :global(.instrument) {
    margin-block: 0;
  }
  .steps {
    grid-area: 1 / 1;
    position: relative;
    z-index: 1;
    min-width: 0;
    /* The column covers the graphic: let the pointer through, except on cards. */
    pointer-events: none;
    padding-top: min(var(--gh, 60svh) + var(--sp-4), 80svh);
    /* Room for the last card to travel off, leaving the final picture clear. */
    padding-bottom: 50svh;
  }
  .step {
    display: flex;
    justify-content: center;
    margin: 0 0 75svh;
  }
  .step:last-child {
    margin-bottom: 0;
  }
  .card {
    pointer-events: auto;
    width: min(100%, 26rem);
    padding: var(--sp-3) var(--sp-4);
    background: var(--surface-raised);
    color: var(--text);
    border: 1px solid var(--line-strong);
    border-left-width: 3px;
    border-radius: var(--r-page);
    font-family: var(--font-body);
    font-size: 1rem;
    line-height: 1.5;
  }
  .content {
    transition: opacity var(--t-med) var(--ease);
  }
  .content > :global(* + *) {
    margin-top: var(--sp-2);
  }
  .content :global(p) {
    margin: 0;
    max-width: none;
  }
  .is-live .step:not(.is-active) .content {
    opacity: 0.45;
  }
  .is-live .step:not(.is-active) .card {
    border-color: var(--line);
  }

  /* Wide screens: graphic and text side by side, the graphic pinned mid-screen. */
  @media (min-width: 52rem) {
    .scrolly {
      --scrolly-trigger: 0.5;
      grid-template-columns: minmax(0, 1fr) minmax(15rem, 20rem);
      column-gap: var(--sp-7);
    }
    .scrolly.is-left {
      grid-template-columns: minmax(15rem, 20rem) minmax(0, 1fr);
    }
    .graphic {
      grid-area: 1 / 1;
      top: max(var(--scrolly-top, calc(3.5rem + var(--sp-4))), (100svh - var(--gh, 100svh)) / 2);
    }
    .steps {
      grid-area: 1 / 2;
      pointer-events: auto;
      /* The last step lasts about as long as the others before the graphic lets go. */
      padding-block: 12svh calc(45svh + var(--gh, 40svh) / 2);
    }
    .is-left .graphic {
      grid-area: 1 / 2;
    }
    .is-left .steps {
      grid-area: 1 / 1;
    }
    .step {
      justify-content: flex-start;
      margin-bottom: 55svh;
    }
    .card {
      width: 100%;
      padding: var(--sp-1) 0 var(--sp-1) var(--sp-4);
      background: none;
      border: 0;
      border-left: 2px solid var(--line-strong);
      border-radius: 0;
      font-size: 1.0625rem;
      line-height: 1.55;
    }
    .is-live .step:not(.is-active) .content {
      opacity: 0.38;
    }
  }

  :global(html.is-capture) .content {
    transition: none;
  }
</style>
