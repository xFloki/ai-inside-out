<!--
  Five switches build a prompt. For each of the 32 combinations the answers of a
  real model to the same 40 messages were recorded, so every switch shows what it
  changes: the text of the prompt, how many answers a program can use, how many
  are right, and what the model was about to say for the message you pick.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Button, Piece, Readout, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import {
    buildPrompt,
    variantKey,
    type Grid,
    type PartId,
    type Parts,
    type Verdict,
  } from './grid';

  const LESSON = 'm06_working_with_llms/l01_prompting';
  const SWITCHES: PartId[] = ['role', 'instruction', 'definitions', 'format', 'examples'];
  const START: Parts = {
    role: false,
    instruction: true,
    definitions: false,
    format: false,
    examples: false,
  };
  /** "The box arrived crushed and one of the mugs is broken." The message the page works through. */
  const START_MESSAGE = 12;
  const VERDICT: Record<Verdict, string> = {
    correct: 'usable and right',
    wrong: 'usable, wrong queue',
    unusable: 'not usable',
  };

  let grid = $state<Grid | null>(null);
  let parts = $state<Parts>({ ...START });
  let selected = $state(START_MESSAGE);
  let kept = $state<string | null>(null);

  onMount(async () => {
    grid = await loadData<Grid>(LESSON, 'grid');
  });

  const key = $derived(variantKey(parts));
  const variant = $derived(grid?.variants[key] ?? null);
  const keptVariant = $derived(kept !== null ? (grid?.variants[kept] ?? null) : null);
  const ticket = $derived(grid?.tickets[selected] ?? null);
  const row = $derived(variant?.rows[selected] ?? null);
  const blocks = $derived(grid && ticket ? buildPrompt(grid, parts, ticket.text) : []);
  const partLabel = (id: string) =>
    id === 'message' ? 'Message' : (grid?.parts.find((p) => p.id === id)?.label ?? id);
  const nameOf = (k: string) => (k === 'bare' ? 'the bare message' : k.replaceAll('+', ' + '));

  function move(event: KeyboardEvent, index: number) {
    const step = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 10, ArrowUp: -10 }[event.key];
    if (!step) return;
    event.preventDefault();
    selected = Math.min(39, Math.max(0, index + step));
    const cells = (event.currentTarget as HTMLElement).closest('.answers')!;
    (cells.querySelectorAll('button')[selected] as HTMLElement | undefined)?.focus();
  }

  function reset() {
    parts = { ...START };
    selected = START_MESSAGE;
    kept = null;
  }
</script>

<Piece
  id="prompt-lab"
  title="One model, 40 messages, your prompt"
  data="real"
  prompt="Switch on Format rule, then Definitions. Watch the usable answers first, then the right ones."
  source="lessons/m06_working_with_llms/l01_prompting/record.py"
  grid={false}
  onreset={reset}
>
  <div class="lab">
    <section class="col" aria-label="The prompt">
      <h4>
        The prompt {#if variant}<span>about {variant.prompt_tokens} tokens</span>{/if}
      </h4>
      <!-- Scrolls on a phone, so the switches below it stay where they are. -->
      <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
      <div class="prompt" role="region" aria-label="Text of the prompt" tabindex="0">
        {#each [...SWITCHES, 'message'] as id (id)}
          {@const texts = blocks.filter((block) => block.part === id)}
          <div class="block is-{id}" class:is-off={texts.length === 0}>
            <span class="from">{partLabel(id)}</span>
            <div>
              {#each texts as block, i (i)}<p>{block.text}</p>{:else}<p>off</p>{/each}
            </div>
          </div>
        {/each}
      </div>
    </section>

    <section class="col" aria-label="What the model answered">
      <h4>40 recorded answers <span>one mark per message, by its true queue</span></h4>
      <div class="answers">
        {#each grid?.labels ?? [] as label, q (label)}
          <span class="queue">{label}</span>
          <div class="marks">
            {#each variant?.rows.slice(q * 10, q * 10 + 10) ?? [] as r, i (i)}
              {@const index = q * 10 + i}
              <button
                type="button"
                class="mark is-{r.verdict}"
                class:is-selected={index === selected}
                tabindex={index === selected ? 0 : -1}
                aria-pressed={index === selected}
                aria-label={`Message ${index + 1}: ${grid!.tickets[index].text} ${VERDICT[r.verdict]}`}
                title={grid!.tickets[index].text}
                onclick={() => (selected = index)}
                onkeydown={(event) => move(event, index)}
              ></button>
            {/each}
          </div>
        {/each}
      </div>
      <ul class="key">
        <li><i class="mark is-correct"></i>right queue</li>
        <li><i class="mark is-wrong"></i>wrong queue</li>
        <li><i class="mark is-unusable"></i>not a queue name</li>
      </ul>

      {#if ticket && row}
        <div class="one" aria-live="polite">
          <p class="msg">
            <span class="who">message</span>{ticket.text}
          </p>
          <p class="msg">
            <span class="who">answer</span><span class="out">
              {row.output}{row.truncated ? '…' : ''}<em>{VERDICT[row.verdict]}</em>
            </span>
          </p>
        </div>
        <h4>First token <span>probability of the most likely ones</span></h4>
        <BarList
          label="The model's most likely first tokens for this message"
          items={row.first_tokens.slice(0, 5).map((t) => ({ label: t.token, value: t.p }))}
          kind="prob"
          max={1}
          showWhitespace
        />
      {/if}
    </section>
  </div>

  {#snippet readout()}
    <Readout label="usable" hint="of 40" value={String(variant?.usable ?? 0)} large />
    <Readout label="right" hint="of 40" value={String(variant?.correct ?? 0)} large />
    {#if keptVariant && kept !== null}
      <p class="kept">
        kept: {nameOf(kept)}
        <b>{keptVariant.usable} usable, {keptVariant.correct} right</b>
      </p>
    {/if}
  {/snippet}

  {#snippet controls()}
    {#each SWITCHES as id (id)}
      <Toggle label={partLabel(id)} bind:checked={parts[id]} />
    {/each}
    <Button variant="quiet" onclick={() => (kept = key)}>Keep to compare</Button>
  {/snippet}
</Piece>

<style>
  .lab {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: var(--sp-5);
  }
  .col {
    display: grid;
    align-content: start;
    gap: var(--sp-3);
    min-width: 0;
  }
  h4 {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 500;
    letter-spacing: 0;
    color: var(--text);
  }
  h4 span {
    margin-left: var(--sp-2);
    color: var(--text-3);
    font-weight: 400;
  }
  .prompt {
    display: grid;
    align-content: start;
    min-height: 35rem;
  }
  .block {
    display: grid;
    grid-template-columns: 6.2rem minmax(0, 1fr);
    gap: var(--sp-3);
    padding: 0.3rem var(--sp-3);
    border-left: 2px solid var(--text-3);
    margin-bottom: 0.2rem;
  }
  .block p + p {
    margin-top: 0.4rem;
  }
  .block.is-off {
    border-left-color: var(--line);
  }
  .block.is-off p {
    color: var(--text-3);
  }
  .block p {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  .block.is-message p {
    color: var(--c-token);
  }
  .from {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-3);
  }

  .answers {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 0.4rem var(--sp-3);
    align-items: center;
  }
  .queue,
  .who {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .marks {
    display: grid;
    grid-template-columns: repeat(10, minmax(0, 1.9rem));
    gap: 0.2rem;
  }
  .mark {
    display: block;
    width: 100%;
    aspect-ratio: 1;
    padding: 0;
    border-radius: 4px;
    border: 1.5px solid transparent;
    background: none;
    cursor: pointer;
  }
  .mark.is-correct {
    background: var(--text-2);
  }
  .mark.is-wrong {
    background: linear-gradient(
      to top right,
      var(--c-grad) 0 50%,
      color-mix(in oklab, var(--c-grad) 30%, var(--surface)) 50% 100%
    );
  }
  .mark.is-unusable {
    border-color: var(--text-3);
    border-style: dashed;
  }
  .mark.is-selected {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }
  .mark:focus-visible {
    outline: 3px solid var(--text);
    outline-offset: 1px;
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    gap: 0.2rem var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key li {
    display: flex;
    align-items: center;
    gap: 0.45em;
    margin: 0;
  }
  .key .mark {
    width: 0.75rem;
    border-radius: 2px;
    cursor: default;
  }

  .one {
    display: grid;
    align-content: start;
    gap: var(--sp-2);
    min-height: 6.6rem;
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  .msg {
    margin: 0;
    display: grid;
    grid-template-columns: 4.5rem minmax(0, 1fr);
    gap: var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.45;
    color: var(--text);
  }
  .out {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .out em {
    display: block;
    font-style: normal;
    color: var(--text-3);
  }
  .kept {
    margin: 0;
    display: grid;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .kept b {
    font-weight: 500;
    color: var(--text);
  }

  @media (max-width: 760px) {
    .lab {
      grid-template-columns: minmax(0, 1fr);
    }
    /* Results first on a phone: the switches change them, and the prompt can be long. */
    .col:first-child {
      order: 2;
    }
    .prompt {
      min-height: 0;
      height: 15rem;
      overflow-y: auto;
    }
    .block {
      grid-template-columns: minmax(0, 1fr);
      gap: 0;
    }
    .block.is-off {
      grid-template-columns: auto auto;
      justify-content: start;
      gap: var(--sp-2);
    }
  }
</style>
