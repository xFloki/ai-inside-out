<!--
  TokenizerPlayground: type anything and see it cut four ways. Characters and words are
  the two baselines; "Our BPE" is the tokenizer this lesson trains on Tiny Shakespeare,
  with a knob for how many of its 1,000 merges are used; GPT-2 is the real merge table of
  the model, run by the same code (bpe.ts).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Slider, Readout, TokenStrip, Button, type Token } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount } from '@core/format';
  import { BpeTokenizer, charTokens, toGpt2Ids, wordTokens } from './bpe';
  import { LESSON, exact, visible, type Gpt2File, type ShakespeareFile } from './data';

  type Method = 'chars' | 'words' | 'ours' | 'gpt2';

  const START = 'The tokenizer splits text into pieces.';
  const SAMPLES = [
    { title: 'A rare word', text: 'antidisestablishmentarianism' },
    { title: 'A typo', text: 'The tokenzier splits txet into peices.' },
    { title: 'Numbers', text: '3.14159 * 1000000 = 3141590' },
    { title: 'Code', text: 'for i in range(10):\n    print(i ** 2)' },
    { title: 'Spanish', text: 'El pingüino pequeño comió muchísimas sardinas.' },
    { title: 'Emoji', text: 'I ❤️ tokens 😀👍' },
  ];

  let text = $state(START);
  let method = $state<Method>('gpt2');
  let merges = $state(1000);
  let ours = $state<BpeTokenizer | null>(null);
  let distinctChars = $state<number | null>(null);
  let gpt2 = $state<{ tokenizer: BpeTokenizer; byteOrder: number[]; vocabSize: number } | null>(
    null,
  );
  let failed = $state('');

  onMount(() => {
    loadData<ShakespeareFile>(LESSON, 'shakespeare_bpe')
      .then((file) => {
        ours = new BpeTokenizer(file.merges);
        distinctChars = file.distinct_chars;
      })
      .catch((error: Error) => (failed = error.message));
    loadData<Gpt2File>(LESSON, 'gpt2_bpe')
      .then((file) => {
        gpt2 = {
          tokenizer: new BpeTokenizer(file.merges),
          byteOrder: file.byte_order,
          vocabSize: file.vocab_size,
        };
      })
      .catch((error: Error) => (failed = error.message));
  });

  const loading = $derived((method === 'ours' && !ours) || (method === 'gpt2' && !gpt2));

  const tokens = $derived.by((): Token[] => {
    if (method === 'chars') {
      return charTokens(text).map((ch) => ({ text: visible(ch), id: ch.codePointAt(0) }));
    }
    if (method === 'words') return wordTokens(text).map((word) => ({ text: word }));
    if (method === 'ours' && ours) {
      const tokenizer = ours;
      return tokenizer.encode(text, merges).map((id) => ({ text: tokenizer.text(id), id }));
    }
    if (method === 'gpt2' && gpt2) {
      const { tokenizer, byteOrder } = gpt2;
      const ids = tokenizer.encode(text);
      const real = toGpt2Ids(ids, byteOrder);
      return ids.map((id, i) => ({ text: tokenizer.text(id), id: real[i] }));
    }
    return [];
  });

  const chars = $derived(charTokens(text).length);
  const vocabulary = $derived.by(() => {
    if (method === 'chars') {
      return {
        value: distinctChars === null ? '…' : exact(distinctChars),
        hint: 'for Tiny Shakespeare; Unicode has over a million code points',
      };
    }
    if (method === 'words') return { value: 'unbounded', hint: 'one entry per distinct word' };
    if (method === 'ours') return { value: exact(256 + merges), hint: '256 bytes + merges' };
    return { value: gpt2 ? exact(gpt2.vocabSize) : '…', hint: '256 bytes + 50,000 merges + 1' };
  });
  const idNote = $derived(
    {
      chars: 'The number under each chip is the Unicode code point of the character.',
      words: 'No ids: a word tokenizer only has ids for the words it saw in training.',
      ours: 'Ids below 256 are single bytes. The first merge made id 256, the second 257, and so on.',
      gpt2: 'These are the ids the real GPT-2 receives for this text.',
    }[method],
  );

  function reset() {
    text = START;
    method = 'gpt2';
    merges = 1000;
  }
</script>

<Piece
  id="tokenizer-playground"
  title="Your text, cut four ways"
  data="real"
  prompt="Switch to Our BPE and drag the merges down to 0, then up again: watch 38 bytes fuse into 20 pieces. Which word becomes whole?"
  source="lessons/m03_text_to_numbers/l01_tokenization/compare.py"
  onreset={reset}
>
  <div class="stage">
    {#if failed}
      <p class="status">{failed}</p>
    {:else if loading}
      <p class="status">Loading the merge table…</p>
    {:else if tokens.length === 0}
      <p class="status">Type something below.</p>
    {:else}
      <TokenStrip
        {tokens}
        kind="token"
        showIds={method !== 'words'}
        showWhitespace
        label="The text as tokens"
      />
    {/if}
    <p class="note">{idNote}</p>
  </div>

  {#snippet readout()}
    <Readout label="tokens" value={fmtCount(tokens.length)} kind="token" large />
    <Readout label="characters" value={fmtCount(chars)} />
    <Readout
      label="characters per token"
      value={tokens.length > 0 ? fmt(chars / tokens.length, 2) : '-'}
    />
    <Readout label="vocabulary size" value={vocabulary.value} hint={vocabulary.hint} />
  {/snippet}

  {#snippet controls()}
    <div class="controls">
      <label class="own">
        <span>Text</span>
        <textarea bind:value={text} rows="3" maxlength="1000" spellcheck="false"></textarea>
      </label>
      <div class="samples">
        <span class="samples-label">Try</span>
        {#each SAMPLES as sample (sample.title)}
          <Button variant="quiet" onclick={() => (text = sample.text)}>{sample.title}</Button>
        {/each}
      </div>
      <div class="knobs">
        <Segmented
          label="Tokenizer"
          options={[
            { value: 'chars', label: 'Characters' },
            { value: 'words', label: 'Words' },
            { value: 'ours', label: 'Our BPE' },
            { value: 'gpt2', label: 'GPT-2' },
          ]}
          bind:value={method}
        />
        <Slider
          label="Merges used (Our BPE)"
          value={merges}
          min={0}
          max={1000}
          step={1}
          format={exact}
          kind="token"
          width="15rem"
          disabled={method !== 'ours'}
          oninput={(v) => (merges = v)}
        />
      </div>
    </div>
  {/snippet}
</Piece>

<style>
  .stage {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    min-height: 6.5rem;
  }
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
  .note {
    margin: auto 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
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
  .samples {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2);
  }
  .samples-label {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .knobs {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    gap: var(--sp-3) var(--sp-5);
  }
</style>
