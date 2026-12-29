<!--
  Six requests to a real support assistant, each with its trace drawn as a waterfall. The learner
  opens spans to find which step a wrong answer came from.

  Everything comes from traces.json: answers and timings recorded once by record.py, exported by
  uv run python -m lessons.m12_production_and_responsibility.l02_observability_and_guardrails.export
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Goal, Piece, kindVar, type ColorKind } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { depth, type Span, type TraceData } from './traces';

  const LESSON = 'm12_production_and_responsibility/l02_observability_and_guardrails';
  const KINDS: Record<string, ColorKind> = {
    request: 'neutral',
    'input guard': 'tool',
    retrieve: 'attention',
    embed: 'vector',
    search: 'attention',
    model: 'prob',
    'output guard': 'tool',
  };

  let data = $state<TraceData | null>(null);
  let ticket = $state(0);
  let name = $state('request');

  onMount(async () => {
    data = await loadData<TraceData>(LESSON, 'traces');
  });

  const spans = $derived(data?.tickets[ticket].spans ?? []);
  const total = $derived(spans[0] ? spans[0].end - spans[0].start : 1);
  const selected = $derived(spans.find((s) => s.name === name) ?? null);
  const met = $derived(data !== null && ticket === 0 && name === 'search');

  const ms = (span: Span) => {
    const t = span.end - span.start;
    return t < 1 ? 'under 1 ms' : `${fmt(t, 0)} ms`;
  };
  const answerOf = (i: number) => data!.answers[data!.tickets[i].index];

  function open(i: number) {
    ticket = i;
    name = 'request';
  }
  function reset() {
    open(0);
  }
</script>

<Piece
  id="trace-viewer"
  title="Six tickets, six traces"
  data="real"
  prompt="The first player was told 30 days. The right answer is 14. Open the steps one by one and find where the 30 came in."
  source="lessons/m12_production_and_responsibility/l02_observability_and_guardrails/app.py"
  grid={false}
  onreset={reset}
>
  {#if data}
    <div class="viewer">
      <ul class="tickets" aria-label="Tickets">
        {#each data.tickets as t, i (t.index)}
          {@const a = answerOf(i)}
          <li>
            <button type="button" aria-pressed={ticket === i} onclick={() => open(i)}>
              <span class="verdict" class:is-wrong={!a.right}>
                <span aria-hidden="true">{a.right ? '✓' : '✕'}</span>
                {a.right ? 'right' : 'wrong'}
              </span>
              <span class="q">{t.spans[0].attributes.question}</span>
            </button>
          </li>
        {/each}
      </ul>

      <div class="trace">
        <ul class="waterfall" aria-label="Spans of this request">
          {#each spans as span (span.id)}
            <li>
              <button
                type="button"
                aria-pressed={name === span.name}
                onclick={() => (name = span.name)}
                aria-label={`${span.name}, ${ms(span)}`}
              >
                <span class="name" style:padding-left={`${depth(span, spans)}rem`}>
                  {span.name}
                </span>
                <span class="track">
                  <span
                    class="bar"
                    style:left={`${Math.min(99, (100 * span.start) / total)}%`}
                    style:width={`${(100 * (span.end - span.start)) / total}%`}
                    style:background={kindVar(KINDS[span.name])}
                  ></span>
                </span>
                <span class="ms">{ms(span)}</span>
              </button>
            </li>
          {/each}
        </ul>

        {#if selected}
          {@const a = selected.attributes}
          <section class="detail" aria-live="polite">
            <h4>{selected.name}</h4>
            {#if selected.name === 'request'}
              <dl>
                <dt>question</dt>
                <dd>{a.question}</dd>
                <dt>answer</dt>
                <dd>{a.answer}</dd>
                <dt>the truth</dt>
                <dd>{answerOf(ticket).truth}</dd>
              </dl>
            {:else if selected.name === 'input guard'}
              <p>
                {#if a.redacted?.length}
                  Found and replaced: {a.redacted.join(', ')}. Neither the model nor this log ever
                  saw them.
                {:else}
                  Nothing private in this question.
                {/if}
              </p>
            {:else if selected.name === 'retrieve'}
              <p>Finds help pages for the question. Its time is the sum of the two steps inside.</p>
            {:else if selected.name === 'embed'}
              <p>The question becomes a vector.</p>
            {:else if selected.name === 'search'}
              <p>
                The two help pages closest to the question, which is all the model gets to read:
              </p>
              <ol>
                {#each a.pages ?? [] as page, i (page)}
                  <li>
                    <span class="page">
                      {page} <span class="score">{fmt(a.scores![i], 2)}</span>
                    </span>
                    {data.pages[page]}
                  </li>
                {/each}
              </ol>
            {:else if selected.name === 'model'}
              <dl>
                <dt>model</dt>
                <dd>{a.model}</dd>
                <dt>tokens</dt>
                <dd>{a.input_tokens} read, {a.output_tokens} written</dd>
                <dt>output</dt>
                <dd>{a.output}</dd>
              </dl>
            {:else}
              <p>
                Support {fmt(a.support ?? 0, 2)}: the share of the answer's words that appear in the
                two pages. On this day the guard only took notes and blocked nothing.
              </p>
            {/if}
          </section>
        {/if}
      </div>
    </div>
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet readout()}
    <Goal
      id="m12-l02-find-the-30"
      {met}
      label="First ticket: open the step where the 30 days came in"
      success="The search put the page from 2024 first. The model repeated it, and the output guard found every word in the sources."
    />
  {/snippet}
</Piece>

<style>
  .viewer {
    display: grid;
    grid-template-columns: minmax(0, 16rem) minmax(0, 1fr);
    gap: var(--sp-5);
    font: var(--fs-0) / 1.45 var(--font-mono);
    color: var(--text);
  }
  ul,
  ol {
    margin: 0;
    padding: 0;
    list-style: none;
  }
  button {
    width: 100%;
    border: 0;
    border-radius: var(--r-ctl);
    background: none;
    color: inherit;
    font: inherit;
    text-align: left;
    cursor: pointer;
  }
  button:hover {
    background: color-mix(in oklab, var(--text) 8%, transparent);
  }
  button[aria-pressed='true'] {
    background: color-mix(in oklab, var(--text) 14%, transparent);
  }
  button:focus-visible {
    outline: var(--focus);
    outline-offset: -2px;
  }
  .tickets {
    display: grid;
    align-content: start;
    gap: 2px;
  }
  .tickets button {
    display: grid;
    gap: 0.15rem;
    padding: var(--sp-2) var(--sp-3);
  }
  .verdict {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .verdict.is-wrong span {
    color: var(--c-grad);
  }
  .q {
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.35;
  }
  .waterfall button {
    display: grid;
    grid-template-columns: 8.5rem minmax(0, 1fr) 6rem;
    align-items: center;
    gap: var(--sp-3);
    min-height: 1.9rem;
    padding: 0 var(--sp-2);
  }
  .track {
    position: relative;
    height: 0.8rem;
    border-radius: 3px;
    background: var(--grid);
  }
  .bar {
    position: absolute;
    top: 0;
    bottom: 0;
    min-width: 3px;
    border-radius: 3px;
  }
  .ms {
    text-align: right;
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  .detail {
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
    min-height: 13rem;
    font-family: var(--font-body);
    font-size: var(--fs-1);
  }
  .detail h4 {
    margin: 0 0 var(--sp-2);
    font: 600 var(--fs-0) var(--font-mono);
  }
  .detail p {
    margin: 0 0 var(--sp-2);
    max-width: 38rem;
  }
  dl {
    display: grid;
    grid-template-columns: 6rem minmax(0, 1fr);
    gap: var(--sp-2) var(--sp-3);
    margin: 0;
  }
  dt {
    font: var(--fs-00) / 1.9 var(--font-mono);
    color: var(--text-2);
  }
  dd {
    margin: 0;
    overflow-wrap: anywhere;
  }
  ol {
    display: grid;
    gap: var(--sp-3);
  }
  ol li {
    padding-left: var(--sp-3);
    border-left: 3px solid var(--c-attention);
  }
  .page {
    display: block;
    font: 600 var(--fs-00) var(--font-mono);
    margin-bottom: 0.15rem;
  }
  .score {
    font-weight: 400;
    color: var(--text-2);
  }
  .loading {
    min-height: 24rem;
    display: grid;
    place-items: center;
    margin: 0;
    color: var(--text-3);
  }
  @media (max-width: 44rem) {
    .viewer {
      grid-template-columns: minmax(0, 1fr);
    }
    .waterfall button {
      grid-template-columns: 7.6rem minmax(0, 1fr) 5.2rem;
      gap: var(--sp-2);
      padding: 0 var(--sp-1);
    }
    dl {
      grid-template-columns: minmax(0, 1fr);
      gap: 0 0;
    }
    dd {
      margin-bottom: var(--sp-2);
    }
  }
</style>
