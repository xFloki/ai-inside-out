<script module lang="ts">
  export const meta = {
    name: 'TokenStrip',
    group: 'Data views',
    summary:
      'A sequence of tokens as chips that wrap like text. Outlined chips show a tokenisation; with weights the chips fill up and the strip becomes an attention readout.',
    usage: `<TokenStrip label="Tokens of the prompt" tokens={[{ text: ' cat', id: 3797 }, …]} showIds />

<TokenStrip label="What the selected token attends to" tokens={tokens} weights={attention[selected]}
            weightKind="attention" bind:selected bind:hovered />`,
  };
</script>

<script lang="ts">
  import { Piece, Toggle, Readout } from '@kit';
  import { softmax } from '@core/math';
  import { fmtPct } from '@core/format';
  import TokenStrip from '../TokenStrip.svelte';

  // The split and the ids imitate a byte-pair tokenizer; they are for show.
  const tokens = [
    { text: 'The', id: 464 },
    { text: ' cat', id: 3797 },
    { text: ' sat', id: 3332 },
    { text: ' on', id: 319 },
    { text: ' the', id: 262 },
    { text: ' mat', id: 2603 },
    { text: ' because', id: 780 },
    { text: ' it', id: 340 },
    { text: ' was', id: 373 },
    { text: ' tired', id: 10032 },
    { text: '.', id: 13 },
    { text: '\n', id: 198, note: 'A line break is a token too.' },
    { text: 'Token', id: 30642 },
    { text: 'izers', id: 11341, note: 'A word the vocabulary lacks is built from pieces it has.' },
    { text: ' split', id: 6626 },
    { text: ' un', id: 555 },
    { text: 'believ', id: 6667 },
    { text: 'ably', id: 1346 },
    { text: ' rare', id: 4071 },
    { text: ' words', id: 2456 },
    { text: '.', id: 13 },
  ];

  let showIds = $state(true);
  let whitespace = $state(true);
  let dense = $state(false);
  let asAttention = $state(false);
  let selected = $state<number | null>(7);
  let hovered = $state<number | null>(null);

  // Made-up attention: nearby tokens, the token itself, and "it" → "cat".
  const weights = $derived.by(() => {
    const q = selected ?? 0;
    const scores = tokens.map((_, k) => {
      const near = -Math.abs(q - k) / 2.5;
      const same = k === q ? 0.6 : 0;
      const link = (q === 7 && k === 1) || (q === 9 && k === 1) || (q === 17 && k === 15) ? 3.4 : 0;
      return near + same + link + 0.35 * Math.sin(k * 2.3 + q);
    });
    return softmax(scores, 0.8);
  });

  const shown = $derived(hovered ?? selected);

  function reset() {
    showIds = true;
    whitespace = true;
    dense = false;
    asAttention = false;
    selected = 7;
  }
</script>

<Piece
  id="kit-token-strip"
  title="Text as the model receives it"
  data="illustrative"
  prompt="Turn on the attention weights, then click different tokens. Arrow keys walk along the strip."
  source="web/src/kit/demos/11-token-strip.demo.svelte"
  width="text"
  onreset={reset}
>
  <TokenStrip
    label={asAttention
      ? 'Tokens, filled by the attention of the selected token'
      : 'Two lines of text split into tokens'}
    {tokens}
    weights={asAttention ? weights : undefined}
    {showIds}
    showWhitespace={whitespace}
    {dense}
    bind:selected
    bind:hovered
  />

  {#snippet readout()}
    <Readout label="tokens" value={String(tokens.length)} kind="token" />
    <Readout
      label="token"
      value={shown === null ? '–' : JSON.stringify(tokens[shown].text)}
      kind="token"
      hint={shown === null ? undefined : `id ${tokens[shown].id}`}
    />
    {#if asAttention}
      <Readout
        label="weight"
        value={shown === null ? '–' : fmtPct(weights[shown])}
        kind="attention"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Toggle label="Token ids" bind:checked={showIds} />
    <Toggle label="Whitespace marks" bind:checked={whitespace} />
    <Toggle label="Dense" bind:checked={dense} />
    <Toggle label="Attention weights" bind:checked={asAttention} />
  {/snippet}
</Piece>
