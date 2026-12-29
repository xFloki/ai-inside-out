<!--
  The star piece of the lesson: a chat on the left, the one token stream the model really reads
  on the right. Each step adds what is added in reality: a message, the open assistant turn, or
  one generated token with the probabilities the model gave to its candidates.
  Streams come from the real tokenizers and replies from SmolLM2-135M-Instruct (streams.json).
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { Piece, Scene, Segmented, Toggle, Readout, Legend, BarList, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import { showWhitespace } from '@core/format';
  import {
    LESSON,
    momentsFor,
    originOf,
    stepsOf,
    toLines,
    visibleCount,
    type Streams,
  } from '@lessons/m05_llms/l02_base_to_chat/stream';

  const TURNS = 2;
  const STEPS = 21;
  const LABELS: Record<string, string> = {
    smollm2: 'SmolLM2',
    qwen3: 'Qwen3',
    phi3: 'Phi-3',
    tinyllama: 'TinyLlama',
  };

  let data = $state<Streams | null>(null);
  let template = $state('smollm2');
  let system = $state(true);
  let grading = $state(false);
  let box = $state<HTMLElement | null>(null);

  const tl = new Timeline({ duration: 8, steps: STEPS });
  // Open on the first question and the open assistant turn: the system prompt alone is a bare picture.
  const OPENING = 2;
  tl.goToStep(OPENING);

  onMount(async () => {
    data = await loadData<Streams>(LESSON, 'streams');
  });

  const variant = $derived(data?.variants[system ? 'system' : 'no_system']);
  const stream = $derived(variant?.streams[template]);
  const moments = $derived(
    variant ? momentsFor([0, 1].map((turn) => stepsOf(variant, turn).length)) : [],
  );
  const moment = $derived(moments[Math.min(tl.step, moments.length - 1)]);
  const shown = $derived(
    stream && moment ? stream.tokens.slice(0, visibleCount(stream.tokens, TURNS, moment)) : [],
  );
  const lines = $derived(toLines(shown));
  const info = $derived(data?.templates.find((t) => t.id === template));
  const endToken = $derived(info?.end_token ?? '');
  // SmolLM2 generated the replies in its own format. In the other formats they are only rewritten.
  const native = $derived(template === 'smollm2');

  // The chat window: complete messages, and the reply as far as it is written.
  const chat = $derived.by(() => {
    if (!variant || !moment) return [];
    const out: { role: string; text: string; open: boolean }[] = [];
    if (system) out.push({ role: 'system', text: variant.messages[0].content, open: false });
    if (moment.kind === 'system') return out;
    const talk = variant.messages.filter((m) => m.role !== 'system');
    for (let turn = 0; turn <= moment.turn; turn++) {
      out.push({ role: 'user', text: talk[2 * turn].content, open: false });
      if (turn < moment.turn)
        out.push({ role: 'assistant', text: talk[2 * turn + 1].content, open: false });
      else if (moment.kind === 'open') out.push({ role: 'assistant', text: '', open: true });
      else if (moment.kind === 'reply') {
        const steps = stepsOf(variant, turn).slice(0, moment.k);
        const done = moment.k === moment.of;
        const text = steps.slice(0, done ? -1 : undefined).map((s) => s.text);
        out.push({ role: 'assistant', text: text.join(''), open: !done });
      }
    }
    return out;
  });

  const candidates = $derived(
    variant && moment?.kind === 'reply' ? stepsOf(variant, moment.turn)[moment.k - 1] : null,
  );

  // Keep the newest tokens in view inside the stream box.
  $effect(() => {
    void shown.length;
    void tick().then(() => {
      if (box) box.scrollTop = box.scrollHeight;
    });
  });

  const special = $derived(shown.filter((t) => t.special).length);
  const graded = $derived(shown.filter((t) => t.graded).length);

  function reset() {
    template = 'smollm2';
    system = true;
    grading = false;
    tl.goToStep(OPENING);
  }
</script>

<Piece
  id="chat-stream"
  title="The chat you see and the stream the model reads"
  data="real"
  prompt="Step to the end of the first reply and find the token that makes the model stop. Then change the format."
  source="lessons/m05_llms/l02_base_to_chat/export.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={data !== null} speeds>
    {#snippet children()}
      <div class="panels">
        <div class="left">
          <section aria-label="The chat as a person sees it">
            <h4>What you see</h4>
            <div class="chat">
              {#each chat as message, i (i)}
                <p class={`bubble ${message.role}`}>
                  <span class="who">{message.role}</span>
                  {message.text}{#if message.open}<span class="caret" aria-hidden="true">
                      ▍
                    </span>{/if}
                </p>
              {/each}
            </div>
          </section>
          <section class="next" aria-label="The model's candidates for the token it just wrote">
            <h4>SmolLM2's candidates for this token</h4>
            {#if candidates && native}
              <BarList
                label="Probabilities SmolLM2-135M-Instruct gave to its three best candidates"
                items={candidates.top.slice(0, 3).map((c, i) => ({
                  label: showWhitespace(c.text),
                  value: c.p,
                  kind: i === 0 ? 'prob' : 'neutral',
                }))}
                max={1}
                labelWidth="7.5rem"
              />
            {:else}
              <p class="idle">
                {!native
                  ? 'The replies come from SmolLM2, so its candidates appear only in the SmolLM2 format.'
                  : moment?.kind === 'open'
                    ? 'The stream ends in an open assistant turn. The next token is the model’s.'
                    : 'Nothing to predict yet: these tokens are given, not generated.'}
              </p>
            {/if}
          </section>
        </div>

        <section aria-label="The token stream">
          <h4>What the model reads: {shown.length} tokens</h4>
          <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
          <div class="stream" bind:this={box} tabindex="0" role="group" aria-label="Token stream">
            {#each lines as line, i (i)}
              <div class="line">
                {#each line as { token, index } (index)}
                  <span
                    class={`token ${originOf(token)}`}
                    class:special={token.special}
                    class:last={index === shown.length - 1}
                    class:off={grading && !token.graded}
                    title={`id ${token.id}`}
                  >
                    {showWhitespace(token.text)}
                  </span>
                {/each}
              </div>
            {/each}
            {#if shown.length === 0}
              <p class="idle">No system prompt, so the stream is still empty.</p>
            {/if}
          </div>
        </section>
      </div>
    {/snippet}

    {#snippet caption()}
      {#if !moment || !info}
        Loading…
      {:else if grading}
        In instruction tuning the model reads everything. Usually it is graded only on the bright
        tokens: the assistant’s words and the token that ends its turn.
      {:else if moment.kind === 'system'}
        {system
          ? 'The system prompt is ordinary text between markers.'
          : shown.length > 0
            ? 'You gave no system prompt, and this template wrote one for you.'
            : 'No system prompt.'}
        {info.note}
      {:else if moment.kind === 'user'}
        Your message goes onto the end of the same stream, wrapped in the same markers.
      {:else if moment.kind === 'open'}
        The template opens an assistant turn and leaves it open. The model will continue from here.
      {:else if !native}
        SmolLM2 wrote this reply. Here it is in the {LABELS[template]} format, where a turn ends with
        {endToken}.
      {:else if moment.k < moment.of}
        The model writes one token. It goes onto the end of the stream, and the model reads
        everything again to choose the next one.
      {:else}
        The most likely token is now {endToken}. The chat program picks it, stops asking for tokens,
        and hands the turn back to you.
      {/if}
    {/snippet}

    {#snippet position()}
      {tl.step + 1}/{STEPS}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="tokens" value={String(shown.length)} />
    <Readout label="special tokens" value={String(special)} />
    <Readout label="graded in training" value={String(graded)} kind="prob" />
    <Legend
      items={[
        { kind: 'neutral', label: 'written by the template' },
        { kind: 'token', label: 'system and user text' },
        { kind: 'prob', label: 'written by the model' },
      ]}
    />
    <span class="key">
      <span class="chip" aria-hidden="true"></span>thick border: special token
    </span>
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Format of"
      bind:value={template}
      options={Object.keys(LABELS).map((value) => ({ value, label: LABELS[value] }))}
    />
    <Toggle label="System prompt" bind:checked={system} />
    <Toggle label="Show what training grades" bind:checked={grading} />
  {/snippet}
</Piece>

<style>
  .panels {
    /* Markers such as <|im_end|> stay the characters they are, without arrow ligatures. */
    font-variant-ligatures: none;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
    gap: var(--sp-4) var(--sp-6);
  }
  .left {
    display: grid;
    gap: var(--sp-2);
    align-content: start;
  }
  section {
    min-width: 0;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 400;
    letter-spacing: 0;
    color: var(--text-2);
    font-variation-settings: normal;
  }
  .chat {
    height: 17.75rem;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
  }
  .bubble {
    margin: 0;
    max-width: 88%;
    padding: var(--sp-1) var(--sp-3) var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.35;
    color: var(--text);
  }
  .user {
    align-self: flex-end;
    background: var(--surface-sunk);
  }
  .system {
    max-width: 100%;
    border-style: dashed;
    color: var(--text-2);
  }
  .who {
    display: block;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .caret {
    color: var(--c-prob);
  }
  .next {
    min-height: 7.5rem;
  }
  .stream {
    height: 26.5rem;
    overflow-y: auto;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
  }
  .line {
    display: flex;
    flex-wrap: wrap;
    gap: 3px;
    margin-bottom: var(--sp-2);
  }
  .token {
    padding: 0 3px;
    border: 1px solid var(--chip);
    border-radius: 3px;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.6;
    white-space: pre;
    color: var(--text);
  }
  .template {
    --chip: var(--line);
    color: var(--text-2);
  }
  .text {
    --chip: var(--c-token);
  }
  .model {
    --chip: var(--c-prob);
  }
  .special {
    border-width: 2px;
    font-weight: 600;
    color: var(--text);
  }
  .template.special {
    --chip: var(--text-2);
  }
  .last {
    background: color-mix(in oklab, var(--chip) 30%, transparent);
  }
  .off {
    opacity: 0.6;
  }
  .key {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .chip {
    width: 1.4em;
    height: 1em;
    border: 2px solid var(--text-2);
    border-radius: 3px;
  }
  .idle {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  @media (max-width: 40rem) {
    .chat {
      height: 18.5rem;
    }
    .stream {
      height: 18rem;
    }
  }
</style>
