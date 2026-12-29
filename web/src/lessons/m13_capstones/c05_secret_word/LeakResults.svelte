<!--
  The leak experiment: the same 16 deals recorded twice, once with isolated contexts and
  once with every agent's full reply forwarded to the others. Data: stats.json, leak.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';

  interface Side {
    matches: number;
    lit_votes: number;
    lit_votes_on_unlit: number;
    unlit_knew_by_round_2: number;
    unlit_second_clues: number;
    outcomes: Record<'lit_win' | 'unlit_steal' | 'unlit_escape', number>;
  }
  type Wiring = 'isolated' | 'leaky';
  let leak = $state.raw<Record<Wiring, Side> | null>(null);
  let wiring = $state<Wiring>('isolated');
  /** The other setting is only outlined once the learner has switched. */
  let compared = $state(false);
  $effect(() => {
    if (wiring === 'leaky') compared = true;
  });
  onMount(async () => {
    leak = (
      await loadData<{ leak: Record<Wiring, Side> }>('m13_capstones/c05_secret_word', 'stats')
    ).leak;
  });

  const shares = (side: Side | undefined) => {
    const of = (count: number, total: number) => (total ? count / total : 0);
    return side
      ? [
          of(side.unlit_knew_by_round_2, side.unlit_second_clues),
          of(side.lit_votes_on_unlit, side.lit_votes),
          of(side.matches - side.outcomes.lit_win, side.matches),
        ]
      : [0, 0, 0];
  };
  const LABELS = ['unlit names it', 'votes on unlit', 'unlit wins'];
  const now = $derived(shares(leak?.[wiring]));
  const other = $derived(shares(leak?.[wiring === 'isolated' ? 'leaky' : 'isolated']));
</script>

<Piece
  id="unlit-leak"
  title="One wrong field, forwarded"
  data="real"
  prompt="Switch what the agents hear. The outline then shows the other setting."
  source="lessons/m13_capstones/c05_secret_word/agents.py"
  width="text"
  grid={false}
  onreset={() => {
    wiring = 'isolated';
    compared = false;
  }}
>
  {#if leak}
    <BarList
      label="Recorded matches with {wiring === 'isolated'
        ? 'only the clue'
        : 'the whole reply'} passed on"
      items={LABELS.map((label, i) => ({ label, value: now[i] ?? 0 }))}
      kind="prob"
      max={1}
      compare={compared ? other : undefined}
      compareLabel={wiring === 'isolated' ? 'whole reply' : 'clue only'}
      format={(value) => fmtPct(value, 0)}
    />
  {/if}
  <p class="what">
    <b>Unlit names it</b>: at its second clue, its private guess is the secret word.
    <b>Votes on unlit</b>: how many of the lit players’ votes hit the right player.{#if compared}{' '}The
      outline is what happens when agents hear {wiring === 'isolated'
        ? 'the whole reply'
        : 'only the clue'}.{/if}
  </p>
  {#snippet readout()}
    <Readout label="matches per setting" value={String(leak?.[wiring].matches ?? 0)} />
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="Agents hear"
      options={[
        { value: 'isolated', label: 'the clue' },
        { value: 'leaky', label: 'the whole reply' },
      ]}
      bind:value={wiring}
    />
  {/snippet}
</Piece>

<style>
  .what {
    margin: 0.75rem 0 0;
    color: var(--text-2);
    font-size: var(--fs-0);
  }
</style>
