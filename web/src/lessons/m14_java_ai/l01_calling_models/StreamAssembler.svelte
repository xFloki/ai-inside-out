<!--
  StreamAssembler: one streamed reply, event by event.

  The learner plays the server-sent events of a real streamed response from the lesson's Java
  code and watches which events carry text, and where the stop reason and the token count arrive.

  Data: web/public/data/m14_java_ai/l01_calling_models/wire.json, written by Export.java.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Readout, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import { compact } from '@lessons/m14_java_ai/_shared/wire';
  import { deltaText, type StreamEvent, type Wire } from './wire-data';

  const LESSON = 'm14_java_ai/l01_calling_models';
  /** How many events the log shows at once. */
  const WINDOW = 5;

  let events = $state<StreamEvent[]>([]);
  // The timeline needs the number of events, so it is created when the data arrives.
  let tl = $state<Timeline | null>(null);

  onMount(() => {
    loadData<Wire>(LESSON, 'wire').then((wire) => {
      events = wire.stream.events;
      tl = new Timeline({ duration: events.length * 0.4, steps: events.length });
    });
    return () => tl?.destroy();
  });

  const index = $derived(tl?.step ?? 0);
  const current = $derived(events[index]);
  const shown = $derived(
    events.slice(Math.max(0, index - WINDOW + 1), index + 1).map((event, i, list) => ({
      event,
      n: index - list.length + 1 + i,
    })),
  );
  const pieces = $derived(
    events
      .slice(0, index + 1)
      .map(deltaText)
      .filter(Boolean),
  );
  const usage = $derived.by(() => {
    let input: number | null = null;
    let output: number | null = null;
    let stop: string | null = null;
    for (const event of events.slice(0, index + 1)) {
      const data = event.data as {
        message?: { usage?: { input_tokens?: number } };
        usage?: { output_tokens?: number };
        delta?: { stop_reason?: string };
      };
      input = data.message?.usage?.input_tokens ?? input;
      if (event.event === 'message_delta') {
        output = data.usage?.output_tokens ?? output;
        stop = data.delta?.stop_reason ?? stop;
      }
    }
    return { input, output, stop };
  });

  /** The payload without its "type" field, which repeats the event name. */
  function payload(event: StreamEvent): string {
    const { type: _type, ...rest } = event.data;
    return compact(rest);
  }
</script>

<Piece
  id="stream-assembler"
  title="A streamed reply, event by event"
  data="real"
  prompt="Press play. Then step back to the last three events and find where the stop reason arrives."
  source="lessons/m14_java_ai/l01_calling_models/src/main/java/aiinsideout/m14_java_ai/l01_calling_models/Export.java"
  width="text"
  grid={false}
  onreset={() => tl?.reset()}
>
  {#if tl && current}
    <Scene timeline={tl} speeds>
      {#snippet children()}
        <div class="stream">
          <section aria-label="The events received so far">
            <h4>Events on the wire</h4>
            <ol class="log">
              {#each shown as row (row.n)}
                <li
                  class:is-current={row.n === index}
                  class:is-whole={row.event.event === 'message_delta'}
                  class:has-text={deltaText(row.event) !== ''}
                >
                  <span class="n">{row.n + 1}</span>
                  <span class="name">event: {row.event.event}</span>
                  <span class="data">data: {payload(row.event)}</span>
                </li>
              {/each}
            </ol>
          </section>
          <section aria-label="The text assembled so far">
            <h4>What your code has so far</h4>
            <p class="text" aria-live="off">
              {#each pieces as piece, i (i)}<span
                  class:is-latest={i === pieces.length - 1 && deltaText(current) !== ''}
                >
                  {piece}
                </span>{/each}{#if pieces.length === 0}<span class="empty">no text yet</span>{/if}
            </p>
          </section>
        </div>
      {/snippet}
      {#snippet caption()}
        {#if current.event === 'message_start'}
          The stream opens with the message's id and the input token count. No text yet.
        {:else if current.event === 'content_block_start'}
          A text block opens, empty. The scripted server cuts its answer one word per delta; a real
          API sends pieces of any size.
        {:else if current.event === 'content_block_delta'}
          A delta carries the next piece of text. Your code appends it and can show it at once.
        {:else if current.event === 'content_block_stop'}
          The text block is complete.
        {:else if current.event === 'message_delta'}
          Only now do the stop reason and the output token count arrive.
        {:else}
          The stream ends. The pieces add up to the same message a plain request returns.
        {/if}
      {/snippet}
    </Scene>
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet readout()}
    <Readout label="events" value={`${index + 1} / ${events.length}`} />
    <Readout label="text pieces" value={String(pieces.length)} kind="prob" />
    <Readout
      label="input tokens"
      value={usage.input === null ? '–' : String(usage.input)}
      kind="token"
    />
    <Readout
      label="final output tokens"
      value={usage.output === null ? '–' : String(usage.output)}
      kind="prob"
    />
    <Readout label="stop reason" value={usage.stop ?? '–'} />
  {/snippet}
</Piece>

<style>
  .stream {
    display: grid;
    gap: var(--sp-4);
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text-2);
  }
  .log {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: var(--sp-1);
    min-height: 17.5rem;
    align-content: start;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.45;
  }
  .log li {
    display: grid;
    grid-template-columns: 2.2em minmax(0, 1fr);
    column-gap: var(--sp-2);
    padding: var(--sp-1) var(--sp-2);
    border-left: 3px solid var(--line);
    color: var(--text-2);
    overflow-wrap: anywhere;
  }
  .log li.has-text {
    border-left-color: var(--c-prob);
  }
  .log li.is-current {
    color: var(--text);
    background: var(--surface-raised);
  }
  .n {
    grid-row: span 2;
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .data {
    grid-column: 2;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .log li.is-current .data,
  .log li.is-whole .data {
    display: block;
  }
  .log {
    font-variant-ligatures: none;
  }
  .text {
    margin: 0;
    min-height: 4.5rem;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text);
    white-space: pre-wrap;
  }
  @media (max-width: 600px) {
    .log {
      min-height: 23rem;
    }
    .text {
      min-height: 7.5rem;
    }
  }
  .text .is-latest {
    box-shadow: inset 0 -2px 0 var(--c-prob);
  }
  .empty {
    color: var(--text-3);
  }
  .loading {
    margin: 0;
    min-height: 14rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
