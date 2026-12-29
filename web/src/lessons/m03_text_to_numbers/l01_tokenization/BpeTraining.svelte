<!--
  BpeTraining: byte-pair encoding learning its vocabulary, one merge per step.
  The text is drawn as chips, one per token. In every step the most frequent pair of
  neighbors lights up, and the border between the two dissolves: they are one token now.
  Training runs in the browser (bpe.ts); bpe.test.ts checks it against the Python export.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { onMount } from 'svelte';
  import { Piece, Scene, Segmented, BarList, Readout, TokenStrip, Timeline, phase } from '@kit';
  import { kindMix } from '@kit';
  import { loadData } from '@core/data';
  import { fmtCount, showWhitespace } from '@core/format';
  import { easeInOut } from '@core/math';
  import { BpeTokenizer, pretokenize, trainBpe } from './bpe';
  import { LESSON, type TracesFile } from './data';

  /** Seconds one merge takes at 1× speed. */
  const STEP_SECONDS = 1.5;
  /** How much of the text is drawn. Training always uses all of it. */
  /** How much of a long text is drawn: less on a phone, so the merge and the buttons fit. */
  let shownLimit = $state(230);
  /** How many of the new tokens are listed. */
  const LATEST = 12;
  onMount(() => {
    if (window.matchMedia('(max-width: 30rem)').matches) shownLimit = 110;
  });
  const CUSTOM_MERGES = 40;
  const CUSTOM_START =
    'she sells sea shells by the sea shore. the shells she sells are sea shells for sure.';

  let file = $state<TracesFile | null>(null);
  let failed = $state('');
  let corpusId = $state('toy');
  let custom = $state(CUSTOM_START);

  onMount(() => {
    if (window.matchMedia('(max-width: 30rem)').matches) shownLimit = 110;
    loadData<TracesFile>(LESSON, 'training_traces')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const preset = $derived(file?.corpora.find((c) => c.id === corpusId) ?? null);
  const text = $derived(corpusId === 'custom' ? custom : (preset?.text ?? ''));
  const trace = $derived(trainBpe(text, preset ? preset.merges.length : CUSTOM_MERGES));
  const total = $derived(trace.steps.length);
  const tokenizer = $derived(new BpeTokenizer(trace.merges));
  const tl = $derived(
    new Timeline({ duration: Math.max(1, total) * STEP_SECONDS, steps: Math.max(1, total) }),
  );

  /** The chunks that are drawn: whole chunks, up to about `shownLimit` characters. */
  const chunks = $derived.by(() => {
    const out: string[] = [];
    let length = 0;
    for (const chunk of pretokenize(text)) {
      if (length + chunk.length > shownLimit && out.length > 0) break;
      out.push(chunk);
      length += chunk.length;
    }
    return out;
  });
  const shownChars = $derived(chunks.reduce((n, chunk) => n + chunk.length, 0));

  // Where the scene is. Step s animates merge number s: tokens are drawn as they were
  // before it, and the winning pairs fuse while the step plays.
  const step = $derived(total > 0 ? tl.step : 0);
  const glow = $derived(
    total > 0 ? phase(tl.stepT, 0.02, 0.22) * (1 - phase(tl.stepT, 0.78, 1)) : 0,
  );
  const fuse = $derived(total > 0 ? easeInOut(phase(tl.stepT, 0.3, 0.7)) : 0);
  /** Merges that are finished at this moment. */
  const done = $derived(total > 0 ? step + (tl.stepT >= 0.7 ? 1 : 0) : 0);
  const pair = $derived(total > 0 ? trace.steps[step].pair : null);
  /** True when the runner-up pair occurs just as often as the winner. */
  const tied = $derived(
    total > 0 &&
      trace.steps[step].top.length > 1 &&
      trace.steps[step].top[1][2] === trace.steps[step].count,
  );

  interface Chip {
    chars: string[];
    side: 'left' | 'right' | null;
  }

  const glyphs = (id: number) => Array.from(showWhitespace(tokenizer.text(id)));

  const rows = $derived(
    chunks.map((chunk) => {
      const ids = tokenizer.encodeChunk(chunk, step);
      const chips: Chip[] = ids.map((id) => ({ chars: glyphs(id), side: null }));
      if (pair) {
        // Same scan as mergePair: left to right, never overlapping.
        for (let i = 0; i + 1 < ids.length; i++) {
          if (ids[i] === pair[0] && ids[i + 1] === pair[1]) {
            chips[i].side = 'left';
            chips[i + 1].side = 'right';
            i += 1;
          }
        }
      }
      return { chips, breakAfter: chunk.includes('\n') };
    }),
  );

  const label = (id: number) => showWhitespace(tokenizer.text(id));
  const bars = $derived(
    total > 0
      ? trace.steps[step].top.map(([left, right, count], i) => ({
          label: `${label(left)} + ${label(right)}`,
          value: count,
          kind: i === 0 ? ('token' as const) : ('neutral' as const),
        }))
      : [],
  );
  const learned = $derived(
    trace.merges.slice(0, done).map((_, i) => ({ text: tokenizer.text(256 + i), id: 256 + i })),
  );
  const tokensNow = $derived(done === 0 ? trace.startTokens : trace.steps[done - 1].tokens);

  const options = $derived([
    ...(file?.corpora.map((c) => ({ value: c.id, label: c.title })) ?? []),
    { value: 'custom', label: 'Your text' },
  ]);

  function reset() {
    corpusId = 'toy';
    custom = CUSTOM_START;
    tl.reset();
  }
</script>

<Piece
  id="bpe-training"
  title="A tokenizer learns its vocabulary"
  data="real"
  prompt="Press play, then step to merge 4: which is the first token that is a whole word?"
  source="lessons/m03_text_to_numbers/l01_tokenization/bpe.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading…</p>
  {:else}
    {#key tl}
      <Scene timeline={tl} ready speeds>
        {#snippet children()}
          <div
            class="stage"
            style:--fuse={fuse}
            style:--pair-fill={kindMix('token', 0.14 + 0.36 * glow)}
            style:--pair-edge={kindMix('token', 0.6 + 0.4 * glow)}
          >
            <figure class="corpus">
              <figcaption>
                the text as {fmtCount(tokensNow)} tokens{#if shownChars < text.length}
                  {' '}<span class="aside">
                    (showing the first {shownChars} of {fmtCount(text.length)} characters)
                  </span>{/if}
              </figcaption>
              <div class="text" aria-hidden="true">
                {#each rows as row, r (r)}
                  <span class="chunk">
                    {#each row.chips as chip, c (c)}
                      <span
                        class="tok"
                        class:is-left={chip.side === 'left'}
                        class:is-right={chip.side === 'right'}
                      >
                        {#each chip.chars as ch, k (k)}<span
                            class="ch"
                            class:is-mark={ch === '·' || ch === '↵' || ch === '⇥'}
                          >
                            {ch}
                          </span>{/each}
                      </span>
                    {/each}
                  </span>
                  {#if row.breakAfter}<span class="break"></span>{/if}
                {/each}
                {#if total === 0}
                  <span class="empty">Type a few words: there is no pair to merge yet.</span>
                {/if}
              </div>
            </figure>

            <div class="side">
              <figure>
                <figcaption>most frequent pairs right now</figcaption>
                {#if bars.length > 0}
                  <BarList
                    items={bars}
                    max={trace.steps[0].count}
                    format={(v) => `${fmtCount(v)}×`}
                    labelWidth="6.5rem"
                    label="The five most frequent pairs of neighboring tokens and how often each occurs"
                  />
                {/if}
              </figure>
              <figure class="learned">
                <figcaption>
                  new tokens so far{learned.length > LATEST
                    ? `, the latest ${LATEST} of ${learned.length}`
                    : ''} (256 single bytes came for free)
                </figcaption>
                {#if learned.length > 0}
                  <TokenStrip
                    tokens={learned.slice(-LATEST)}
                    kind="token"
                    showIds
                    showWhitespace
                    dense
                    label="Tokens created by the merges so far, with their ids"
                  />
                {:else}
                  <p class="none">none yet</p>
                {/if}
              </figure>
            </div>
          </div>
        {/snippet}
        {#snippet caption()}
          {#if total > 0 && pair}
            <p class="note">
              <strong>Merge {step + 1} of {total}.</strong>
              The pair <code>{label(pair[0])}</code> + <code>{label(pair[1])}</code> occurs
              {fmtCount(trace.steps[step].count)} times, {tied
                ? 'as often as any other (a tie goes to the pair seen first)'
                : 'more than any other'}, so it becomes one new token:
              <code>{label(256 + step)}</code>, id {256 + step}.
            </p>
          {/if}
        {/snippet}
      </Scene>
    {/key}
  {/if}

  {#snippet readout()}
    <Readout label="merges done" value={`${done} of ${total}`} kind="token" />
    <Readout
      label="tokens in the text"
      value={fmtCount(tokensNow)}
      hint={`started at ${fmtCount(trace.startTokens)}`}
    />
    <Readout label="vocabulary size" value={fmtCount(256 + done)} hint="256 bytes + merges" />
  {/snippet}

  {#snippet controls()}
    <div class="controls">
      <Segmented label="Text to learn from" {options} bind:value={corpusId} />
      {#if corpusId === 'custom'}
        <label class="own">
          <span>Your text (up to 2,000 characters)</span>
          <textarea bind:value={custom} rows="3" maxlength="2000" spellcheck="false"></textarea>
        </label>
      {/if}
    </div>
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .stage {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-5) var(--sp-6);
    align-items: flex-start;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  figure {
    margin: 0;
    min-width: 0;
  }
  figcaption {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .corpus {
    flex: 1 1 24rem;
  }
  .side {
    flex: 1 1 15rem;
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
    min-width: 0;
  }

  /* Every character keeps its place for the whole scene: a merge only removes a border. */
  .text {
    --cell: 0.72em;
    --gap: 2px;
    --pad: 0.14em;
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    gap: 0.5em 0.55em;
    line-height: 1.2;
  }
  .chunk {
    display: inline-flex;
    gap: var(--gap);
  }
  .break {
    flex-basis: 100%;
    height: 0;
  }
  .tok {
    position: relative;
    display: inline-flex;
    /* As wide as the gap, two paddings and two borders, so merged characters do not move. */
    gap: calc(var(--gap) + 2 * var(--pad) + 2px);
    padding: 0.3em var(--pad);
    border: 1px solid color-mix(in oklab, var(--c-token) 60%, var(--surface));
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--c-token) 14%, var(--surface));
    color: var(--text);
  }
  .ch {
    width: var(--cell);
    text-align: center;
    white-space: pre;
  }
  .ch.is-mark {
    color: var(--text-3);
  }
  .tok.is-left,
  .tok.is-right {
    border-color: var(--pair-edge);
    background: var(--pair-fill);
  }
  .tok.is-left {
    border-top-right-radius: calc(var(--r-chip) * (1 - var(--fuse)));
    border-bottom-right-radius: calc(var(--r-chip) * (1 - var(--fuse)));
  }
  .tok.is-right {
    border-top-left-radius: calc(var(--r-chip) * (1 - var(--fuse)));
    border-bottom-left-radius: calc(var(--r-chip) * (1 - var(--fuse)));
  }
  .tok.is-left {
    /* The bridge below has to cover the left border of the right half. */
    z-index: 1;
  }
  /* The bridge that closes the gap between the two halves of a pair. */
  .tok.is-left::after {
    content: '';
    position: absolute;
    top: -1px;
    bottom: -1px;
    left: 100%;
    width: calc(var(--gap) + 2px);
    border-block: 1px solid var(--pair-edge);
    background: var(--pair-fill);
    opacity: var(--fuse);
  }
  /* Room for two rows of new tokens, so that nothing jumps when the first one appears. */
  .learned {
    min-height: 6.4rem;
  }
  @media (max-width: 30rem) {
    .learned {
      min-height: 7.5rem;
    }
  }
  .empty,
  .none {
    margin: 0;
    color: var(--text-3);
    font-size: var(--fs-00);
  }

  .note {
    margin: 0;
  }
  .note code {
    padding: 0.05em 0.3em;
    border: 1px solid color-mix(in oklab, var(--c-token) 60%, var(--surface));
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--c-token) 14%, var(--surface));
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 0.92em;
    white-space: pre;
  }

  .controls {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    width: 100%;
    min-width: 0;
  }
  .own {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  textarea {
    width: 100%;
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    color: var(--text);
    font: inherit;
    font-size: var(--fs-0);
    line-height: 1.5;
    resize: vertical;
  }
  textarea:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }

  /* A film is seen at 720 px wide: draw the picture larger. */
  :global(.instrument.is-capture) .stage {
    font-size: 1.35rem;
  }
  :global(.instrument.is-capture) .none,
  :global(.instrument.is-capture) figcaption {
    font-size: 1rem;
  }
  :global(.instrument.is-capture) .side :global(:is(.barlist, .strip)) {
    zoom: 1.3;
  }
</style>
