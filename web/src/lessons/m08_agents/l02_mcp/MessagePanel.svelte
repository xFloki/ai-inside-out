<!--
  MessagePanel: what one message of a session actually contains. A JSON-RPC message is
  printed as JSON, a prompt as the chat messages the model read, a chat line as text.

    <MessagePanel event={events[shown]} index={shown} />
-->
<script lang="ts">
  import JsonBlock from './JsonBlock.svelte';
  import {
    PARTY_LABEL,
    isNotification,
    isRpc,
    isToolError,
    type ChatMessage,
    type McpEvent,
    type Rpc,
  } from './sequence';

  interface Props {
    event: McpEvent;
    /** Position in the session, from 0. Printed as "message 3". */
    index?: number;
  }

  let { event, index }: Props = $props();

  const rpc = $derived(isRpc(event) ? (event.message as Rpc) : undefined);
  const reply = $derived(event.kind === 'reply' ? (event.message as ChatMessage) : undefined);

  const what = $derived.by(() => {
    if (event.kind === 'request')
      return isNotification(event) ? 'JSON-RPC notification' : 'JSON-RPC request';
    if (event.kind === 'response') {
      if (rpc?.error) return 'JSON-RPC error';
      return isToolError(rpc) ? 'JSON-RPC result, tool error' : 'JSON-RPC result';
    }
    if (event.kind === 'prompt') return 'chat messages';
    if (event.kind === 'reply') return reply?.tool_calls?.length ? 'tool call' : 'text';
    return 'text';
  });

  const callText = (message: ChatMessage) =>
    (message.tool_calls ?? [])
      .map((call) => `${call.name}(${JSON.stringify(call.arguments)})`)
      .join('\n');
</script>

<div class="panel">
  <p class="route">
    {#if index !== undefined}<span class="n">{index + 1}</span>{/if}
    <span class="who">{PARTY_LABEL[event.from]} → {PARTY_LABEL[event.to]}</span>
    <span class="what">{what}</span>
  </p>

  {#if rpc}
    <JsonBlock value={rpc} label={`The ${what} as it crossed the pipe`} />
    {#if event.kind === 'request' && rpc.params?._meta}
      <p class="aside">
        <span class="mark" aria-hidden="true"></span><code>_meta</code> rides on every request. The server
        keeps no session.
      </p>
    {/if}
  {:else if event.kind === 'prompt'}
    <ol class="chat">
      {#each event.messages ?? [] as message, n (n)}
        <li>
          <span class="role">{message.role}</span>
          <span class="content">
            {message.tool_calls?.length ? callText(message) : message.content}
          </span>
        </li>
      {/each}
    </ol>
    {#if event.tools?.length}
      <p class="aside">
        Plus the descriptions of {event.tools.length} tools, in the model’s own tool format:
        {event.tools.join(', ')}.
      </p>
    {/if}
  {:else if reply}
    <JsonBlock value={reply} label="The model's reply, as a chat message" />
  {:else}
    <p class="said">{event.text}</p>
  {/if}
</div>

<style>
  .panel {
    min-width: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text);
  }
  .route {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: var(--sp-1) var(--sp-3);
    margin: 0 0 var(--sp-3);
    padding-bottom: var(--sp-2);
    border-bottom: 1px solid var(--line);
  }
  .n {
    display: inline-grid;
    place-items: center;
    min-width: 1.5rem;
    height: 1.5rem;
    padding: 0 0.3rem;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    font-variant-numeric: tabular-nums;
  }
  .who {
    font-weight: 600;
  }
  .what {
    color: var(--text-2);
  }
  .chat {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
  }
  .chat li {
    display: grid;
    grid-template-columns: 5.2rem minmax(0, 1fr);
    gap: var(--sp-2);
  }
  .role {
    color: var(--text-3);
  }
  .content {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    line-height: 1.5;
  }
  .aside {
    margin: var(--sp-3) 0 0;
    color: var(--text-2);
    line-height: 1.5;
  }
  .mark {
    display: inline-block;
    width: 2px;
    height: 0.9em;
    margin-right: 0.6em;
    vertical-align: -0.1em;
    background: var(--c-tool);
  }
  .aside code {
    padding: 0;
    border: 0;
    background: none;
    font: inherit;
    color: var(--text);
  }
  .said {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    overflow-wrap: anywhere;
  }
</style>
