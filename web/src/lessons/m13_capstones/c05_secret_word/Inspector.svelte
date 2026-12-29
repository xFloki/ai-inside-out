<!--
  Inspector: one agent's private side at one turn of a recorded match.

  Three parts, in the order things happened: the paragraph only this agent was given,
  the last message it read, and its answer, line by line, with what stayed private and
  what the others heard. The whole context is one click away.
-->
<script lang="ts">
  import {
    contextOf,
    isPublicLine,
    replyLines,
    roleOf,
    splitSystemPrompt,
    trimFormat,
    type Match,
  } from './replay';

  interface Props {
    match: Match;
    person: string;
    /** Index into match.turns of the turn to show, or -1 before the agent's first turn. */
    turnIndex: number;
    onselect: (name: string) => void;
  }

  let { match, person, turnIndex, onselect }: Props = $props();

  let showAll = $state(false);
  const turn = $derived(turnIndex >= 0 ? match.turns[turnIndex] : null);
  const context = $derived(turnIndex >= 0 ? contextOf(match, turnIndex) : null);
  const role = $derived(splitSystemPrompt(match.contexts[person]?.[0]?.content ?? '').role);
  const lastRead = $derived(trimFormat(context?.read[context.read.length - 1]?.content ?? ''));
  const lines = $derived(context?.answer ? replyLines(context.answer.content) : []);
  const whole = $derived(
    context
      ? [...context.read, ...(context.answer ? [context.answer] : [])]
      : (match.contexts[person] ?? []).slice(0, 1),
  );
  const speaker = { system: 'system prompt', user: 'the Keeper', assistant: 'its answer' };
</script>

<div class="keys" role="group" aria-label="Whose context to show">
  {#each match.setup.players as name (name)}
    <button type="button" aria-pressed={name === person} onclick={() => onselect(name)}>
      {name}
    </button>
  {/each}
</div>

<h4>Only {person} was told</h4>
<p class="msg role" class:is-lit={roleOf(match, person) === 'lit'}>{role}</p>

{#if turn && context}
  <h4>The last thing {person} read</h4>
  <p class="msg">{lastRead}</p>

  <h4>{person} answered</h4>
  {#each turn.rejected as refused, i (i)}
    <p class="refused">
      The Keeper refused “{refused.clue ?? refused.vote ?? refused.guess ?? 'nothing'}”:
      {refused.why}
    </p>
  {/each}
  <dl>
    {#each lines as line, i (i)}
      {@const heard = isPublicLine(line.label, turn.phase)}
      <div class:is-public={heard} class:is-vote={heard && turn.phase === 'vote'}>
        <dt>{line.label.toLowerCase() || 'text'}</dt>
        <dd>{line.text}</dd>
        <dd class="scope">
          {!heard ? 'private' : turn.phase === 'vote' ? 'opened at the end' : 'heard by all'}
        </dd>
      </div>
    {/each}
  </dl>
{:else}
  <p class="muted">
    {person} has not had a turn yet. So far its context holds the rules and the paragraph above.
  </p>
{/if}

<p class="meta">
  <button type="button" class="more" aria-expanded={showAll} onclick={() => (showAll = !showAll)}>
    {showAll ? 'Hide' : 'Show'} the whole context
  </button>
  {#if turn}({turn.context} messages, {turn.input_tokens} tokens){/if}
</p>
{#if showAll}
  <ol class="context">
    {#each whole as message, i (i)}
      <li>
        <span class="from">{speaker[message.role]}</span>
        <p class="msg">{message.content}</p>
      </li>
    {/each}
  </ol>
{/if}

<style>
  .keys {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 2px;
  }
  .keys button {
    min-height: 2rem;
    padding: 0;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text-2);
    font: inherit;
    cursor: pointer;
  }
  .keys button[aria-pressed='true'] {
    background: var(--text);
    border-color: var(--text);
    color: var(--surface);
    font-weight: 600;
  }
  button:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  h4 {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 400;
    line-height: 1.4;
    color: var(--text-2);
  }
  .msg {
    margin: 0;
    padding: var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .role {
    border-left: 3px solid var(--text-3);
  }
  .role.is-lit {
    border-left-color: var(--c-token);
  }
  .refused {
    margin: 0;
    padding-left: var(--sp-2);
    border-left: 3px solid var(--c-grad);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  dl {
    margin: 0;
    display: flex;
    flex-direction: column;
    gap: 3px;
  }
  dl > div {
    display: grid;
    grid-template-columns: 4rem minmax(0, 1fr) auto;
    gap: 0 var(--sp-2);
    padding: var(--sp-1) var(--sp-2);
    border: 1px dashed var(--line-strong);
    border-radius: var(--r-chip);
    font-size: var(--fs-00);
  }
  dl > .is-public {
    border: 1px solid var(--c-token);
    background: color-mix(in oklab, var(--c-token) 12%, transparent);
  }
  dl > .is-vote {
    border-color: var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 12%, transparent);
  }
  dt {
    color: var(--text-2);
  }
  dd {
    margin: 0;
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .scope {
    color: var(--text-2);
  }
  .meta,
  .muted {
    margin: 0;
    color: var(--text-2);
  }
  .meta {
    font-size: var(--fs-00);
  }
  .muted {
    font-family: var(--font-body);
    font-size: var(--fs-1);
  }
  .more {
    padding: 0;
    border: 0;
    background: none;
    color: var(--text);
    font: inherit;
    text-decoration: underline;
    text-underline-offset: 2px;
    cursor: pointer;
  }
  .context {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
  }
  .from {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
</style>
