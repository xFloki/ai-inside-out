<!--
  McpHandshake: how a connection starts, before and after protocol revision 2026-07-28.
  Left: the exchange recorded against the official SDK server speaking 2025-11-25, which
  opens with an initialize handshake. Right: the first tool call of the lesson's own
  session, which needs no opening because every request says which version it speaks.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Legend, Piece, Readout } from '@kit';
  import { loadData } from '@core/data';
  import SequenceRows from './SequenceRows.svelte';
  import MessagePanel from './MessagePanel.svelte';
  import {
    LESSON,
    describe,
    type McpEvent,
    type Party,
    type Rpc,
    type SessionsFile,
  } from './sequence';

  const LANES: readonly Party[] = ['host', 'server'];
  type Side = 'old' | 'new';

  let file = $state<SessionsFile | null>(null);
  let failed = $state('');
  let picked = $state<{ side: Side; index: number }>({ side: 'old', index: 0 });

  onMount(() => {
    loadData<SessionsFile>(LESSON, 'sessions')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const older = $derived(file?.legacy.events ?? []);
  // The tools/call request of the first recorded session, and the response with the same id.
  const newer = $derived.by<McpEvent[]>(() => {
    const events = file?.sessions[0]?.events ?? [];
    const at = events.findIndex((e) => (e.message as Rpc | undefined)?.method === 'tools/call');
    return at < 0 ? [] : events.slice(at, at + 2);
  });
  const sides = $derived({ old: older, new: newer });
  const event = $derived(sides[picked.side][picked.index]);
  /** What to notice about the picked message. The tool call reads differently on each side. */
  const note = $derived.by(() => {
    const rpc = event?.message as Rpc | undefined;
    const isCall = rpc?.method === 'tools/call';
    if (picked.side === 'old') {
      if (isCall)
        return 'Only now may the client call a tool. The request says nothing about versions: both sides have to remember what they agreed on three messages ago.';
      if (rpc?.result && !('capabilities' in rpc.result))
        return 'The result. It is only valid on this connection, because the agreement lives in the memory of the two processes.';
      return describe(older, picked.index);
    }
    return isCall
      ? 'The first message can be the tool call itself. The version and the client’s capabilities are in _meta, so any copy of the server can answer it.'
      : 'The result, marked complete, with the server’s name and version in its own _meta.';
  });

  /** Messages sent before the first tools/call. */
  const before = (events: readonly McpEvent[]) =>
    Math.max(
      0,
      events.findIndex((e) => (e.message as Rpc | undefined)?.method === 'tools/call'),
    );
</script>

<Piece
  id="mcp-handshake"
  title="Opening a connection, before and after 2026-07-28"
  data="real"
  prompt="Click tools/call in the 2026-07-28 diagram and compare it with initialize. Where did the protocol version go?"
  source="lessons/m08_agents/l02_mcp/record.py"
  grid={false}
  onreset={() => (picked = { side: 'old', index: 0 })}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading the recorded exchange…</p>
  {:else}
    <div class="sides">
      <section>
        <h4>
          Revision 2025-11-25 <span>recorded from the official SDK server ({file.legacy.sdk})</span>
        </h4>
        <SequenceRows
          label="The older protocol: initialize, its result, an initialized notification, then the tool call and its result"
          lanes={LANES}
          events={older}
          current={picked.side === 'old' ? picked.index : -1}
          selected={picked.side === 'old' ? picked.index : null}
          onpick={(index) => (picked = { side: 'old', index })}
        />
      </section>
      <section>
        <h4>
          Revision {file.protocolVersion}
          <span>the tool call of the first session, recorded from server.py</span>
        </h4>
        <SequenceRows
          label="The current protocol: the tool call and its result, with nothing before them"
          lanes={LANES}
          events={newer}
          current={picked.side === 'new' ? picked.index : -1}
          selected={picked.side === 'new' ? picked.index : null}
          onpick={(index) => (picked = { side: 'new', index })}
        />
        <p class="hint">
          No opening. The version and the client’s capabilities ride in the request itself.
        </p>
      </section>
    </div>
    {#if event}
      <div class="detail" aria-live="polite">
        <MessagePanel {event} index={picked.index} />
      </div>
      <p class="note">{note}</p>
    {/if}
  {/if}

  {#snippet readout()}
    {#if file}
      <Readout label="opening messages, 2025-11-25" value={String(before(older))} kind="tool" />
      <Readout
        label={`opening messages, ${file.protocolVersion}`}
        value={String(before(newer))}
        kind="tool"
      />
      <Legend
        items={[
          { kind: 'tool', label: 'request or notification', mark: 'line' },
          { kind: 'tool', label: 'response', mark: 'dash' },
        ]}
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
  .sides {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--sp-4);
    align-items: start;
  }
  section {
    min-width: 0;
  }
  h4 {
    margin: 0 0 var(--sp-3);
    font: inherit;
    font-weight: 600;
    color: var(--text);
  }
  h4 span {
    display: block;
    font-weight: 400;
    color: var(--text-3);
  }
  .hint {
    margin: var(--sp-3) 0 0;
    color: var(--text-2);
    line-height: 1.5;
  }
  .detail {
    margin-top: var(--sp-4);
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    min-height: 14rem;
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
  @media (max-width: 700px) {
    .sides {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
