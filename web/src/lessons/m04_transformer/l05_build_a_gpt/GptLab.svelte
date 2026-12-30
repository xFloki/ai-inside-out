<!--
  GPT, opened up: the trained character model running in the page, with everything it
  computes on show. The text, the attention of any head, the residual stream after
  every write, the prediction forming layer by layer, and a dial through training.

  All state is a pure function of (checkpoint, prompt, seed, temperature, number of
  characters): the n-th character always uses the same random number, so the piece can
  be scrubbed, stepped and captured frame by frame.
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { Button, Piece, Segmented, Slider, Timeline, captureTarget, registerPiece } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import {
    GPT,
    generateTo,
    loadWeights,
    pick,
    probsFromLogits,
    showChar,
    uniformAt,
  } from '@lessons/m04_transformer/_shared/gpt';
  import ContextText from './ContextText.svelte';
  import LayerTable from './LayerTable.svelte';
  import NextBars from './NextBars.svelte';
  import TrainingDial from './TrainingDial.svelte';
  import { computeView } from './lab';
  import { LESSON, type ModelInfo } from './types';

  const ID = 'gpt-lab';
  const DEFAULT_PROMPT = 'ROMEO:\n';
  const DEFAULTS = { seed: 1, temperature: 0.8 };
  const CAPTURE_SECONDS = 8;
  const filming = captureTarget() === ID;
  // Writing is a timeline with one step per character, so it plays, pauses and steps like any scene.
  const SECONDS_PER_CHAR = 0.07;
  const MAX_CHARS = 256;
  const writing = new Timeline({ duration: MAX_CHARS * SECONDS_PER_CHAR, steps: MAX_CHARS });

  let info = $state<ModelInfo | null>(null);
  let failure = $state<string | null>(null);
  const engines = new Map<number, GPT>(); // checkpoint index -> model, filled as weights arrive
  let wanted = $state(-1); // the checkpoint the dial points at
  let shown = $state(-1); // the checkpoint on screen (lags behind `wanted` while weights load)

  let prompt = $state(DEFAULT_PROMPT);
  const n = $derived(writing.step); // characters to generate after the prompt
  let seed = $state(DEFAULTS.seed);
  let temperature = $state(DEFAULTS.temperature);
  let pinned = $state<number | null>(null); // inspected position; null follows the last character
  let layer = $state(0);
  let head = $state(0);
  let mode = $state<'attention' | 'confidence'>('attention');

  async function ensure(index: number): Promise<void> {
    if (!info || engines.has(index)) return;
    const weights = await loadWeights(LESSON, info.checkpoints[index].name);
    engines.set(index, new GPT(info.config, info.vocab, weights));
  }

  async function setCheckpoint(index: number): Promise<void> {
    wanted = index;
    try {
      await ensure(index);
      if (wanted === index) shown = index;
    } catch (error) {
      failure = String(error);
    }
  }

  const view = $derived.by(() => {
    const gpt = engines.get(shown);
    if (!info || !gpt) return null;
    const promptIds = gpt.encode(prompt);
    if (promptIds.length === 0) return null;
    generateTo(gpt, promptIds, n, (logits, i) =>
      pick(probsFromLogits(logits, temperature), uniformAt(seed, i)),
    );
    const last = gpt.length - 1;
    const sel = pinned === null ? last : Math.min(pinned, last);
    // The film has room for 4 candidates; the page shows 8.
    return computeView(gpt, Math.min(promptIds.length, gpt.length), sel, filming ? 4 : 8);
  });

  const weights = $derived(view?.stops[1 + 2 * layer].heads?.[head] ?? new Float32Array(0));
  const readSoFar = $derived(
    view
      ? view.chars
          .slice(Math.max(0, view.sel - 9), view.sel + 1)
          .map((c) => showChar(c.ch))
          .join('')
      : '',
  );
  const unknown = $derived(
    info ? [...new Set([...prompt].filter((ch) => !info!.vocab.includes(ch)))] : [],
  );

  const maxWeight = $derived(weights.reduce((m, w) => Math.max(m, w), 0));

  // The context window is the end of the line: stop writing when it is full.
  $effect(() => {
    if (view?.isFull && writing.playing) writing.pause();
  });

  function step() {
    if (!view?.isFull) writing.goToStep(n + 1);
  }

  /** Write or pause. A full context starts again from the prompt. */
  function write() {
    if (view?.isFull) clear();
    writing.toggle();
  }

  function clear() {
    writing.reset();
    pinned = null;
  }

  /** Clear disables its own button, so the keyboard focus moves to Write, the first in the row. */
  async function clearFromButton(event: MouseEvent) {
    const row = (event.currentTarget as HTMLElement).closest('.buttons');
    clear();
    await tick();
    row?.querySelector('button')?.focus();
  }

  function reset() {
    clear();
    prompt = DEFAULT_PROMPT;
    seed = DEFAULTS.seed;
    temperature = DEFAULTS.temperature;
    layer = 0;
    head = 0;
    mode = 'attention';
    if (info) void setCheckpoint(info.checkpoints.length - 1);
  }

  function editPrompt(event: Event) {
    prompt = (event.currentTarget as HTMLTextAreaElement).value;
    clear();
  }

  onMount(() => {
    const ready = (async () => {
      info = await loadData<ModelInfo>(LESSON, 'model');
      const final = info.checkpoints.length - 1;
      if (filming) await Promise.all(info.checkpoints.map((_, i) => ensure(i)));
      await setCheckpoint(final);
      return true;
    })().catch((error) => {
      failure = String(error);
      return false;
    });

    // A scripted run for the capture script: sweep through training, then write.
    const unregister = registerPiece(ID, {
      duration: CAPTURE_SECONDS,
      ready,
      async seek(t: number) {
        if (!info) return;
        const count = info.checkpoints.length;
        const sweep = 3.2;
        pinned = null;
        if (t < sweep) {
          wanted = shown = Math.min(count - 1, Math.floor((t / sweep) * count));
          writing.goToStep(64);
          mode = 'confidence';
          layer = 0;
          head = 0;
        } else {
          const u = (t - sweep) / (CAPTURE_SECONDS - sweep);
          wanted = shown = count - 1;
          writing.goToStep(Math.round(u * 96));
          mode = 'attention';
          layer = Math.min(info.config.n_layer - 1, Math.floor(u * info.config.n_layer));
          head = layer % info.config.n_head;
        }
        await tick();
      },
    });
    return () => {
      unregister();
      writing.destroy();
    };
  });
</script>

{#snippet promptBox()}
  <label class="prompt-box">
    <span>Prompt</span>
    <textarea rows="2" maxlength="60" spellcheck="false" value={prompt} oninput={editPrompt}
    ></textarea>
    {#if unknown.length > 0}
      <span class="warn">not in the model's 65 characters, skipped: {unknown.join(' ')}</span>
    {/if}
  </label>
{/snippet}

{#snippet temperatureSlider()}
  <Slider
    label="Temperature"
    bind:value={temperature}
    min={0}
    max={1.5}
    step={0.1}
    format={(v) => (v === 0 ? '0 (always the top one)' : fmt(v, 1))}
  />
{/snippet}

{#snippet buttons()}
  <div class="buttons">
    <Button onclick={write} disabled={!view}>
      {writing.playing ? 'Pause' : 'Write'}
    </Button>
    <Button variant="quiet" onclick={step} disabled={!view || view.isFull}>+1 character</Button>
    <Button variant="quiet" onclick={clearFromButton} disabled={n === 0}>Clear</Button>
    <Button
      variant="quiet"
      onclick={() => {
        seed += 1;
      }}
    >
      New dice
    </Button>
  </div>
{/snippet}

<Piece
  id={ID}
  title="GPT, opened up"
  data="real"
  prompt="Press Write and click any character to see what the model computed there. Then drag `Training` back to step 0."
  source="lessons/m04_transformer/l05_build_a_gpt/inference.py"
  onreset={reset}
>
  {#if failure}
    <p class="status">Could not load the model: {failure}</p>
  {:else if !info || !view}
    <p class="status">
      {#if info && prompt.length > 0 && shown >= 0}
        Type a prompt using letters and punctuation the model knows.
      {:else}
        Loading the model (0.8 MB)…
      {/if}
    </p>
  {:else}
    <div class="lab">
      <section class="left">
        <TrainingDial {info} index={wanted} loading={wanted !== shown} onchange={setCheckpoint} />

        <div class="panel">
          <div class="panel-head">
            <span>
              Context <span class="dim">
                {view.chars.length} of {info.config.block_size} characters
              </span>
            </span>
            <Segmented
              label="Bars behind the characters show"
              hideLabel
              bind:value={mode}
              options={[
                { value: 'attention', label: 'Attention' },
                { value: 'confidence', label: 'Confidence' },
              ]}
            />
          </div>
          <ContextText
            chars={view.chars}
            sel={view.sel}
            {mode}
            {weights}
            onselect={(t) => (pinned = t)}
          />
          <p class="legend">
            {#if mode === 'attention'}
              <span class="swatch is-attention"></span>
              where block {layer + 1}, head {head + 1} looks from the outlined character. The tallest
              bar is {fmtPct(maxWeight, 0)} of its attention.
              {#if view.isFull}The context is full: this model cannot see further back than {info
                  .config.block_size}
                characters.{/if}
            {:else}
              <span class="swatch is-prob"></span>
              how likely the model found each character just before writing it.
            {/if}
          </p>
          <div class="under-text">{@render buttons()}</div>
          <!-- On a narrow screen the controls strip is far below, so its knobs sit here too. -->
          <div class="narrow-only">{@render temperatureSlider()}{@render promptBox()}</div>
        </div>

        <div class="panel">
          <div class="panel-head">
            <span>
              Next character
              <span class="dim">after “{readSoFar}”</span>
            </span>
            {#if pinned !== null}
              <button type="button" class="link" onclick={() => (pinned = null)}>
                follow the end
              </button>
            {/if}
          </div>
          <NextBars items={view.next} actual={view.actualNext} />
        </div>
      </section>

      <section class="right">
        <div class="panel-head">
          <span>
            Inside the model <span class="dim">
              at character {view.sel + 1}, “{showChar(view.chars[view.sel].ch)}”
            </span>
          </span>
        </div>
        <LayerTable
          stops={view.stops}
          residualScale={view.residualScale}
          writtenMax={view.writtenMax}
          {layer}
          {head}
          onpick={(l, h) => {
            layer = l;
            head = h;
            mode = 'attention';
          }}
        />
      </section>
    </div>
  {/if}

  {#snippet controls()}
    <div class="wide-only knob">{@render temperatureSlider()}</div>
    <div class="wide-only prompt-slot">{@render promptBox()}</div>
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) var(--sp-4);
    text-align: center;
    color: var(--text-2);
  }
  .lab {
    display: grid;
    grid-template-columns: minmax(0, 5fr) minmax(0, 6fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .left,
  .right {
    display: grid;
    gap: var(--sp-4);
    min-width: 0;
  }
  .panel {
    display: grid;
    gap: var(--sp-2);
    min-width: 0;
  }
  .panel-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--sp-3);
    flex-wrap: wrap;
    color: var(--text);
    font-weight: 600;
    min-height: 1.75rem;
  }
  .dim {
    color: var(--text-3);
    font-weight: 400;
    margin-left: 0.5em;
  }
  .legend {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-2);
    line-height: 1.4;
  }
  .swatch {
    display: inline-block;
    width: 0.7em;
    height: 0.7em;
    border-radius: 2px;
    margin-right: 0.4em;
    background: var(--c-prob);
  }
  .swatch.is-attention {
    background: var(--c-attention);
  }
  .link {
    font: inherit;
    font-weight: 400;
    color: var(--text-2);
    background: none;
    border: 0;
    padding: 0;
    text-decoration: underline;
    cursor: pointer;
  }
  .link:hover {
    color: var(--text);
  }
  .narrow-only {
    display: none;
  }
  :global(html.is-capture) .under-text {
    display: none;
  }
  .knob,
  .prompt-slot {
    flex: 1 1 14rem;
  }
  .buttons {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
  }
  .prompt-box {
    display: grid;
    gap: var(--sp-1);
    flex: 1 1 14rem;
    min-width: min(100%, 12rem);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  textarea {
    font: inherit;
    color: var(--c-token);
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    padding: var(--sp-1) var(--sp-2);
    resize: none;
    line-height: 1.4;
  }
  textarea:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .warn {
    font-size: var(--fs-00);
    color: var(--c-grad);
  }
  @media (max-width: 56rem) {
    .narrow-only {
      display: grid;
      gap: var(--sp-3);
    }
    .wide-only {
      display: none;
    }
    .lab {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
