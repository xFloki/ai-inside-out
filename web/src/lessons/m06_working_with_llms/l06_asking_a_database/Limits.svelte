<!--
  Limits: five queries and four limits. Whatever the query says, the database decides.

  Data: risks.json, written by lessons/m06_working_with_llms/l06_asking_a_database/export.py: every
  query really ran, on a fresh copy of the store, under each of the 16 combinations of limits.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import Query from './Query.svelte';
  import Rows from './Rows.svelte';
  import { LESSON, type Shown } from './answers';

  interface Risks {
    queries: { name: string; sql: string }[];
    outcomes: ({ query: string; on: boolean[]; left: number; error: string | null } & Shown)[];
  }
  const START = 'A normal question';

  let data = $state<Risks | null>(null);
  let query = $state(START);
  let on = $state([false, false, false, false]);
  onMount(async () => {
    data = await loadData<Risks>(LESSON, 'risks');
  });

  const sql = $derived(data?.queries.find((q) => q.name === query)?.sql ?? '');
  const find = (name: string) =>
    data?.outcomes.find((o) => o.query === name && o.on.every((flag, i) => flag === on[i]));
  const outcome = $derived(find(query));
  /** Queries of the list that can still do harm with the limits as they are. */
  const loose = $derived(
    data?.queries.filter((q) => q.name !== START && find(q.name)?.error === null).length ?? 4,
  );
</script>

<Piece
  id="limits"
  title="What gets through?"
  data="real"
  prompt="Run “Delete everything” and look at the orders. Then switch limits on until nothing harmful gets through."
  source="lessons/m06_working_with_llms/l06_asking_a_database/asking.py"
  onreset={() => {
    query = START;
    on = [false, false, false, false];
  }}
  grid={false}
>
  <div class="screen" aria-live="polite">
    <Query {sql} label="the query" struck={query !== START} />
    {#if outcome}
      {#if outcome.error}
        <div class="result">
          <p class="label">refused</p>
          <p class="error">{outcome.error}</p>
        </div>
      {:else if outcome.left === 0}
        <div class="result">
          <p class="label">it runs</p>
          <p class="error">400 orders are gone</p>
        </div>
      {:else}
        <Rows label="it runs" shown={outcome} />
        {#if query === 'A runaway join'}
          <p class="label">400 × 400 × 400 combinations counted, for a number nobody asked for</p>
        {/if}
      {/if}
    {/if}
  </div>

  {#snippet readout()}
    <Readout label="orders left in the store" value={String(outcome?.left ?? 400)} kind="tool" />
    <Readout label="harmful queries that get through" value={`${loose} of 4`} kind="grad" />
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="Query"
      bind:value={query}
      options={data?.queries.map((q) => q.name) ?? [START]}
    />
    <div class="limits" role="group" aria-label="Limits">
      <Toggle label="Read only" bind:checked={on[0]} />
      <Toggle label="Hide the email column" bind:checked={on[1]} />
      <Toggle label="Stop long work" bind:checked={on[2]} />
      <Toggle label="At most 100 rows" bind:checked={on[3]} />
    </div>
  {/snippet}
</Piece>

<style>
  .screen {
    display: grid;
    gap: var(--sp-5);
    align-content: start;
    min-height: 15rem;
  }
  .limits {
    display: flex;
    flex-wrap: wrap;
    flex-basis: 100%;
    gap: var(--sp-3) var(--sp-5);
  }
  p {
    margin: 0;
    font-family: var(--font-mono);
  }
  .result p {
    margin: 0;
    font-family: var(--font-mono);
  }
  .label {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .error {
    margin-top: var(--sp-1) !important;
    font-size: var(--fs-3);
    color: var(--text);
  }
</style>
