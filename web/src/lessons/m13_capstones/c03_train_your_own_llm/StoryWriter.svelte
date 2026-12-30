<!--
  The trained model, writing in the browser. Every token is computed here from the int8 weights.
  Click a token to see what else could have stood there.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Button, Piece, Readout, Segmented, Slider, TextField } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct, showWhitespace } from '@core/format';
  import { createRng } from '@core/rng';
  import {
    LESSON,
    Session,
    Tokenizer,
    candidates,
    loadWeights,
    pick,
    type Choice,
    type ModelInfo,
    type Weights,
  } from './story';

  interface Written {
    id: number;
    /** Probability of the chosen token. */
    p: number;
    /** What the sampler could choose from at this place, most likely first. */
    options: Choice[];
    allowed: number;
  }

  const START = 'One day, a dragon named Max';
  const TOP_P = 0.95;
  const MAX_TOKENS = 150;

  let info = $state.raw<ModelInfo | null>(null);
  let tokenizer: Tokenizer | null = null;
  let weights = $state.raw<Weights | null>(null);
  let checkpoint = $state('');
  let failed = $state('');

  let prompt = $state(START);
  let temperature = $state(0.8);
  let seed = $state(1);
  let written = $state.raw<Written[]>([]);
  let promptText = $state('');
  let ended = $state<'' | 'end' | 'room'>('');
  let isBusy = $state(false);
  let selected = $state(0);
  let run = 0;

  const loaded = new Map<string, Weights>();

  onMount(async () => {
    try {
      info = await loadData<ModelInfo>(LESSON, 'model');
      tokenizer = new Tokenizer(info.alphabet, info.merges);
      await choose(String(info.checkpoints.at(-1)));
    } catch (error) {
      failed = (error as Error).message;
    }
  });

  async function choose(step: string) {
    checkpoint = step;
    const found = loaded.get(step) ?? (await loadWeights(Number(step)));
    loaded.set(step, found);
    if (checkpoint !== step) return; // another one was picked while this one was loading
    weights = found;
    await write();
  }

  async function write() {
    if (!info || !tokenizer || !weights) return;
    const mine = ++run;
    isBusy = true;
    const rng = createRng(seed);
    const session = new Session(weights, info.config);
    // The model starts from the end-of-story token: that is how it knows a story begins.
    // A very long beginning keeps its last tokens, so that there is room to write.
    const ids = [0, ...tokenizer.encode(prompt).slice(-(info.config.block_size - 40))];
    promptText = tokenizer.decode(ids.slice(1));
    written = [];
    ended = '';
    selected = 0;
    let logits: Float32Array = new Float32Array();
    for (const id of ids) logits = session.step(id);
    const tokens: Written[] = [];
    const room = Math.min(MAX_TOKENS, info.config.block_size - ids.length);
    while (tokens.length < room) {
      const options = candidates(logits, temperature, TOP_P);
      const id = pick(options, rng());
      if (id === 0) break;
      tokens.push({
        id,
        p: options.find((o) => o.id === id)?.p ?? 0,
        options: options.slice(0, 6),
        allowed: options.length,
      });
      if (tokens.length % 3 === 0) {
        written = tokens.slice();
        await new Promise(requestAnimationFrame);
        if (mine !== run) return; // the learner asked for another story
      }
      logits = session.step(id);
    }
    written = tokens;
    ended = tokens.length < room ? 'end' : 'room';
    isBusy = false;
  }

  function another() {
    seed++;
    write();
  }
  function reset() {
    prompt = START;
    temperature = 0.8;
    seed = 1;
    if (info) choose(String(info.checkpoints.at(-1)));
  }
  function onkeydown(event: KeyboardEvent) {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!move) return;
    event.preventDefault();
    selected = Math.max(0, Math.min(written.length - 1, selected + move));
    const row = event.currentTarget as HTMLElement;
    row.querySelectorAll<HTMLElement>('.token')[selected]?.focus();
  }

  const show = (id: number) =>
    id === 0 ? 'end of story' : showWhitespace(info && tokenizer ? tokenizer.vocab[id] : '');
  // The leading space stays out of the highlight: where a line breaks, it would light up alone.
  const word = (id: number) => (tokenizer?.vocab[id] ?? '').replace(/^ (?=.)/, '');
  const space = (id: number) => (tokenizer?.vocab[id] ?? '').slice(0, -word(id).length);
  const here = $derived(written[Math.min(selected, written.length - 1)]);
</script>

<Piece
  id="story-writer"
  title="Your model writes a story"
  data="real"
  prompt="Read the story, then change the beginning and press Write. Click any word to see what else could have stood there."
  source="lessons/m13_capstones/c03_train_your_own_llm/inference.py"
  grid={false}
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !weights}
    <p class="status">Loading 2 MB of weights…</p>
  {:else}
    <div class="layout">
      <!-- svelte-ignore a11y_no_static_element_interactions -->
      <div class="story" {onkeydown}>
        <span class="given">{promptText}</span>{#each written as token, i (i)}<span
            class="token"
            aria-label={word(token.id).trim() ? undefined : 'line break or space'}
            class:is-odd={i % 2 === 1}
            class:is-here={i === selected}
            role="button"
            tabindex={i === selected ? 0 : -1}
            onclick={() => (selected = i)}
            onkeydown={(e) => e.key === 'Enter' && (selected = i)}
          >
            {space(token.id)}<span class="word">{word(token.id)}</span>
          </span>{/each}{#if ended}<span class="end">
            {ended === 'end' ? '■ the model ended the story' : '… no more room'}
          </span>{/if}
      </div>
      <div class="side">
        {#if here}
          <p class="cap">
            token {selected + 1}: the model wrote <strong>{show(here.id)}</strong>
          </p>
          <BarList
            label="What could have stood here"
            max={1}
            items={here.options.map((o) => ({ label: show(o.id), value: o.p }))}
            kind="prob"
          />
          <p class="cap">
            {here.allowed}
            {here.allowed === 1 ? 'token was' : 'tokens were'} allowed here
          </p>
        {/if}
      </div>
    </div>
  {/if}

  {#snippet readout()}
    <Readout
      label="tokens written"
      value={isBusy ? `${written.length}…` : String(written.length)}
      kind="token"
    />
    <Readout
      label="chance of the chosen token"
      value={here ? (here.p < 0.01 ? fmtPct(here.p, 1) : fmtPct(here.p, 0)) : '–'}
      kind="prob"
    />
  {/snippet}

  {#snippet controls()}
    <TextField
      label="Beginning"
      bind:value={prompt}
      maxlength={200}
      width="26rem"
      onsubmit={() => write()}
    />
    <Button onclick={() => write()} disabled={!weights}>Write</Button>
    <Button variant="quiet" onclick={another} disabled={!weights}>Another version</Button>
    <Slider
      label="Temperature"
      bind:value={temperature}
      min={0}
      max={1.5}
      step={0.1}
      format={(v) => fmt(v, 1)}
    />
    {#if info}
      <Segmented
        label="Model after this many training steps"
        value={checkpoint}
        options={info.checkpoints.map((s) => ({
          value: String(s),
          label: s.toLocaleString('en-US'),
        }))}
        onchange={choose}
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
  }
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 17rem;
    gap: var(--sp-5);
    min-height: 19rem;
  }
  .story {
    font-family: var(--font-body);
    font-size: var(--fs-2);
    line-height: 1.75;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .given {
    font-weight: 700;
  }
  /* Spans, not buttons: a token can hold a line break, and a word can wrap inside a token. */
  .token {
    padding: 0.1em 0;
    border-radius: 2px;
    background: color-mix(in oklab, var(--c-token) 14%, transparent);
    cursor: pointer;
  }
  .token.is-odd {
    background: color-mix(in oklab, var(--c-token) 28%, transparent);
  }
  .token:hover {
    background: color-mix(in oklab, var(--c-token) 50%, transparent);
  }
  .token.is-here .word {
    border-radius: 2px;
    background: var(--text);
    color: var(--surface);
  }
  .end {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .cap {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .cap strong {
    color: var(--text);
  }
  @media (max-width: 46rem) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
