<!--
  24 alarms of one night and what the loop did with each. The replies are recorded from a real
  model; the checks, the limit of attempts and the breaker can be changed. The truth stays hidden
  until the learner asks for it, because the loop never sees it either.
  Data: web/public/data/m15_ai_engineering/l04_a_loop_that_runs_without_you/night.json
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, count, play, type Closeness, type Night, type Outcome } from './night';

  const START = {
    others: false,
    yesterday: 'off' as Closeness,
    attempts: '3',
    breaker: false,
    truth: false,
  };
  /** Table Nine: the cents are in a piece of their own. */
  const START_ALARM = 6;
  const WORDS = {
    person: 'waits for a person',
    passed: 'repaired, all checks passed',
    right: 'repaired, and right',
    wrong: 'all checks passed, but wrong',
  };
  const MARK = { person: '?', passed: '✓', right: '✓', wrong: '✕' };

  let night = $state<Night | null>(null);
  let s = $state({ ...START });
  let selected = $state(START_ALARM);

  onMount(async () => {
    night = await loadData<Night>(LESSON, 'night');
  });

  const outcomes = $derived<Outcome[]>(
    night ? play(night, { ...s, attempts: Number(s.attempts) }) : [],
  );
  const total = $derived(count(outcomes));
  const alarm = $derived(night?.alarms[selected] ?? null);
  const outcome = $derived(outcomes[selected] ?? null);
  const look = (o: Outcome) => (o.state === 'person' ? 'person' : s.truth ? o.state : 'passed');
  const money = (x: number) => `€${x.toFixed(2)}`;

  function move(event: KeyboardEvent, index: number) {
    const step = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 6, ArrowUp: -6 }[event.key];
    if (!step || !night) return;
    event.preventDefault();
    selected = Math.min(night.alarms.length - 1, Math.max(0, index + step));
    const cells = (event.currentTarget as HTMLElement).closest('.night')!;
    (cells.querySelectorAll('button')[selected] as HTMLElement | undefined)?.focus();
  }

  function reset() {
    s = { ...START };
    selected = START_ALARM;
  }
</script>

<Piece
  id="night-shift"
  title="One night, 24 alarms"
  data="real"
  prompt="Turn on “Show the truth”. Then add checks until no wrong repair gets through, and see what they cost."
  source="lessons/m15_ai_engineering/l04_a_loop_that_runs_without_you/loop.py"
  grid={false}
  onreset={reset}
>
  <div class="bench">
    <section class="col" aria-label="The alarms of the night">
      <div class="night">
        {#each night?.alarms ?? [] as a, i (a.shop)}
          {@const state = look(outcomes[i])}
          <button
            type="button"
            class="tile {state}"
            class:is-selected={i === selected}
            tabindex={i === selected ? 0 : -1}
            aria-pressed={i === selected}
            aria-label={`${a.time}, ${a.shop}: ${WORDS[state]}`}
            onclick={() => (selected = i)}
            onkeydown={(event) => move(event, i)}
          >
            <span>{a.time}</span>
            <i aria-hidden="true">{MARK[state]}</i>
          </button>
        {/each}
      </div>
      <ul class="key">
        {#if s.truth}
          <li><i class="chip right">✓</i>right</li>
          <li><i class="chip wrong">✕</i>wrong, and no check saw it</li>
        {:else}
          <li><i class="chip passed">✓</i>all checks passed</li>
        {/if}
        <li><i class="chip person">?</i>waits for a person</li>
      </ul>
      <div class="knobs">
        <Toggle label="Show the truth" bind:checked={s.truth} />
        <Toggle label="Stop in a storm of alarms" bind:checked={s.breaker} />
        <Toggle label="Check two more pages" bind:checked={s.others} />
      </div>
      <div class="knobs">
        <Segmented
          label="Check yesterday’s name and price"
          options={[
            { value: 'off', label: 'off' },
            { value: 'yesterday', label: 'within 30%' },
            { value: 'yesterday-strict', label: 'within 2%' },
          ]}
          bind:value={s.yesterday}
        />
        <Segmented label="Attempts" options={['1', '2', '3']} bind:value={s.attempts} />
      </div>
      <div class="knobs numbers">
        {#if s.truth}
          <Readout label="right" value={String(total.right)} kind="prob" large />
          <Readout label="wrong, unseen" value={String(total.wrong)} kind="grad" large />
        {:else}
          <Readout label="all checks passed" value={String(total.right + total.wrong)} large />
        {/if}
        <Readout label="for a person" value={String(total.person)} large />
        <Readout label="model calls" value={String(total.calls)} large />
      </div>
    </section>

    {#if alarm && outcome}
      <section class="col one" aria-live="polite" aria-label="The selected alarm">
        <h4>{alarm.shop} <span>{alarm.change}</span></h4>
        <div class="shop-page">{alarm.page}</div>
        {#if outcome.stopped}
          <p>The breaker had stopped the loop. The model was not asked.</p>
        {/if}
        <ol>
          {#each outcome.attempts as attempt, i (i)}
            <li>
              <span>attempt {i + 1}: the rule</span>
              <span>finds</span>
              <code>{attempt.rules?.name ?? '?'}</code>
              <b>{attempt.name ?? 'nothing'}</b>
              <code>{attempt.rules?.price ?? '?'}</code>
              <b>{attempt.price != null ? money(attempt.price) : 'no price'}</b>
              <em class:is-bad={attempt.problem}>{attempt.problem ?? 'All checks passed.'}</em>
            </li>
          {/each}
        </ol>
        {#if s.truth}
          <p class="truth">
            {#if alarm.kind === 'outage'}
              The truth: there is no product on this page, so there is nothing to repair.
            {:else}
              The truth: {alarm.name}, {money(alarm.price)}.
              {#if outcome.state === 'wrong' && outcome.attempts.at(-1)?.price === alarm.price}
                Right here, but these rules find nothing on the shop’s other pages.
              {/if}
            {/if}
          </p>
        {/if}
      </section>
    {/if}
  </div>
</Piece>

<style>
  .bench {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.25fr);
    gap: var(--sp-5);
  }
  .col {
    display: grid;
    align-content: start;
    gap: var(--sp-3);
    min-width: 0;
  }
  .night {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 0.35rem;
  }
  .tile {
    display: grid;
    justify-items: center;
    gap: 0.1rem;
    padding: 0.45rem 0;
    border: 1.5px solid transparent;
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text);
    cursor: pointer;
  }
  .tile i {
    font-style: normal;
    font-size: var(--fs-1);
    line-height: 1.2;
  }
  .passed {
    background: color-mix(in oklab, var(--text-3) 35%, var(--surface));
  }
  .right {
    background: color-mix(in oklab, var(--c-prob) 45%, var(--surface));
  }
  .wrong {
    background: color-mix(in oklab, var(--c-grad) 55%, var(--surface));
  }
  .person {
    background: none;
    border: 1.5px dashed var(--text-3);
  }
  .tile.is-selected {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }
  .tile:focus-visible {
    outline: 3px solid var(--text);
    outline-offset: 1px;
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    gap: 0.3rem var(--sp-4);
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
    gap: 0.5em;
    margin: 0;
  }
  .chip {
    display: grid;
    place-items: center;
    width: 1.3rem;
    height: 1.3rem;
    border-radius: 3px;
    font-style: normal;
    color: var(--text);
  }
  .knobs {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3) var(--sp-5);
    margin-top: var(--sp-2);
  }
  .numbers {
    min-height: 3.6rem;
  }
  h4 {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 500;
    letter-spacing: 0;
    color: var(--text);
  }
  h4 span {
    margin-top: 0.25rem;
    display: block;
    font-size: var(--fs-00);
    font-weight: 400;
    color: var(--text-2);
  }
  .shop-page {
    margin: 0;
    padding: var(--sp-3);
    background: var(--surface-raised);
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.45;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    color: var(--text-2);
  }
  .one {
    min-height: 34rem;
  }
  .one p {
    margin: 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  ol {
    display: grid;
    gap: var(--sp-3);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  ol li {
    display: grid;
    grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr);
    gap: 0.1rem var(--sp-3);
    margin: 0;
    padding-top: var(--sp-2);
    border-top: 1px solid var(--line);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  ol span {
    color: var(--text-2);
  }
  ol code {
    padding: 0;
    border: 0;
    background: none;
    font-size: inherit;
    overflow-wrap: anywhere;
    color: var(--text-2);
  }
  ol b {
    font-weight: 500;
    color: var(--text);
  }
  ol em {
    grid-column: 1 / -1;
    font-style: normal;
    color: var(--text-2);
  }
  ol em.is-bad::before {
    content: '▲ ';
    color: var(--c-grad);
  }
  .one .truth {
    color: var(--text);
  }

  @media (max-width: 760px) {
    .bench {
      grid-template-columns: minmax(0, 1fr);
    }
    .one {
      min-height: 0;
    }
  }
</style>
