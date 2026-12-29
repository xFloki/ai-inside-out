<!--
  Piece: the instrument frame every interactive piece sits in.

  A dark framed panel with a title strip, a "try this" prompt, the screen,
  an optional control strip, and a footer with the data badge, the link to the
  code behind the numbers, and reset.

    <Piece id="gradient-descent" title="Gradient descent" data="real"
           prompt="Raise the learning rate until the ball flies out."
           source="lessons/m01_learning_from_data/l01_linear_regression/gradient_descent.py"
           onreset={reset}>
      ...the screen...
      {#snippet controls()} <Slider ... /> {/snippet}
    </Piece>
-->
<script lang="ts">
  import { onMount, type Snippet } from 'svelte';
  import { captureTarget, registerPiece, type CaptureApi } from './capture';
  import { setPieceContext } from './context';
  import { repoUrl } from '@core/paths';

  const BADGE = {
    real: 'real data',
    scripted: 'scripted model',
    illustrative: 'illustrative',
  };

  interface Props {
    /** Unique on the page, kebab-case. Used for the anchor and for capture. */
    id: string;
    title: string;
    /** One line that tells the learner what to try first. */
    prompt?: string;
    /**
     * "real": numbers come from code in the repo. "scripted": the code really ran, but a hand-written
     * stand-in plays the language model, so nothing here measures a model. "illustrative": hand-made
     * for clarity.
     */
    data: 'real' | 'scripted' | 'illustrative';
    /** Repo path of the code that produced what is shown, e.g. "lessons/m01_x/l01_y/export.py". */
    source?: string;
    /** Shows a reset button and is called when it is pressed. */
    onreset?: () => void;
    /** "wide" breaks out of the reading column (up to 1100px); "text" stays in it. */
    width?: 'wide' | 'text';
    /** Draw the fine grid behind the screen. */
    grid?: boolean;
    /** Remove the screen's padding (for canvases that go edge to edge). */
    flush?: boolean;
    /** The screen. */
    children: Snippet;
    /** Controls strip under the screen. */
    controls?: Snippet;
    /** Numeric readouts shown in a strip between screen and controls. */
    readout?: Snippet;
  }

  let {
    id,
    title,
    prompt,
    data,
    source,
    onreset,
    width = 'wide',
    grid = true,
    flush = false,
    children,
    controls,
    readout,
  }: Props = $props();

  let capturing = $state(false);
  let hydrated = $state(false);

  setPieceContext({
    get id() {
      return id;
    },
    get capturing() {
      return capturing;
    },
    register(api: CaptureApi) {
      return registerPiece(id, api);
    },
  });

  onMount(() => {
    capturing = captureTarget() === id;
    hydrated = true;
  });
</script>

<figure
  class="instrument"
  class:is-text={width === 'text'}
  class:is-capture={capturing}
  id={`piece-${id}`}
  data-piece={id}
  data-hydrated={hydrated}
  aria-label={title}
>
  <header class="head">
    <h3 class="title">{title}</h3>
    <span class="badge" class:is-real={data === 'real'} class:is-scripted={data === 'scripted'}>
      <span class="lamp" aria-hidden="true"></span>
      {BADGE[data]}
    </span>
  </header>

  {#if prompt}
    <p class="prompt"><span class="prompt-label">Try this</span>{prompt}</p>
  {/if}

  <div class="screen" class:has-grid={grid} class:is-flush={flush}>
    {@render children()}
  </div>

  {#if readout}
    <div class="readout">{@render readout()}</div>
  {/if}

  {#if controls}
    <div class="controls">{@render controls()}</div>
  {/if}

  {#if source || onreset}
    <footer class="foot">
      {#if source}
        <a class="source" href={repoUrl(source)} title="The code that produced what you see">
          <svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true">
            <path
              d="M5.5 4 1.5 8l4 4M10.5 4l4 4-4 4"
              fill="none"
              stroke="currentColor"
              stroke-width="1.5"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
          <span>{source.split('/').slice(-1)[0]}</span>
        </a>
      {:else}
        <span></span>
      {/if}
      {#if onreset}
        <button type="button" class="reset" onclick={onreset}>
          <svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true">
            <path
              d="M2.5 8a5.5 5.5 0 1 0 1.7-4M2.5 2.5V5H5"
              fill="none"
              stroke="currentColor"
              stroke-width="1.5"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
          Reset
        </button>
      {/if}
    </footer>
  {/if}
</figure>

<style>
  .instrument {
    margin: var(--sp-6) auto;
    max-width: var(--w-piece);
    background: var(--inst-panel);
    color: var(--text);
    border: 1px solid var(--inst-edge);
    border-radius: var(--r-inst);
    box-shadow: var(--inst-shadow);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.45;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    /* An instrument never inherits the page's reading measure. */
    text-wrap: initial;
  }
  .instrument.is-text {
    max-width: var(--w-text);
  }

  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
    padding: var(--sp-3) var(--sp-4);
    border-bottom: 1px solid var(--inst-edge);
  }
  .title {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    letter-spacing: 0;
    line-height: 1.3;
    color: var(--text);
    font-variation-settings: normal;
  }
  .badge {
    flex: none;
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
    font-size: var(--fs-00);
    color: var(--text-2);
    white-space: nowrap;
  }
  .lamp {
    width: 0.5rem;
    height: 0.5rem;
    border-radius: 50%;
    border: 1.5px solid var(--text-3);
  }
  .is-scripted .lamp {
    border-color: var(--text);
    background: linear-gradient(90deg, var(--text) 50%, transparent 50%);
  }
  .is-real .lamp {
    border-color: var(--text);
    background: var(--text);
    box-shadow: 0 0 0 3px color-mix(in oklab, var(--text) 16%, transparent);
  }

  .prompt {
    margin: 0;
    padding: var(--sp-3) var(--sp-4);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text);
    border-bottom: 1px solid var(--inst-edge);
    background: var(--inst-panel);
  }
  .prompt-label {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
    margin-right: 0.8em;
  }

  .screen {
    position: relative;
    background: var(--inst-bg);
    padding: var(--sp-4);
    min-width: 0;
    flex: 1 1 auto;
  }
  .screen.is-flush {
    padding: 0;
  }
  .screen.has-grid {
    background-image:
      linear-gradient(var(--inst-grid) 1px, transparent 1px),
      linear-gradient(90deg, var(--inst-grid) 1px, transparent 1px);
    background-size: 24px 24px;
    background-position: -1px -1px;
  }

  .readout {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-3) var(--sp-6);
    padding: var(--sp-3) var(--sp-4);
    border-top: 1px solid var(--inst-edge);
    background: var(--inst-bg);
  }

  .controls {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    gap: var(--sp-4) var(--sp-5);
    padding: var(--sp-4);
    border-top: 1px solid var(--inst-edge);
  }

  .foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
    padding: var(--sp-2) var(--sp-4);
    border-top: 1px solid var(--inst-edge);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .source {
    display: inline-flex;
    align-items: center;
    gap: 0.5em;
    min-width: 0;
    color: var(--text-2);
    text-decoration: none;
  }
  .source span {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .source:hover {
    color: var(--text);
    text-decoration: underline;
  }
  .reset {
    flex: none;
    display: inline-flex;
    align-items: center;
    gap: 0.5em;
    font: inherit;
    color: var(--text-2);
    background: transparent;
    border: 0;
    padding: var(--sp-1) var(--sp-2);
    margin-right: calc(-1 * var(--sp-2));
    border-radius: var(--r-ctl);
    cursor: pointer;
  }
  .reset:hover {
    color: var(--text);
    background: var(--inst-raised);
  }

  @media (max-width: 30rem) {
    .instrument {
      /* Full-bleed on phones: the bezel would only cost width. */
      margin-inline: calc(-1 * var(--gutter));
      border-radius: 0;
      border-inline: 0;
    }
    .screen {
      padding: var(--sp-3);
    }
  }

  /* Capture: this piece alone, filling the viewport, without chrome that only matters live. */
  .instrument.is-capture {
    position: fixed;
    inset: 0;
    z-index: 1000;
    margin: 0;
    max-width: none;
    border: 0;
    border-radius: 0;
    box-shadow: none;
    font-size: 15px;
  }
  .instrument.is-capture .foot,
  .instrument.is-capture .prompt,
  .instrument.is-capture .controls {
    display: none;
  }
  .instrument.is-capture .screen {
    display: flex;
    flex-direction: column;
    justify-content: center;
    padding: var(--sp-5) var(--sp-6);
  }
  .instrument.is-capture .head {
    padding: var(--sp-4) var(--sp-5);
  }
  .instrument.is-capture .title {
    font-size: 17px;
  }
</style>
