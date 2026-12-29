<!--
  McpConsole: send one line to the server and read what comes back, byte for byte. A switch adds a
  leftover print to the tool, which lands on the same connection as the answers.

  Data: web/public/data/m14_java_ai/l04_mcp_server/console.json, written by Export.java.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Goal, Piece, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import {
    LESSON,
    outcome,
    splitMeta,
    wireLines,
    type ConsoleData,
    type Mode,
    type Recorded,
  } from './mcp';

  const LABELS: Record<string, string> = {
    list: 'What tools do you have?',
    call: 'Price of 2 ice cores',
    typo: 'A misspelled item',
    overflow: 'Two billion ice cores',
    hidden: 'A method not exposed',
    'old-client': 'An older client',
    notification: 'A notification',
    'not-json': 'Not JSON',
  };

  let messages = $state<Recorded[]>([]);
  let chosen = $state('call');
  let mode = $state<Mode>('guarded');

  onMount(() => {
    loadData<ConsoleData>(LESSON, 'console').then((d) => (messages = d.messages));
  });

  const sent = $derived(messages.find((m) => m.name === chosen) ?? null);
  const written = $derived(sent?.written[mode] ?? { wire: '', log: '' });
  const lines = $derived(wireLines(written.wire));
  const effect = $derived(outcome(written.wire));
</script>

{#snippet bytes(text: string)}
  {#each splitMeta(text) as part, i (i)}<span class:is-meta={part.meta}>{part.text}</span>{/each}
{/snippet}

<Piece
  id="mcp-console"
  title="One line in, one line out"
  data="real"
  prompt="Send each message once. Then go back to “Price of 2 ice cores” and let the tool print to System.out."
  source="lessons/m14_java_ai/l04_mcp_server/src/main/java/aiinsideout/m14_java_ai/l04_mcp_server/McpServer.java"
  grid={false}
  onreset={() => {
    chosen = 'call';
    mode = 'guarded';
  }}
>
  {#if sent}
    <div class="console">
      <div class="switch">
        <Segmented
          label="The price tool prints"
          bind:value={mode}
          options={[
            { value: 'guarded', label: 'to the log' },
            { value: 'println', label: 'println to System.out' },
            { value: 'print', label: 'print to System.out' },
          ]}
        />
      </div>
      <div class="menu" role="group" aria-label="Message to send">
        <h4>Send</h4>
        {#each messages as m (m.name)}
          <button type="button" aria-pressed={m.name === chosen} onclick={() => (chosen = m.name)}>
            {LABELS[m.name]}
          </button>
        {/each}
      </div>
      <div class="streams" aria-live="polite">
        <section>
          <h4>Client writes to System.in</h4>
          <p class="line is-sent">{@render bytes(sent.line)}</p>
        </section>
        <section>
          <h4>Client reads from System.out</h4>
          {#each lines as line, i (i)}
            <p class="line" class:is-stray={!line.message}>{@render bytes(line.text)}</p>
          {:else}
            <p class="line is-empty">(no line)</p>
          {/each}
        </section>
        <section>
          <h4>Log on System.err</h4>
          <p class="line is-log" class:is-empty={!written.log}>{written.log || '(nothing)'}</p>
        </section>
        <div class="effect {effect.kind}">
          <h4>{effect.title}</h4>
          <p class:mono={effect.quoted}>{effect.detail}</p>
        </div>
      </div>
    </div>
  {:else}
    <p class="loading">Loading…</p>
  {/if}
  {#snippet readout()}
    <Goal
      id="lose-an-answer"
      label="Make an answer get lost, although the server sent it."
      met={effect.kind === 'lost'}
      success="One print without a line end was enough."
    />
  {/snippet}
</Piece>

<style>
  .console {
    display: grid;
    gap: var(--sp-3);
  }
  @media (min-width: 800px) {
    .console {
      grid-template-columns: 13rem minmax(0, 1fr);
    }
    .streams {
      min-height: 25rem;
    }
  }
  .switch {
    grid-column: 1 / -1;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text-2);
  }
  .menu {
    display: flex;
    flex-wrap: wrap;
    align-content: start;
    gap: var(--sp-1);
  }
  .menu h4 {
    width: 100%;
  }
  .menu button {
    padding: var(--sp-1) var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: none;
    color: var(--text-2);
    font: inherit;
    font-size: var(--fs-0);
    text-align: left;
    cursor: pointer;
  }
  @media (min-width: 800px) {
    .menu button {
      width: 100%;
    }
  }
  .menu button:hover {
    color: var(--text);
  }
  .menu button:focus-visible {
    outline: var(--focus);
  }
  .menu button[aria-pressed='true'] {
    border-color: var(--text);
    color: var(--text);
    background: var(--surface-sunk);
  }
  .streams {
    display: grid;
    align-content: start;
    gap: var(--sp-3);
    min-width: 0;
  }
  .line {
    margin: 0 0 var(--sp-1);
    padding: var(--sp-2);
    border: 1px solid var(--line);
    border-left: 3px solid var(--c-prob);
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-ligatures: none;
    line-height: 1.5;
    white-space: pre-line;
    overflow-wrap: anywhere;
  }
  .is-meta {
    color: var(--text-2);
  }
  .line.is-sent {
    border-left-color: var(--c-token);
  }
  .line.is-log {
    border-left-color: var(--line-strong);
    white-space: pre-line;
  }
  .line.is-stray {
    border-left-color: var(--c-grad);
    word-break: break-all;
  }
  .line.is-empty {
    border-left-color: var(--line);
    color: var(--text-2);
  }
  .effect {
    padding-left: var(--sp-3);
    border-left: 3px solid var(--c-prob);
  }
  .effect h4 {
    margin-bottom: var(--sp-1);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .effect p {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    overflow-wrap: anywhere;
  }
  .effect .mono {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .effect.lost,
  .effect.tool-error,
  .effect.protocol-error {
    border-left-color: var(--c-grad);
  }
  .effect.silence {
    border-left-color: var(--line);
  }
  .loading {
    margin: 0;
    min-height: 30rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
