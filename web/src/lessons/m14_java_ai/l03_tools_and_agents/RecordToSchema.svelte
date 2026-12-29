<!--
  RecordToSchema: a Java record beside the JSON Schema made from it, and what happens to six sets
  of arguments a model could send.

  Data: web/public/data/m14_java_ai/l03_tools_and_agents/agent.json, written by Export.java.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, type AgentData } from './agent';

  let card = $state<AgentData['card'] | null>(null);
  let part = $state('item');
  let choice = $state('Good');

  onMount(() => {
    loadData<AgentData>(LESSON, 'agent').then((d) => (card = d.card));
  });

  const attempt = $derived(card?.attempts.find((a) => a.label === choice) ?? null);

  /** The schema as text; each line knows which record component it comes from. */
  const schema = $derived.by(() => {
    if (!card) return [];
    let owner: string | null = null;
    return JSON.stringify(card.schema, null, 2)
      .split('\n')
      .map((text) => {
        const opens = /^ {4}"(\w+)": \{/.exec(text);
        if (opens) owner = opens[1];
        const required = /^ {4}"(\w+)",?$/.exec(text);
        const line = { text, owner: required ? required[1] : owner };
        if (/^ {4}\}/.test(text)) owner = null;
        return line;
      });
  });

  const stops = $derived.by(() => {
    const at = attempt?.stoppedAt;
    return [
      { id: 'record', label: 'becomes a record?', state: at === 'record' ? 'stop' : 'pass' },
      {
        id: 'method',
        label: 'accepted by the method?',
        state: at === 'record' ? 'skip' : at === 'method' ? 'stop' : 'pass',
      },
    ];
  });
  const MARK = { pass: 'yes', stop: 'no', skip: 'not reached' } as Record<string, string>;
</script>

<Piece
  id="record-to-schema"
  title="From record to schema, and back"
  data="real"
  prompt="Pick an argument to find it in the schema. Then try the six inputs: which mistakes get past the conversion?"
  source="lessons/m14_java_ai/l03_tools_and_agents/src/main/java/aiinsideout/m14_java_ai/l03_tools_and_agents/Schemas.java"
  grid={false}
  onreset={() => {
    part = 'item';
    choice = 'Good';
  }}
>
  {#if card && attempt}
    <div class="pair">
      <section>
        <h4>Your record</h4>
        <div class="code">
          <div class="line">record {card.record}(</div>
          {#each card.components as c, i (c.name)}
            <button
              type="button"
              class="line"
              class:is-on={part === c.name}
              aria-pressed={part === c.name}
              onclick={() => (part = c.name)}
            >
              <span>@Describe("{c.description}")</span>
              <span>
                <b>{c.javaType}</b>
                {c.name}{i < card.components.length - 1 ? ',' : ''}
              </span>
            </button>
          {/each}
          <div class="line">) {'{}'}</div>
        </div>
      </section>
      <section class="schema">
        <h4>What the model gets</h4>
        <div class="code">
          {#each schema as line, i (i)}
            <div class="line" class:is-on={line.owner === part}>{line.text}</div>
          {/each}
        </div>
      </section>
      <div class="trip" aria-live="polite">
        <h4>The model asks</h4>
        <p class="mono">{card.name} {JSON.stringify(attempt.input)}</p>
        <ul>
          {#each stops as s (s.id)}
            <li class={s.state}>{s.label} <b>{MARK[s.state]}</b></li>
          {/each}
        </ul>
        <h4>{attempt.isError ? 'It gets back an error' : 'It gets back a result'}</h4>
        <p class="mono" class:is-error={attempt.isError}>{attempt.content}</p>
      </div>
    </div>
  {:else}
    <p class="loading">Loading…</p>
  {/if}
  {#snippet controls()}
    <Segmented
      label="Arguments"
      bind:value={choice}
      options={['Good', 'Wrong name', 'Wrong type', 'Missing', 'Zero', 'Extra'].map((v) => ({
        value: v,
        label: v,
      }))}
    />
  {/snippet}
</Piece>

<style>
  .pair {
    display: grid;
    gap: var(--sp-3);
  }
  @media (min-width: 800px) {
    .pair {
      grid-template-columns: 1fr 1fr;
      grid-template-rows: auto 1fr;
    }
    .schema {
      grid-column: 2;
      grid-row: 1 / 3;
    }
  }
  section {
    min-width: 0;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text-2);
  }
  .code,
  .mono {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-ligatures: none;
    line-height: 1.5;
  }
  .code {
    padding: var(--sp-2);
    background: var(--surface-sunk);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  .line {
    display: block;
    width: 100%;
    padding: 0 var(--sp-2);
    border: 0;
    border-left: 3px solid transparent;
    background: none;
    color: var(--text-2);
    font: inherit;
    text-align: left;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  button.line {
    padding-block: var(--sp-1);
    padding-left: var(--sp-4);
    white-space: normal;
    cursor: pointer;
  }
  button.line span {
    display: block;
  }
  button.line:hover {
    color: var(--text);
  }
  button.line:focus-visible {
    outline: var(--focus);
    outline-offset: -2px;
  }
  .line.is-on {
    border-left-color: var(--c-tool);
    color: var(--text);
  }
  .trip {
    min-height: 11rem;
  }
  .trip p {
    margin: 0 0 var(--sp-3);
    overflow-wrap: anywhere;
  }
  .trip .is-error {
    color: var(--c-grad);
  }
  ul {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    list-style: none;
    margin: 0 0 var(--sp-3);
    padding: 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  li {
    margin: 0;
  }
  li.pass b {
    color: var(--text);
  }
  li.stop b {
    color: var(--c-grad);
  }
  li.skip {
    color: var(--text-3);
  }
  .loading {
    margin: 0;
    min-height: 24rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
