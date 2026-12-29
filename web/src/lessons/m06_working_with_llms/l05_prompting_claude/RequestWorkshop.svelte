<!--
  A request to Claude with eight problems. Each repair is a switch: turn it on and the
  part of the request it owns changes in place. The text comes from request.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { blocksOf, problemsLeft, REASONS, titleOf, type Workshop } from './workshop';

  const NAMES: Record<string, string> = {
    settings: 'settings',
    system: 'system prompt',
    user: 'your message',
    assistant: "Claude's answer, already begun",
  };

  let workshop = $state<Workshop | null>(null);
  let applied = $state<string[]>([]);
  let current = $state('role');

  onMount(async () => {
    workshop = await loadData<Workshop>('m06_working_with_llms/l05_prompting_claude', 'workshop');
  });

  const fixes = $derived(new Set(applied));
  const blocks = $derived(workshop ? blocksOf(workshop, fixes) : []);
  const left = $derived(workshop ? problemsLeft(workshop, fixes) : []);
  const refused = $derived(left.some((fix) => fix.rejected));
  const now = $derived(workshop?.fixes.find((fix) => fix.id === current));

  let request = $state<HTMLElement>();

  // Bring the lines that a repair changed into view, inside the panel only.
  $effect(() => {
    void applied;
    const span = request?.querySelector<HTMLElement>('p.is-current');
    if (!request || !span || applied.length === 0) return;
    const top = span.offsetTop;
    const seen =
      top >= request.scrollTop &&
      top + span.offsetHeight <= request.scrollTop + request.clientHeight;
    if (!seen) request.scrollTop = Math.max(0, top - 40);
  });

  function toggle(id: string) {
    current = id;
    applied = fixes.has(id) ? applied.filter((other) => other !== id) : [...applied, id];
  }
  function all() {
    applied = workshop?.fixes.map((fix) => fix.id) ?? [];
  }
  function reset() {
    applied = [];
    current = 'role';
  }
</script>

<Piece
  id="request-workshop"
  title="Repair this request"
  data="real"
  prompt="Switch on one repair at a time and watch which lines change. Which two does the API insist on?"
  source="lessons/m06_working_with_llms/l05_prompting_claude/request.py"
  width="wide"
  grid={false}
  onreset={reset}
>
  <div class="bench">
    <div class="side">
      <ul>
        {#each workshop?.fixes ?? [] as fix (fix.id)}
          <li>
            <button
              type="button"
              aria-pressed={fixes.has(fix.id)}
              class:is-current={current === fix.id}
              onclick={() => toggle(fix.id)}
            >
              <span class="box" aria-hidden="true">{fixes.has(fix.id) ? '✓' : ''}</span>
              {titleOf(fix.id)}
            </button>
          </li>
        {/each}
      </ul>
      <p class="why" aria-live="polite">
        <strong>{now && !fixes.has(current) ? `Problem: ${now.problem}.` : 'Repaired.'}</strong>
        {REASONS[current]}
      </p>
    </div>
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div class="request" bind:this={request} tabindex="0" role="region" aria-label="The request">
      {#each blocks as block (block.name)}
        <section>
          <h4>{NAMES[block.name]}</h4>
          {#each block.spans as span, i (span.fix ?? `text-${i}`)}
            <p
              class:is-bad={span.fix !== null && !fixes.has(span.fix)}
              class:is-good={span.fix !== null && fixes.has(span.fix)}
              class:is-current={span.fix === current}
            >
              {span.text}
            </p>
          {/each}
        </section>
      {/each}
    </div>
  </div>

  {#snippet readout()}
    <Readout label="the API answers" value={refused ? 'error 400' : 'accepted'} />
    <Readout label="problems left" value={`${left.length} of ${workshop?.fixes.length ?? 8}`} />
    <ul class="key">
      <li><i class="bad"></i>to repair</li>
      <li><i class="good"></i>repaired</li>
    </ul>
  {/snippet}
  {#snippet controls()}
    <Button onclick={all} disabled={left.length === 0}>Repair everything</Button>
  {/snippet}
</Piece>

<style>
  .bench {
    display: grid;
    grid-template-columns: 17rem minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  ul {
    margin: 0;
    padding: 0;
    list-style: none;
  }
  li {
    margin: 0 !important;
  }
  button[aria-pressed] {
    display: flex;
    gap: 0.6rem;
    align-items: center;
    width: 100%;
    min-height: 2.3rem;
    padding: 0.2rem 0.5rem;
    border: 0;
    border-radius: 4px;
    background: none;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    text-align: left;
    color: var(--text);
    cursor: pointer;
  }
  button[aria-pressed]:hover,
  button.is-current {
    background: color-mix(in srgb, var(--text) 9%, transparent);
  }
  button[aria-pressed]:focus-visible {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }
  .box {
    display: grid;
    flex: none;
    place-items: center;
    width: 1.1rem;
    height: 1.1rem;
    border: 1px solid var(--c-grad);
    border-radius: 3px;
    font-size: 0.8rem;
    line-height: 1;
  }
  [aria-pressed='true'] .box {
    border-color: var(--c-prob);
    color: var(--c-prob);
  }
  .why {
    min-height: 12.5em;
    margin: var(--sp-3) 0 0;
    padding: 0 0.5rem;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--text-2);
  }
  .why strong {
    display: block;
    color: var(--text);
  }
  .request {
    position: relative;
    height: 35rem;
    overflow-y: auto;
    min-width: 0;
    padding-left: var(--sp-5);
    border-left: 1px solid var(--line);
  }
  .request:focus-visible {
    outline: 2px solid var(--text);
    outline-offset: 2px;
  }
  h4 {
    margin: 0 0 0.3rem;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 400;
    color: var(--text-3);
  }
  section + section {
    margin-top: var(--sp-4);
  }
  .request p {
    max-width: none;
    margin: 0 0 0.45rem;
    padding: 0.1rem 0 0.1rem 0.7rem;
    border-left: 3px solid transparent;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.55;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  .request p.is-bad {
    border-left: 3px dashed var(--c-grad);
  }
  .request p.is-good {
    border-left-color: var(--c-prob);
  }
  .request p.is-current {
    background: color-mix(in srgb, var(--text) 7%, transparent);
  }
  .key {
    display: grid;
    gap: 0.25rem;
    align-content: center;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key li {
    display: flex;
    gap: 0.5rem;
    align-items: center;
  }
  .key i {
    height: 1rem;
    border-left: 3px solid var(--c-prob);
  }
  .key i.bad {
    border-left: 3px dashed var(--c-grad);
  }
  @media (max-width: 760px) {
    .bench {
      grid-template-columns: minmax(0, 1fr);
    }
    .why {
      min-height: 9.5em;
    }
    .request {
      height: 26rem;
      padding: var(--sp-4) 0 0;
      border-top: 1px solid var(--line);
      border-left: 0;
    }
  }
</style>
