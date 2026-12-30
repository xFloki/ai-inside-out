<!--
  Sampling playground: the trained character GPT proposes, the sliders dispose.
  The bars show the next-character distribution before and after the settings, the
  wheel shows the random draw, and the text is what those choices add up to.

  The n-th character always uses the same random number (for a given dice setting),
  so changing a slider replays the same dice through a different distribution.
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { Button, Piece, Readout, Segmented, Slider, Timeline, registerPiece } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import {
    GPT,
    generateTo,
    loadWeights,
    pick,
    showChar,
    uniformAt,
  } from '@lessons/m04_transformer/_shared/gpt';
  import DistributionBars from './DistributionBars.svelte';
  import {
    DEFAULT_SAMPLING,
    entropyBits,
    nextTokenProbs,
    samplingStages,
    type SamplingConfig,
  } from './sampling';
  import { LESSON, PRESETS, type ModelInfo } from './types';

  const ID = 'sampling-lab';
  const DEFAULT_PROMPT = 'ROMEO:\n';
  const CAPTURE_SECONDS = 8;
  // Writing is a timeline with one step per character, so it plays, pauses and steps like any scene.
  const SECONDS_PER_CHAR = 0.07;
  const MAX_CHARS = 256;
  const writing = new Timeline({ duration: MAX_CHARS * SECONDS_PER_CHAR, steps: MAX_CHARS });

  let info = $state<ModelInfo | null>(null);
  let gpt = $state.raw<GPT | null>(null);
  let failure = $state<string | null>(null);

  let prompt = $state(DEFAULT_PROMPT);
  const n = $derived(writing.step);
  let seed = $state(1);
  let temperature = $state(DEFAULT_SAMPLING.temperature);
  let topK = $state(DEFAULT_SAMPLING.top_k);
  let topP = $state(DEFAULT_SAMPLING.top_p);
  let penalty = $state(DEFAULT_SAMPLING.repetition_penalty);

  const config = $derived<SamplingConfig>({
    temperature,
    top_k: topK,
    top_p: topP,
    repetition_penalty: penalty,
    penalty_window: DEFAULT_SAMPLING.penalty_window,
  });
  const preset = $derived(
    PRESETS.find(
      (p) =>
        p.config.temperature === temperature &&
        p.config.top_k === topK &&
        p.config.top_p === topP &&
        p.config.repetition_penalty === penalty,
    )?.name ?? '',
  );

  const settingsText = $derived(
    [
      `temperature ${fmt(temperature, 1)}`,
      `top-k ${topK === 0 ? 'off' : topK}`,
      `top-p ${topP >= 1 ? 'off' : fmt(topP, 2)}`,
      `penalty ${penalty === 1 ? 'off' : fmt(penalty, 1)}`,
    ].join(' · '),
  );

  const view = $derived.by(() => {
    if (!gpt) return null;
    const promptIds = gpt.encode(prompt);
    if (promptIds.length === 0) return null;
    const settings = config;
    const made = generateTo(gpt, promptIds, n, (logits, i, context) =>
      pick(nextTokenProbs(logits, context, settings), uniformAt(seed, i)),
    );
    const promptLength = Math.min(promptIds.length, gpt.length);
    const stages = samplingStages(gpt.logits(), gpt.tokens, settings);
    const u = uniformAt(seed, made);
    let kept = 0;
    for (let i = 0; i < stages.final.length; i++) if (stages.final[i] > 0) kept++;
    return {
      promptText: gpt.decode(gpt.tokens.slice(0, promptLength)),
      generated: gpt.decode(gpt.tokens.slice(promptLength)),
      stages,
      u,
      chosen: pick(stages.final, u),
      kept,
      entropy: entropyBits(stages.final),
      modelEntropy: entropyBits(stages.model),
      isFull: gpt.isFull,
      length: gpt.length,
    };
  });

  // The context window is the end of the line: stop writing when it is full.
  $effect(() => {
    if (view?.isFull && writing.playing) writing.pause();
  });

  function apply(settings: SamplingConfig) {
    temperature = settings.temperature;
    topK = settings.top_k;
    topP = settings.top_p;
    penalty = settings.repetition_penalty;
  }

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
    seed = 1;
    apply(DEFAULT_SAMPLING);
  }

  function editPrompt(event: Event) {
    prompt = (event.currentTarget as HTMLTextAreaElement).value;
    clear();
  }

  onMount(() => {
    const ready = (async () => {
      info = await loadData<ModelInfo>(LESSON, 'model');
      gpt = new GPT(info.config, info.vocab, await loadWeights(LESSON, 'weights'));
      return true;
    })().catch((error) => {
      failure = String(error);
      return false;
    });

    // A scripted run for the capture script: turn the temperature, tighten top-p, then write.
    const unregister = registerPiece(ID, {
      duration: CAPTURE_SECONDS,
      ready,
      async seek(t: number) {
        seed = 1;
        prompt = DEFAULT_PROMPT;
        apply(DEFAULT_SAMPLING);
        if (t < 3) {
          writing.goToStep(0);
          temperature = Math.round((0.2 + (t / 3) * 1.8) * 10) / 10;
        } else if (t < 5) {
          writing.goToStep(0);
          topP = Math.round((1 - ((t - 3) / 2) * 0.7) * 20) / 20;
        } else {
          apply(PRESETS[1].config);
          writing.goToStep(Math.round(((t - 5) / (CAPTURE_SECONDS - 5)) * 100));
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

{#snippet topPSlider()}
  <Slider
    label="Top-p"
    bind:value={topP}
    min={0.05}
    max={1}
    step={0.05}
    format={(v) => (v >= 1 ? 'off' : fmt(v, 2))}
  />
{/snippet}

{#snippet temperatureSlider()}
  <Slider
    label="Temperature"
    bind:value={temperature}
    min={0}
    max={2}
    step={0.1}
    format={(v) => (v === 0 ? '0 (greedy)' : fmt(v, 1))}
  />
{/snippet}

<Piece
  id={ID}
  title="Sampling playground"
  data="real"
  prompt="Slide `Temperature` to 0.2, then to 2, and watch the bars. Then press Write at each end."
  source="lessons/m04_transformer/l06_generation/sampling.py"
  onreset={reset}
>
  {#if failure}
    <p class="status">Could not load the model: {failure}</p>
  {:else if !info || !gpt}
    <p class="status">Loading the model (0.8 MB)…</p>
  {:else if !view}
    <p class="status">Type a prompt using letters and punctuation the model knows.</p>
  {:else}
    <div class="lab">
      <section class="panel">
        <div class="panel-head">
          <span>Next character</span>
        </div>
        <p class="note settings">{settingsText}</p>
        <p class="note">
          <span class="swatch dashed"></span> what the model said
          <span class="swatch filled"></span> after your settings
        </p>
        <DistributionBars
          vocab={info.vocab}
          model={view.stages.model}
          final={view.stages.final}
          u={view.u}
          chosen={view.chosen}
        />
        <!-- On a narrow screen the controls strip is far below, so the main knob sits with the bars. -->
        <div class="narrow-only">{@render temperatureSlider()}{@render topPSlider()}</div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <span>
            Text <span class="dim">{view.length} of {info.config.block_size} characters</span>
          </span>
        </div>
        <div class="text">
          <span class="prompt">{view.promptText}</span>{view.generated}<span class="next">
            {showChar(info.vocab[view.chosen])}
          </span>
        </div>
        <p class="note">
          The dim character at the end is the one the die has picked next.
          {#if view.isFull}The context is full: Write starts again.{/if}
        </p>
      </section>
    </div>
  {/if}

  {#snippet readout()}
    {#if view && info}
      <Readout
        label="characters in play"
        value={`${view.kept} of ${info.vocab.length}`}
        kind="prob"
      />
      <Readout
        label="uncertainty"
        value={`${fmt(view.entropy, 2)} bits`}
        hint={`model: ${fmt(view.modelEntropy, 2)}`}
        kind="prob"
      />
      <Readout label="like choosing among" value={`${fmt(2 ** view.entropy, 1)} equal options`} />
    {/if}
  {/snippet}

  {#snippet controls()}
    <div class="row">
      <Segmented
        label="Presets"
        value={preset}
        options={PRESETS.map((p) => p.name)}
        onchange={(name) => apply(PRESETS.find((p) => p.name === name)!.config)}
      />
      <div class="buttons">
        <Button onclick={write} disabled={!view}>
          {writing.playing ? 'Pause' : 'Write'}
        </Button>
        <Button variant="quiet" onclick={step} disabled={!view || view.isFull}>+1 character</Button>
        <Button variant="quiet" onclick={clearFromButton} disabled={n === 0}>Clear</Button>
        <Button variant="quiet" onclick={() => (seed += 1)}>New dice</Button>
      </div>
    </div>
    <div class="wide-only">{@render temperatureSlider()}</div>
    <Slider
      label="Top-k"
      bind:value={topK}
      min={0}
      max={20}
      step={1}
      format={(v) => (v === 0 ? 'off' : `keep ${v}`)}
    />
    <div class="wide-only">{@render topPSlider()}</div>
    <Slider
      label="Repetition penalty"
      bind:value={penalty}
      min={1}
      max={2}
      step={0.1}
      format={(v) => (v === 1 ? 'off' : fmt(v, 1))}
    />
    <label class="prompt-box">
      <span>Prompt</span>
      <textarea rows="2" maxlength="60" spellcheck="false" value={prompt} oninput={editPrompt}
      ></textarea>
    </label>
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
    grid-template-columns: minmax(0, 6fr) minmax(0, 5fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .panel {
    display: grid;
    gap: var(--sp-2);
    min-width: 0;
  }
  .panel-head {
    color: var(--text);
    font-weight: 600;
    min-height: 1.75rem;
    display: flex;
    align-items: center;
  }
  .dim {
    color: var(--text-3);
    font-weight: 400;
    margin-left: 0.5em;
  }
  .text {
    margin: 0;
    min-height: 13.5rem;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 0.875rem;
    line-height: 1.5;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .prompt {
    color: var(--c-token);
  }
  .next {
    color: var(--c-prob);
    opacity: 0.6;
  }
  .note {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-2);
    line-height: 1.4;
  }
  .narrow-only {
    display: none;
  }
  .wide-only {
    flex: 1 1 14rem;
  }
  .settings {
    font-family: var(--font-mono);
    color: var(--text);
  }
  .swatch {
    display: inline-block;
    width: 0.8em;
    height: 0.8em;
    margin: 0 0.25em 0 0;
    vertical-align: -0.05em;
  }
  .swatch.filled {
    margin-left: 0.75em;
    border-radius: 2px;
    background: var(--c-prob);
  }
  .swatch.dashed {
    border: 1px dashed var(--text-2);
  }
  .row {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    gap: var(--sp-3) var(--sp-5);
    flex: 1 1 100%;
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
  @media (max-width: 56rem) {
    .narrow-only {
      display: block;
    }
    .wide-only {
      display: none;
    }
    .text {
      min-height: 8rem;
    }
    .lab {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
