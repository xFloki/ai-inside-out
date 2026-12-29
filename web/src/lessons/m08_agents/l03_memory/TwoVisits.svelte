<!--
  TwoVisits: long-term memory as a file. Two recorded conversations with nothing in
  common but a Markdown file. In the first the model calls `remember` and the note is
  written. The second starts from an empty context; with the switch on, the file's
  contents are in its system prompt, and with the switch off they are not.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Toggle, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, type ContextFile, type Message } from './context';

  let file = $state<ContextFile | null>(null);
  let failed = $state('');
  let withMemory = $state(true);

  onMount(() => {
    loadData<ContextFile>(LESSON, 'context')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const first = $derived(file?.visits.first ?? null);
  const second = $derived(
    file ? (withMemory ? file.visits.second : file.visits.withoutMemory) : null,
  );
  const note = $derived(first?.memoryAfter.trim() ?? '');
  // The part of the second visit's system prompt that came from the file.
  const base = $derived(file?.visits.withoutMemory.system ?? '');
  const added = $derived(second ? second.system.slice(base.length).trim() : '');
  const correct = $derived(second ? second.remembers.budget && second.remembers.size : false);

  const ROLE: Record<Message['role'], string> = {
    user: 'user',
    call: 'model calls',
    tool: 'tool result',
    assistant: 'model',
  };
</script>

<Piece
  id="two-visits"
  title="Two conversations and one file"
  data="real"
  prompt="Switch the memory file off and read the second visit again."
  source="lessons/m08_agents/l03_memory/record.py"
  grid={false}
  onreset={() => (withMemory = true)}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file || !first || !second}
    <p class="status">Loading the recorded visits…</p>
  {:else}
    <div class="visits">
      <section class="visit" aria-label="First visit">
        <h4>First visit</h4>
        <p class="what">A new context. The memory file does not exist yet.</p>
        <ol class="chat">
          {#each first.messages as message, i (i)}
            <li class={`line is-${message.role}`}>
              <span class="role">{ROLE[message.role]}</span>
              <span class="text">{message.text}</span>
            </li>
          {/each}
        </ol>
      </section>

      <section class="between" aria-label="The memory file after the first visit">
        <h4>memory.md</h4>
        <p class="what">All that is left of the first visit.</p>
        <div class="memory" class:is-off={!withMemory}>{note}</div>
        <p class="what">
          {withMemory
            ? 'Its text is copied into the next system prompt.'
            : 'Switched off: the next visit starts without it.'}
        </p>
      </section>

      <section class="visit" aria-label="Second visit">
        <h4>Second visit</h4>
        <p class="what">
          {withMemory
            ? 'A new context again. Only the note from the file is carried over.'
            : 'A new context again. Nothing from the first visit is sent.'}
        </p>
        <ol class="chat">
          <li class="line is-system">
            <span class="role">system prompt</span>
            <span class="text">
              {base}{#if added}{'\n\n'}<span class="added">{added}</span>{/if}
            </span>
          </li>
          {#each second.messages as message, i (i)}
            <li class={`line is-${message.role}`}>
              <span class="role">{ROLE[message.role]}</span>
              <span class="text">{message.text}</span>
            </li>
          {/each}
        </ol>
      </section>
    </div>
  {/if}

  {#snippet readout()}
    {#if second}
      <Readout
        label="second visit knows the budget and the size"
        value={correct ? 'yes' : 'no'}
        kind={correct ? 'prob' : 'grad'}
      />
      <Readout
        label="notes in the system prompt"
        value={added ? `${added.split('\n').filter((l) => l.startsWith('- ')).length}` : '0'}
        kind="token"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Toggle label="Give the second visit the memory file" bind:checked={withMemory} />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    min-height: 14rem;
    display: grid;
    place-items: center;
    color: var(--text-2);
  }
  .visits {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 0.7fr) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  @media (max-width: 860px) {
    .visits {
      grid-template-columns: minmax(0, 1fr);
    }
  }
  h4 {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  .what {
    margin: var(--sp-1) 0 var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.4;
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
  .line {
    --hue: var(--c-neutral);
    display: flex;
    flex-direction: column;
    gap: 2px;
    margin: 0;
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--hue);
    border-radius: 0 var(--r-chip) var(--r-chip) 0;
    background: var(--surface-raised);
    min-width: 0;
  }
  .line.is-user {
    --hue: var(--c-token);
  }
  .line.is-assistant,
  .line.is-call {
    --hue: var(--c-prob);
  }
  .line.is-tool {
    --hue: var(--c-tool);
  }
  .role {
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .text {
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .added {
    background: color-mix(in oklab, var(--c-token) 24%, transparent);
    box-shadow: 0 0 0 2px color-mix(in oklab, var(--c-token) 24%, transparent);
    border-radius: 2px;
  }
  .memory {
    margin: 0 0 var(--sp-3);
    padding: var(--sp-3);
    border: 1.5px solid var(--c-token);
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--c-token) 12%, var(--surface));
    font: inherit;
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .memory.is-off {
    border-style: dashed;
    border-color: var(--text-3);
    background: transparent;
    color: var(--text-3);
    text-decoration: line-through;
  }
</style>
