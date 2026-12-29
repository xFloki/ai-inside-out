<!--
  Two versions answered the same 100 messages. Each square is one message and shows what
  the change did to it: still right, fixed, broken or still wrong. The gate says whether the
  new version may go out, by the rules that are switched on.
  Data: web/public/data/m15_ai_engineering/l03_changing_without_breaking/versions.json
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Select, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, countOf, gate, outcome, right, type Outcome, type Versions } from './versions';

  const NAMES: Record<string, string> = {
    'small-v2': 'v2, small model',
    v1: 'v1',
    v2: 'v2',
    v3: 'v3',
    v4: 'v4',
  };
  const KIND_NOTE: Record<string, string> = {
    order: 'gives an order number',
    none: 'has no number',
    other: 'has some other number',
    spanish: 'is in Spanish',
  };
  const CLASS: Record<Outcome, string> = {
    'still right': 'kept',
    fixed: 'fixed',
    broken: 'broken',
    'still wrong': 'wrong',
  };
  /** "My card ending in 40718 was charged twice." */
  const START_CASE = 61;
  const START_RULES = { total: true, kinds: false, mustPass: false };

  let data = $state<Versions | null>(null);
  let oldName = $state('v1');
  let newName = $state('v2');
  let rules = $state({ ...START_RULES });
  let selected = $state(START_CASE);

  onMount(async () => {
    data = await loadData<Versions>(LESSON, 'versions');
  });

  const before = $derived(data?.runs[oldName] ?? null);
  const after = $derived(data?.runs[newName] ?? null);
  const outcomes = $derived(
    before && after ? before.failures.map((f, i) => outcome(f, after.failures[i])) : [],
  );
  const reasons = $derived(data && before && after ? gate(data, before, after, rules) : []);
  const anyRule = $derived(rules.total || rules.kinds || rules.mustPass);
  const tally = (name: Outcome) => outcomes.filter((o) => o === name).length;
  const picked = $derived(data?.cases[selected] ?? null);
  const options = Object.entries(NAMES).map(([value, label]) => ({ value, label }));
  const wanted = $derived(
    picked ? JSON.stringify({ queue: picked.queue, order: picked.order }, null, 1) : '',
  );
  const oneLine = (s: string) =>
    s
      .replaceAll(/\s*\n\s*/g, ' ')
      .replace('{ ', '{')
      .replace(' }', '}');

  function move(event: KeyboardEvent, index: number) {
    const step = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 10, ArrowUp: -10 }[event.key];
    if (!step || !data) return;
    event.preventDefault();
    selected = Math.min(data.cases.length - 1, Math.max(0, index + step));
    const cells = (event.currentTarget as HTMLElement).closest('.cases')!;
    (cells.querySelectorAll('button')[selected] as HTMLElement | undefined)?.focus();
  }

  function reset() {
    oldName = 'v1';
    newName = 'v2';
    rules = { ...START_RULES };
    selected = START_CASE;
  }
</script>

<Piece
  id="version-gate"
  title="May the new version go out?"
  data="real"
  prompt="This gate only looks at the total, so version 2 goes out. Switch on “Each kind”, then click the red squares."
  source="lessons/m15_ai_engineering/l03_changing_without_breaking/compare.py"
  grid={false}
  onreset={reset}
>
  <div class="bench">
    <section class="col" aria-label="The 100 messages">
      <h4>100 messages <span>right before → after</span></h4>
      <div class="cases">
        {#each data?.kinds ?? [] as kind (kind)}
          <div class="kind">
            <span class="name">{kind}<small>{KIND_NOTE[kind]}</small></span>
            <span class="score">
              {before?.right[kind] ?? 0} → <b>{after?.right[kind] ?? 0}</b>
            </span>
          </div>
          <div class="marks">
            {#each data!.cases as c, i (i)}
              {#if c.kind === kind && outcomes[i]}
                <button
                  type="button"
                  class="mark {CLASS[outcomes[i]]}"
                  class:is-selected={i === selected}
                  tabindex={i === selected ? 0 : -1}
                  aria-pressed={i === selected}
                  aria-label={`${c.text} ${outcomes[i]}${c.must_pass ? ', must pass' : ''}`}
                  title={c.text}
                  onclick={() => (selected = i)}
                  onkeydown={(event) => move(event, i)}
                >
                  {#if c.must_pass}<i aria-hidden="true"></i>{/if}
                </button>
              {/if}
            {/each}
          </div>
        {/each}
      </div>
      <ul class="key">
        <li><i class="mark kept"></i>still right</li>
        <li><i class="mark fixed"></i>fixed</li>
        <li><i class="mark broken"></i>broken</li>
        <li><i class="mark wrong"></i>still wrong</li>
        <li><i class="mark kept"><i></i></i>must pass</li>
      </ul>
    </section>

    <section class="col" aria-label="The gate and the failures">
      <div class="verdict" class:is-stop={reasons.length > 0} aria-live="polite">
        <strong>{!anyRule ? 'No rule, no gate' : reasons.length ? 'Stop' : 'Release'}</strong>
        {#if reasons.length}
          {#each reasons as reason (reason)}<span>{reason}</span>{/each}
        {:else}
          <span>
            {anyRule
              ? 'No rule that is switched on was broken.'
              : 'Everything goes out, better or worse.'}
          </span>
        {/if}
      </div>

      {#if data && before && after}
        <table>
          <thead>
            <tr><th>failures by name</th><th>before</th><th>after</th></tr>
          </thead>
          <tbody>
            {#each Object.keys(data.failure_names) as name (name)}
              {@const was = countOf(before, name)}
              {@const now = countOf(after, name)}
              <tr class:is-worse={now > was}>
                <td>{name}</td><td>{was}</td><td>{now}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      {/if}

      {#if picked && before && after}
        <div class="one" aria-live="polite">
          <p class="msg">{picked.text}</p>
          <dl>
            <dt>wanted</dt>
            <dd>{oneLine(wanted)}</dd>
            <dt>before</dt>
            <dd>
              {before.answers[selected]}<em>{before.failures[selected] ?? 'right'}</em>
            </dd>
            <dt>after</dt>
            <dd>{after.answers[selected]}<em>{after.failures[selected] ?? 'right'}</em></dd>
          </dl>
        </div>
      {/if}
    </section>
  </div>

  {#snippet readout()}
    <Readout label="right before" value={String(before ? right(before) : 0)} large />
    <Readout label="right after" value={String(after ? right(after) : 0)} large />
    <Readout label="fixed" value={String(tally('fixed'))} kind="prob" large />
    <Readout label="broken" value={String(tally('broken'))} kind="grad" large />
  {/snippet}

  {#snippet controls()}
    <Select label="In use now" bind:value={oldName} {options} width="9.5rem" />
    <Select label="New version" bind:value={newName} {options} width="9.5rem" />
    <div class="rules" role="group" aria-label="Rules of the gate">
      <span>Rules of the gate</span>
      <Toggle label="Total" bind:checked={rules.total} />
      <Toggle label="Each kind" bind:checked={rules.kinds} />
      <Toggle label="Must pass" bind:checked={rules.mustPass} />
    </div>
  {/snippet}
</Piece>

<style>
  .bench {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr);
    gap: var(--sp-5);
  }
  .col {
    display: grid;
    align-content: start;
    gap: var(--sp-4);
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
    float: right;
    color: var(--text-3);
    font-weight: 400;
  }
  .cases {
    display: grid;
    gap: 0.35rem;
  }
  .kind {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .marks + .kind {
    margin-top: var(--sp-2);
  }
  .kind small {
    margin-left: var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .score {
    white-space: nowrap;
    color: var(--text-2);
  }
  .score b {
    font-weight: 500;
    color: var(--text);
  }
  .marks {
    display: grid;
    grid-template-columns: repeat(10, minmax(0, 1fr));
    gap: 0.25rem;
  }
  .mark {
    position: relative;
    display: block;
    height: 1.55rem;
    padding: 0;
    border-radius: var(--r-chip);
    border: 1.5px solid transparent;
    background: none;
    cursor: pointer;
  }
  .mark.kept {
    background: color-mix(in oklab, var(--text-3) 40%, var(--surface));
  }
  .mark.fixed {
    background: var(--c-prob);
  }
  .mark.broken {
    background: linear-gradient(
      to top right,
      var(--c-grad) 0 46%,
      var(--surface) 46% 54%,
      var(--c-grad) 54% 100%
    );
  }
  .mark.wrong {
    border: 1.5px dashed var(--text-3);
  }
  .mark > i {
    position: absolute;
    inset: 0;
    margin: auto;
    width: 0.4rem;
    height: 0.4rem;
    border-radius: 50%;
    background: var(--text);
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
    width: 0.9rem;
    height: 0.9rem;
    border-radius: 3px;
    cursor: default;
  }

  .verdict {
    display: grid;
    align-content: start;
    gap: 0.15rem;
    min-height: 5.6rem;
    padding: var(--sp-3) var(--sp-4);
    border-left: 3px solid var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 8%, var(--surface));
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .verdict.is-stop {
    border-left-color: var(--c-grad);
    background: color-mix(in oklab, var(--c-grad) 12%, var(--surface));
  }
  .verdict strong {
    font-size: var(--fs-3);
    font-weight: 500;
    color: var(--text);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  th,
  td {
    padding: 0.18rem 0;
    border: 0;
    text-align: right;
    font-weight: 400;
  }
  th {
    font-size: var(--fs-00);
    color: var(--text-3);
    border-bottom: 1px solid var(--line);
  }
  th:first-child,
  td:first-child {
    text-align: left;
  }
  .is-worse td {
    color: var(--text);
  }
  .is-worse td:last-child::before {
    content: '▲ ';
    color: var(--c-grad);
  }

  .rules {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3) var(--sp-5);
  }
  .rules span {
    flex-basis: 100%;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }

  .one {
    display: grid;
    align-content: start;
    gap: var(--sp-2);
    min-height: 11rem;
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  .msg {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.4;
    color: var(--text);
  }
  dl {
    display: grid;
    grid-template-columns: 4rem minmax(0, 1fr);
    gap: 0.35rem var(--sp-2);
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.5;
  }
  dt {
    color: var(--text-3);
  }
  dd {
    margin: 0;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  dd em {
    display: block;
    font-style: normal;
    color: var(--text-3);
  }

  @media (max-width: 760px) {
    .bench {
      grid-template-columns: minmax(0, 1fr);
    }
    /* On a phone: the message under the squares you tap, the verdict next to the switches. */
    .col:last-child {
      display: contents;
    }
    .one {
      order: 1;
    }
    table {
      order: 2;
    }
    .verdict {
      order: 3;
    }
    .one {
      min-height: 11.5rem;
    }
  }
</style>
