<!--
  McpErrors: seven requests that go wrong, each sent to the lesson's server by export.py,
  with the response it really gave. The point is the difference between a tool that
  fails (a result the model reads) and a request that is wrong (an error for the program).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout } from '@kit';
  import { loadData } from '@core/data';
  import JsonBlock from './JsonBlock.svelte';
  import { LESSON, isToolError, type SessionsFile } from './sequence';

  let file = $state<SessionsFile | null>(null);
  let failed = $state('');
  let chosen = $state(0);

  onMount(() => {
    loadData<SessionsFile>(LESSON, 'sessions')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const cases = $derived(file?.errors ?? []);
  const current = $derived(cases[chosen]);
  const toolError = $derived(isToolError(current?.response));
  const code = $derived(current?.response.error?.code);
</script>

<Piece
  id="mcp-errors"
  title="Seven ways to get it wrong"
  data="real"
  prompt="Pick “The tool fails” and compare it with “Unknown tool”. Both go wrong, but only one answer has a result."
  source="lessons/m08_agents/l02_mcp/export.py"
  grid={false}
  onreset={() => (chosen = 0)}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !current}
    <p class="status">Loading the cases…</p>
  {:else}
    <div class="layout">
      <div class="cases" role="group" aria-label="Bad requests">
        {#each cases as item, i (item.title)}
          <button
            type="button"
            class="case"
            class:is-on={i === chosen}
            aria-pressed={i === chosen}
            onclick={() => (chosen = i)}
          >
            {item.title}
          </button>
        {/each}
      </div>
      <div class="pair">
        <section>
          <h4>Host → MCP server</h4>
          <JsonBlock value={current.request} label={`The request of the case "${current.title}"`} />
        </section>
        <section>
          <h4>MCP server → Host</h4>
          <JsonBlock
            value={current.response}
            label={`The response of the case "${current.title}"`}
          />
        </section>
      </div>
    </div>
    <p class="note" aria-live="polite">{current.note}</p>
  {/if}

  {#snippet readout()}
    {#if current}
      <Readout
        label="the response is"
        value={toolError ? 'a result with isError' : `a JSON-RPC error, code ${code}`}
        kind="tool"
      />
      <Readout
        label="who it is for"
        value={toolError ? 'the model, as a tool message' : 'the program that sent it'}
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
  .layout {
    display: grid;
    grid-template-columns: 13.5rem minmax(0, 1fr);
    gap: var(--sp-4);
    align-items: start;
  }
  .cases {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
  }
  .case {
    padding: 0.4rem 0.6rem;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text-2);
    font: inherit;
    text-align: left;
    cursor: pointer;
    transition:
      background var(--t-fast) var(--ease),
      color var(--t-fast) var(--ease);
  }
  .case:hover {
    color: var(--text);
  }
  .case.is-on {
    background: var(--text);
    border-color: var(--text);
    color: var(--surface);
    font-weight: 600;
  }
  .case:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .pair {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--sp-3);
    min-width: 0;
  }
  section {
    min-width: 0;
    min-height: 20rem;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
  }
  h4 {
    margin: 0 0 var(--sp-2);
    padding-bottom: var(--sp-2);
    border-bottom: 1px solid var(--line);
    font: inherit;
    font-weight: 600;
    color: var(--text);
  }
  .note {
    margin: var(--sp-3) 0 0;
    min-height: 2.9em;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text);
    max-width: 46rem;
  }
  @media (max-width: 860px) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
    }
    .cases {
      flex-direction: row;
      flex-wrap: wrap;
    }
    .pair {
      grid-template-columns: minmax(0, 1fr);
    }
    section {
      min-height: 0;
    }
  }
</style>
