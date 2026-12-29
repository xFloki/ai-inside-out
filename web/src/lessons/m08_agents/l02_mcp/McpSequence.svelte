<!--
  McpSequence: a recorded session between you, a model, a host application and an MCP
  server, as a sequence diagram that plays one message per step. The panel beside it
  prints the message the scene is at (or the one you click): the real JSON-RPC that
  crossed the pipe, or the chat messages the model read.

  Everything comes from sessions.json, written by the lesson's export.py from runs
  recorded with record.py.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import { Piece, Scene, Segmented, Readout, Legend, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import SequenceRows from './SequenceRows.svelte';
  import MessagePanel from './MessagePanel.svelte';
  import {
    LESSON,
    describe,
    newest,
    tally,
    travel,
    type Party,
    type SessionsFile,
  } from './sequence';

  const ID = 'mcp-sequence';
  const STEP_SECONDS = 1.1;
  const LANES: readonly Party[] = ['user', 'model', 'host', 'server'];
  const SHORT: Record<string, string> = {
    price: 'Price',
    revenue: 'Revenue',
    unknown_product: 'Tool error',
    attached_resource: 'Resource',
  };

  let file = $state<SessionsFile | null>(null);
  let failed = $state('');
  let chosen = $state('price');
  let picked = $state<number | null>(null);

  onMount(() => {
    loadData<SessionsFile>(LESSON, 'sessions')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const session = $derived(file?.sessions.find((s) => s.id === chosen) ?? null);
  const events = $derived(session?.events ?? []);
  // One step per message. A new session gets a new clock (and the Scene is rebuilt around it).
  const tl = $derived(
    new Timeline({
      duration: Math.max(1, events.length) * STEP_SECONDS,
      steps: Math.max(1, events.length),
    }),
  );

  const shown = $derived(newest(tl.step, tl.stepT, tl.atEnd, events.length));
  const index = $derived(picked ?? shown);
  const counts = $derived(tally(events, shown));
  const options = $derived(
    (file?.sessions ?? []).map((s) => ({ value: s.id, label: SHORT[s.id] ?? s.title })),
  );
  const subs = $derived<Partial<Record<Party, string>>>({
    model: file ? file.model.split('/')[1] : '',
    host: 'MCP client inside',
    server: 'bike shop',
  });

  // Moving the scene lets go of a clicked message, so the panel follows the scene again.
  $effect(() => {
    void shown;
    untrack(() => (picked = null));
  });

  function reset() {
    chosen = 'price';
    picked = null;
    tl.reset();
  }
</script>

<Piece
  id={ID}
  title="One question, every message"
  data="real"
  prompt="Press play, or step with the arrow keys. Stop on tools/call and read the JSON: which party wrote it?"
  source="lessons/m08_agents/l02_mcp/record.py"
  grid={false}
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !session}
    <p class="status">Loading the recorded sessions…</p>
  {:else}
    {#key tl}
      <Scene timeline={tl} ready={file !== null} speeds>
        {#snippet children()}
          <div class="layout">
            <SequenceRows
              label={`Sequence diagram of the session "${session.title}": ${events.length} messages between you, the model, the host and the MCP server`}
              lanes={LANES}
              {subs}
              {events}
              progress={(i) => travel(i, tl.step, tl.stepT, tl.atEnd)}
              current={shown}
              bind:selected={picked}
              bands={[
                { from: 'model', to: 'host', label: 'chat messages', short: 'chat', kind: 'token' },
                { from: 'host', to: 'server', label: 'MCP: JSON-RPC', short: 'MCP', kind: 'tool' },
              ]}
            />
            <div class="detail" aria-live="polite">
              {#if index >= 0}
                <MessagePanel event={events[index]} {index} />
              {:else}
                <p class="intro-title">{session.title}</p>
                <p class="intro">
                  You are about to ask: “{events[0].text}” The model is {file?.model}, running on {file?.hardware}.
                  The server is a separate process that knows the shop’s prices and orders.
                </p>
                <p class="intro">
                  Every message will be printed here: the JSON-RPC exactly as it was sent, and the
                  chat messages the host builds for the model.
                </p>
              {/if}
            </div>
          </div>
        {/snippet}
        {#snippet caption()}
          {#if index >= 0}
            {describe(events, index)}
          {:else}
            {session.note}
          {/if}
        {/snippet}
        {#snippet position()}
          <span class="where">message {Math.max(0, shown + 1)}/{events.length}</span>
        {/snippet}
      </Scene>
    {/key}
  {/if}

  {#snippet readout()}
    <Readout label="MCP messages so far" value={String(counts.rpc)} kind="tool" />
    <Readout label="prompts sent to the model" value={String(counts.model)} kind="token" />
    <Legend
      items={[
        { kind: 'token', label: 'text for a person or a model', mark: 'line' },
        { kind: 'prob', label: 'written by the model', mark: 'line' },
        { kind: 'tool', label: 'MCP request', mark: 'line' },
        { kind: 'tool', label: 'MCP response', mark: 'dash' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Recorded session" bind:value={chosen} {options} />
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
    grid-template-columns: minmax(0, 1.12fr) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .detail {
    min-width: 0;
    height: 32rem;
    overflow-y: auto;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
  }
  .intro-title {
    margin: 0 0 var(--sp-3);
    font-weight: 600;
  }
  .intro {
    margin: 0 0 var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text-2);
  }
  .where {
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }
  /* The captured frame is 1280 by 720: a slightly shorter panel keeps the readouts in it. */
  :global(html.is-capture) .detail {
    height: 29rem;
  }
  @media (max-width: 820px) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-4);
    }
    .detail {
      height: 26rem;
    }
  }
</style>
