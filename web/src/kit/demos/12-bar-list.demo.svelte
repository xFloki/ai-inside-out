<script module lang="ts">
  export const meta = {
    name: 'BarList',
    group: 'Data views',
    summary:
      'Horizontal labelled bars: next-token probabilities, similarity scores, feature importances. Sorts, folds the tail into one row, and can draw a ghost of earlier values for before and after.',
    usage: `<BarList label="Next-token probabilities" max={1} sorted limit={8} showWhitespace
         items={vocab.map((token, i) => ({ label: token, value: probs[i] }))}
         compare={probsAtT1} compareLabel="T = 1" bind:selected />`,
  };
</script>

<script lang="ts">
  import { Piece, Slider, Toggle, Readout } from '@kit';
  import { softmax, argmax } from '@core/math';
  import { fmt, fmtPct } from '@core/format';
  import BarList from '../BarList.svelte';

  // Logits a small model might give for the token after "The cat sat on the".
  // In vocabulary order, so that sorting has something to do.
  const candidates: { token: string; logit: number; note?: string }[] = [
    { token: ' bed', logit: 3.8 },
    { token: ' chair', logit: 2.0 },
    { token: ' couch', logit: 4.1 },
    { token: ' floor', logit: 4.4 },
    { token: ' ground', logit: 2.2 },
    { token: ' keyboard', logit: 2.6, note: 'Unlikely, but never impossible.' },
    { token: ' mat', logit: 5.2, note: 'The rhyme every model has read many times.' },
    { token: ' moon', logit: 0.2 },
    { token: ' roof', logit: 2.4 },
    { token: ' sofa', logit: 3.5 },
    { token: ' table', logit: 3.1 },
    { token: ' windowsill', logit: 2.9 },
  ];
  const logits = candidates.map((c) => c.logit);
  const reference = softmax(logits, 1);

  let temperature = $state(1);
  let sorted = $state(true);
  let ghost = $state(true);
  let selected = $state<number | null>(null);

  const probs = $derived(softmax(logits, temperature));
  const items = $derived(
    candidates.map((c, i) => ({ label: c.token, value: probs[i], note: c.note })),
  );
  const best = $derived(argmax(probs));
  const entropy = $derived(-probs.reduce((h, p) => h + (p > 0 ? p * Math.log2(p) : 0), 0));

  function reset() {
    temperature = 1;
    sorted = true;
    ghost = true;
    selected = null;
  }
</script>

<Piece
  id="kit-bar-list"
  title="The next token after “The cat sat on the”"
  data="illustrative"
  prompt="Lower the temperature until one bar takes everything, then raise it past 2."
  source="web/src/kit/demos/12-bar-list.demo.svelte"
  width="text"
  onreset={reset}
>
  <BarList
    label="Probability of each candidate next token"
    {items}
    max={1}
    {sorted}
    limit={8}
    showWhitespace
    compare={ghost ? reference : undefined}
    compareLabel="T = 1"
    bind:selected
  />

  {#snippet readout()}
    <Readout
      label="top token"
      value={`${candidates[best].token.trim()} ${fmtPct(probs[best], 0)}`}
      kind="prob"
    />
    <Readout label="entropy" value={`${fmt(entropy)} bits`} kind="prob" />
    <Readout
      label="selected"
      value={selected === null ? '–' : `logit ${fmt(logits[selected], 1)}`}
      hint={selected === null ? undefined : candidates[selected].token.trim()}
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Temperature"
      bind:value={temperature}
      min={0.1}
      max={2.5}
      step={0.05}
      format={(v) => fmt(v, 2)}
      kind="prob"
    />
    <Toggle label="Sort by probability" bind:checked={sorted} />
    <Toggle label="Ghost at T = 1" bind:checked={ghost} />
  {/snippet}
</Piece>
