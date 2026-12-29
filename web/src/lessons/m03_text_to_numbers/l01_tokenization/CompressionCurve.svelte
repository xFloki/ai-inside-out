<!--
  CompressionCurve: what each merge buys. Characters per token on all of Tiny Shakespeare
  after 0 to 1,000 merges, measured by export.py at thirteen checkpoints.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, LineChart, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON, exact, type ShakespeareFile } from './data';

  let file = $state<ShakespeareFile | null>(null);
  let failed = $state('');
  let cursor = $state<number | null>(null);

  onMount(() => {
    loadData<ShakespeareFile>(LESSON, 'shakespeare_bpe')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const curve = $derived(file?.curve ?? []);
  /** The measured checkpoint closest to the pointer, or the last one. */
  const at = $derived.by(() => {
    if (curve.length === 0) return null;
    if (cursor === null) return curve[curve.length - 1];
    const x = cursor;
    return curve.reduce((best, p) =>
      Math.abs(p.merges - x) < Math.abs(best.merges - x) ? p : best,
    );
  });
</script>

<Piece
  id="compression-curve"
  title="What each merge buys"
  data="real"
  prompt="Move along the curve: how many merges does it take to average two characters per token?"
  source="lessons/m03_text_to_numbers/l01_tokenization/export.py"
  onreset={() => (cursor = null)}
  width="text"
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading…</p>
  {:else}
    <LineChart
      series={[
        {
          name: 'characters per token',
          kind: 'token',
          points: curve.map((p) => [p.merges, p.chars_per_token] as const),
        },
      ]}
      xLabel="merges learned"
      yLabel="characters per token"
      yDomain={[1, 3]}
      height={240}
      xFormat={(v) => exact(v)}
      yFormat={(v) => fmt(v, 1)}
      cursor={at?.merges ?? null}
      oncursor={(x) => (cursor = x)}
      showPoints
      smooth
      legend="none"
      label="Characters per token on Tiny Shakespeare against the number of merges learned"
    />
  {/if}

  {#snippet readout()}
    {#if at && file}
      <Readout label="characters per token" value={fmt(at.chars_per_token, 2)} large />
      <Readout label="merges" value={exact(at.merges)} kind="token" />
      <Readout label="vocabulary size" value={exact(at.vocab_size)} />
      <Readout
        label="tokens for the whole text"
        value={exact(at.tokens)}
        hint={`${exact(file.corpus_chars)} characters`}
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
</style>
