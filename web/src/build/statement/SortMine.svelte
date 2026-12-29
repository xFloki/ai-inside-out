<!--
  SortMine: the finished tool. It reads a bank statement in this tab, runs the learner's five
  functions on it in a Python of its own, asks, and hands back a sorted file. Nothing is sent and
  nothing is stored: the statement lives in this component and goes when the tab closes.
-->
<script lang="ts">
  import { onDestroy, tick } from 'svelte';
  import { BarList, Button, Select, Slider, TextField } from '@kit';
  import { fmt, fmtPct } from '@core/format';
  import { PythonRunner, type RunnerState, type Value } from '../python/python';
  import { SAMPLE, CATEGORIES } from './sample';
  import { BEFORE, statement } from './statement';
  import { evidence } from './trust';
  import {
    decode,
    guessColumns,
    parseTable,
    readEntries,
    toCsv,
    type Columns,
    type Entry,
    type SortedEntry,
    type Table,
  } from './table';

  interface Props {
    /** The learner's code, step by step, and whether every step is solved. */
    code: Record<string, string>;
    finished: boolean;
  }
  let { code, finished }: Props = $props();

  /** Lines per call. Python stops a call after 200,000 lines of code, and cuts lists at 200. */
  const CHUNK = 150;
  const ASK_AT_MOST = 400;
  const SHOWN = 10;

  // ── The files ──
  type Source = { name: string; table: Table; columns: Columns };
  let sources = $state.raw<Source[]>([]);
  let pasted = $state('');
  let problem = $state('');
  let picker = $state<HTMLInputElement>();
  let top = $state<HTMLElement>();

  const entries = $derived(sources.flatMap((s) => readEntries(s.table, s.columns)));

  function add(name: string, raw: string) {
    problem = '';
    const table = parseTable(raw);
    const columns = table && guessColumns(table);
    if (!table || !columns) {
      problem =
        'I could not find a table in that. Give me a CSV file, or open the statement in a spreadsheet, select the rows with their header and paste them here.';
      return;
    }
    sources = [...sources, { name, table, columns }];
    pasted = '';
    begin();
  }
  async function readFile(event: Event) {
    const input = event.currentTarget as HTMLInputElement;
    for (const file of input.files ?? []) add(file.name, decode(await file.arrayBuffer()));
    input.value = '';
  }
  function useSample() {
    const rows = SAMPLE.map((l) => ({ ...l, category: null, by: null }) satisfies SortedEntry);
    add('the made-up statement', toCsv(rows));
  }
  function setColumn(i: number, change: Partial<Columns>) {
    sources = sources.map((s, k) => (k === i ? { ...s, columns: { ...s.columns, ...change } } : s));
    begin();
  }
  function clear() {
    sources = [];
    answers = {};
    skipped = [];
    groups = [];
    current = null;
    round += 1;
  }

  // ── Python, with the learner's functions ──
  let runner = $state<RunnerState | null>(null);
  let python: PythonRunner | undefined;
  let loaded = '';
  async function ready(): Promise<PythonRunner> {
    python ??= new PythonRunner((state) => (runner = state));
    const text = finished
      ? code
      : Object.fromEntries(statement.steps.map((s) => [s.id, s.solution]));
    const key = JSON.stringify(text);
    if (key !== loaded) {
      const pieces = [['0', BEFORE], ...statement.steps.map((s) => [s.id, text[s.id]])];
      const got = await python.run({
        pieces: pieces as [string, string][],
        data: { examples: [] },
      });
      if (got.error) throw new Error(got.error.type);
      loaded = key;
    }
    return python;
  }
  onDestroy(() => {
    round += 1;
    python?.close();
  });

  // ── Lines with the same words are one shop, and one question ──
  interface Group {
    key: string;
    words: string[];
    text: string;
    entries: Entry[];
  }
  /** `backed`: the program knows enough of the line's words. See trust.ts. */
  type Guess = { category: string; sure: number; backed: boolean };
  let groups = $state.raw<Group[]>([]);
  let answers = $state.raw<Record<string, string>>({});
  let skipped = $state.raw<string[]>([]);
  let guesses = $state.raw<Record<string, Guess>>({});
  let current = $state<string | null>(null);
  let working = $state(false);
  let enough = $state(0.5);
  let round = 0;

  let own = $state.raw<string[]>([]);
  let fresh = $state('');
  const categories = $derived([
    ...new Set([...CATEGORIES, 'Money in', ...own, ...Object.values(answers)]),
  ]);

  async function begin() {
    const mine = ++round;
    working = true;
    try {
      const py = await ready();
      const texts = [...new Set(entries.map((e) => e.text))];
      const keys: Record<string, string> = {};
      for (let i = 0; i < texts.length; i += 1000) {
        const part = texts.slice(i, i + 1000);
        const got = await py.draw({ ask: { w: ['words', part.map((t) => [t])] } });
        part.forEach((t, k) => {
          const words = got.w?.[k];
          keys[t] = Array.isArray(words) && words.length ? words.join(' ') : t;
        });
      }
      if (mine !== round) return;
      const all = new Map<string, Group>();
      const found: Record<string, string> = {};
      for (const e of entries) {
        const key = keys[e.text];
        const group = all.get(key) ?? { key, words: key.split(' '), text: e.text, entries: [] };
        group.entries.push(e);
        all.set(key, group);
        if (e.category) found[key] = e.category;
      }
      groups = [...all.values()].sort((a, b) => b.entries.length - a.entries.length);
      answers = { ...found, ...answers };
      await sort(mine);
    } catch {
      if (mine === round)
        problem = 'Python stopped while it was reading your statement. Try again.';
    }
    if (mine === round) working = false;
  }

  const decides = (guess: Guess | undefined) =>
    guess !== undefined && guess.backed && guess.sure >= enough;

  async function sort(mine: number) {
    const py = await ready();
    const examples = groups.flatMap((g) =>
      answers[g.key] ? g.entries.map((e) => [e.text, answers[g.key]]) : [],
    );
    const rest = groups.filter((g) => !answers[g.key]);
    if (!examples.length) {
      guesses = {};
      current = rest[0]?.key ?? null;
      return;
    }
    const proof = evidence(
      groups
        .filter((g) => answers[g.key])
        .map((g) => ({ words: g.words, category: answers[g.key] })),
    );
    const next: Record<string, Guess> = {};
    for (let i = 0; i < rest.length; i += CHUNK) {
      const part = rest.slice(i, i + CHUNK);
      const got = await py.draw({
        ask: { s: ['sort_all', [[examples, part.map((g) => g.text)]]] },
      });
      const all = got.s?.[0];
      if (!Array.isArray(all)) throw new Error('no guesses');
      part.forEach((g, k) => {
        const [category, sure] = all[k] as Value[];
        next[g.key] = {
          category: String(category),
          sure: Number(sure),
          backed: proof.backs(g.words, String(category)),
        };
      });
    }
    const open = rest
      .filter((g) => !skipped.includes(g.key) && !decides(next[g.key]))
      .slice(0, ASK_AT_MOST);
    const got = open.length
      ? await py.draw({ ask: { q: ['ask_next', [[examples, open.map((g) => g.text)]]] } })
      : {};
    if (mine !== round) return;
    guesses = next;
    current = open.find((g) => g.text === got.q?.[0])?.key ?? null;
  }
  async function again() {
    const mine = ++round;
    working = true;
    try {
      await sort(mine);
    } catch {
      if (mine === round) problem = 'Python stopped while it was sorting. Try that answer again.';
    }
    if (mine === round) working = false;
  }
  function answer(key: string, category: string) {
    answers = { ...answers, [key]: category };
    again();
  }
  function skip(key: string) {
    skipped = [...skipped, key];
    again();
  }
  function addCategory() {
    const name = fresh.trim();
    if (!name) return;
    own = [...own, name];
    fresh = '';
    if (current) answer(current, name);
  }

  // ── What is known now ──
  const asking = $derived(groups.find((g) => g.key === current) ?? null);
  /** With one or two categories every guess looks sure, so the program keeps quiet until a third. */
  const trusted = $derived(new Set(Object.values(answers)).size >= 3);
  const now = $derived.by(() => {
    type By = 'you' | 'program' | null;
    const rows = groups.map((g) => {
      const mine = answers[g.key];
      const guess = guesses[g.key];
      const by: By = mine ? 'you' : decides(guess) ? 'program' : null;
      return { ...g, guess, by, category: mine ?? (by ? guess.category : null) };
    });
    const lines = (by: By) =>
      rows.filter((r) => r.by === by).reduce((n, r) => n + r.entries.length, 0);
    return { rows, you: lines('you'), program: lines('program'), open: lines(null) };
  });
  const money = $derived.by(() => {
    const amounts = entries.map((e) => e.amount ?? 0);
    // Card statements often write what you spent without a minus.
    const spent = amounts.some((a) => a < 0) ? (a: number) => Math.max(0, -a) : Math.abs;
    const sums = new Map<string, number>();
    for (const r of now.rows)
      for (const e of r.entries) {
        const name = r.category ?? 'not sorted yet';
        sums.set(name, (sums.get(name) ?? 0) + spent(e.amount ?? 0));
      }
    return [...sums]
      .filter(([, value]) => value > 0)
      .sort((a, b) => b[1] - a[1])
      .map(([label, value]) => ({
        label,
        value,
        kind: label === 'not sorted yet' ? ('neutral' as const) : ('prob' as const),
      }));
  });

  let showAll = $state(false);
  const list = $derived(
    now.rows.toSorted(
      (a, b) =>
        Number(a.by === 'you') - Number(b.by === 'you') ||
        (a.guess?.sure ?? 0) - (b.guess?.sure ?? 0),
    ),
  );

  function download() {
    const rows = now.rows.flatMap((r) =>
      r.entries.map((e): SortedEntry => ({ ...e, category: r.category, by: r.by })),
    );
    const url = URL.createObjectURL(new Blob(['\ufeff' + toCsv(rows)], { type: 'text/csv' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'sorted-statement.csv';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  async function toTop() {
    await tick();
    top?.scrollIntoView({ block: 'start' });
  }
  const euros = (v: number) => fmt(v, 2);
</script>

<section class="mine" bind:this={top} aria-labelledby="mine-title">
  <h2 id="mine-title">Now use it on your own statement</h2>
  <p class="lead">
    {finished
      ? 'This runs the five functions you wrote.'
      : 'Finish the five steps and this runs your functions. Until then it borrows ours, so you can see what you are building.'}
    Your statement stays in this tab. It is not sent anywhere and not saved, so it is gone when you close
    the page.
  </p>

  <div class="on-instrument tool">
    {#if !sources.length}
      <div class="open">
        <div class="start">
          <Button onclick={() => picker?.click()}>Choose a CSV file</Button>
          <Button variant="quiet" onclick={useSample}>Try the made-up statement</Button>
        </div>
        <TextField
          label="Or copy the rows from your spreadsheet and paste them here"
          bind:value={pasted}
          rows={4}
          width="100%"
          placeholder={'Date\tDescription\tAmount'}
        />
        {#if pasted.trim()}
          <Button onclick={() => add('the rows you pasted', pasted)}>Read these rows</Button>
        {/if}
      </div>
    {:else}
      <div class="ask" aria-live="polite">
        {#if runner?.kind === 'failed'}
          <p>Python did not load, so nothing can run. Check your connection and reload the page.</p>
        {:else if asking && (now.open || !trusted)}
          {@const guess = trusted ? guesses[asking.key] : undefined}
          {@const n = asking.entries.length}
          <p class="tag">
            What is this?{n > 1 ? ` You have ${n} lines like it.` : ''}
          </p>
          <p class="line">{asking.text}</p>
          <p class="tag">
            {asking.entries[0].date}{asking.entries[0].amount === null
              ? ''
              : ` · ${euros(asking.entries[0].amount)}`}
            {#if guess}
              · I would say {guess.category}, but I am only {fmtPct(guess.sure, 0)} sure
            {/if}
          </p>
          <div class="choices">
            {#each categories as c (c)}
              <button
                type="button"
                class:is-guess={guess?.category === c}
                disabled={working}
                onclick={() => answer(asking.key, c)}
              >
                {c}
              </button>
            {/each}
          </div>
          <div class="more">
            <TextField
              label="Another category"
              hideLabel
              placeholder="Another category"
              bind:value={fresh}
              width="12rem"
              onsubmit={addCategory}
            />
            {#if fresh.trim()}<Button variant="quiet" onclick={addCategory}>Add it</Button>{/if}
            <button type="button" class="plain" disabled={working} onclick={() => skip(asking.key)}>
              Skip this one
            </button>
          </div>
        {:else if working || !groups.length}
          <p>
            {runner?.kind === 'loading'
              ? `Loading Python, ${Math.round(runner.share * 100)}%`
              : 'Reading your statement…'}
          </p>
        {:else}
          <p class="line">Nothing left to ask.</p>
          <p class="tag">
            {now.open
              ? `You skipped ${now.open} lines. You can sort them in the list below.`
              : `You gave ${Object.keys(answers).length} answers. They cover ${now.you} lines, and the program worked out the other ${now.program}. Look through the list below before you trust it.`}
          </p>
        {/if}
      </div>

      {#if groups.length}
        <div class="progress">
          <div class="meter" aria-hidden="true">
            <span class="by-you" style:flex-grow={now.you}></span>
            <span class="by-program" style:flex-grow={now.program}></span>
            <span class="by-none" style:flex-grow={now.open}></span>
          </div>
          <p class="tag">
            {now.you} lines from your answers, {now.program} sorted by the program,
            {now.open} still open{!trusted
              ? '. It starts to decide alone once it knows three categories.'
              : ''}
          </p>
        </div>

        <div class="halves">
          <div>
            <h3>Where the money went</h3>
            {#if money.length}
              <BarList label="Money spent per category" items={money} format={euros} />
            {:else}
              <p class="tag">No amounts found. Check the columns below.</p>
            {/if}
          </div>
          <div>
            <h3>Check its work</h3>
            <p class="tag">The least sure ones come first. Change any of them, and it learns.</p>
            <ul>
              {#each showAll ? list : list.slice(0, SHOWN) as row (row.key)}
                <li>
                  <span class="text">
                    {row.text}{row.entries.length > 1 ? ` ×${row.entries.length}` : ''}
                    <small>
                      {row.by === 'you'
                        ? 'your answer'
                        : row.guess && trusted
                          ? `${row.by ? '' : `perhaps ${row.guess.category}, `}${fmtPct(row.guess.sure, 0)} sure`
                          : 'not sorted yet'}
                    </small>
                  </span>
                  <select
                    aria-label={`Category of ${row.text}`}
                    value={row.category ?? ''}
                    disabled={working}
                    onchange={(e) => answer(row.key, e.currentTarget.value)}
                  >
                    {#if !row.category}<option value="">?</option>{/if}
                    {#each categories as c (c)}<option value={c}>{c}</option>{/each}
                  </select>
                </li>
              {/each}
            </ul>
            {#if list.length > SHOWN}
              <button type="button" class="plain" onclick={() => (showAll = !showAll)}>
                {showAll ? 'Show fewer' : `Show all ${list.length}`}
              </button>
            {/if}
          </div>
        </div>

        <div class="foot">
          <Button onclick={download}>Download it sorted</Button>
          <Button variant="quiet" onclick={() => picker?.click()}>Add another file</Button>
          <button type="button" class="plain" onclick={() => (clear(), toTop())}>
            Start again
          </button>
          <Slider
            label="Sure enough"
            kind="prob"
            value={enough}
            oninput={(v) => ((enough = v), again())}
            min={0.3}
            max={0.95}
            step={0.01}
            format={(v) => fmtPct(v, 0)}
          />
        </div>
        <p class="tag foot-note">
          It decides alone when it is sure enough and has seen at least half of the words that tell
          categories apart. Next month, open the new statement and add the file you download now. It
          remembers which answers were yours and learns from them again.
        </p>
        <details>
          <summary>Wrong columns?</summary>
          {#each sources as s, i (i)}
            {@const names = s.table.names.map((label, value) => ({ value, label }))}
            {@const none = { value: -1, label: 'none' }}
            <div class="columns">
              <span class="tag">{s.name}</span>
              <Select
                label="Description"
                value={s.columns.text}
                options={names}
                onchange={(text) => setColumn(i, { text })}
              />
              <Select
                label="Amount"
                value={s.columns.amount ?? -1}
                options={[none, ...names]}
                onchange={(v) => setColumn(i, { amount: v < 0 ? null : v, moneyIn: null })}
              />
              <Select
                label="Date"
                value={s.columns.date ?? -1}
                options={[none, ...names]}
                onchange={(v) => setColumn(i, { date: v < 0 ? null : v })}
              />
            </div>
          {/each}
        </details>
      {/if}
    {/if}
    {#if problem}<p class="problem" role="alert">{problem}</p>{/if}
    <input
      bind:this={picker}
      type="file"
      accept=".csv,.tsv,.txt,text/csv,text/plain"
      multiple
      hidden
      aria-label="Statement file"
      onchange={readFile}
    />
  </div>
</section>

<style>
  .mine {
    padding-top: var(--sp-5);
    border-top: 1px solid var(--rule-strong);
    scroll-margin-top: 5rem;
  }
  h2 {
    margin: 0 0 var(--sp-3);
  }
  h3 {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-1);
  }
  p {
    margin: 0;
  }
  .lead {
    max-width: var(--w-text);
    margin-bottom: var(--sp-4);
    font-size: 1.0625rem;
    line-height: 1.55;
  }
  .tool {
    display: grid;
    gap: var(--sp-5);
    padding: var(--sp-5);
    background: var(--surface);
    color: var(--text);
    border: 1px solid var(--line);
    border-radius: var(--r-inst);
  }
  .tool > * {
    min-width: 0;
  }
  .tag {
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--text-2);
  }
  .open,
  .ask {
    display: grid;
    gap: var(--sp-3);
    justify-items: start;
  }
  .ask {
    min-height: 13rem;
    align-content: start;
  }
  .start,
  .choices,
  .more,
  .foot {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-3);
  }
  .line {
    font-family: var(--font-mono);
    font-size: 1.25rem;
    overflow-wrap: anywhere;
  }
  .choices button {
    min-height: 2.75rem;
    padding: 0 var(--sp-4);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: none;
    color: var(--text);
    font: inherit;
    cursor: pointer;
  }
  .choices button:hover {
    border-color: var(--text);
  }
  .choices .is-guess {
    border-color: var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 16%, transparent);
  }
  .plain {
    min-height: 2.25rem;
    padding: 0 0.3rem;
    border: 0;
    background: none;
    color: var(--text-2);
    font: inherit;
    font-size: var(--fs-0);
    text-decoration: underline;
    text-underline-offset: 0.2em;
    cursor: pointer;
  }
  .progress {
    display: grid;
    gap: var(--sp-2);
  }
  .meter {
    display: flex;
    height: 14px;
    border: 1px solid var(--line-strong);
  }
  .meter span {
    flex: 0 1 0;
  }
  .by-you {
    background: var(--c-token);
  }
  .by-program {
    background: var(--c-prob);
  }
  .halves {
    display: grid;
    gap: var(--sp-5) var(--sp-6);
  }
  .halves > * {
    min-width: 0;
  }
  @media (min-width: 60rem) {
    .halves {
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    }
  }
  ul {
    margin: var(--sp-2) 0;
    padding: 0;
    list-style: none;
  }
  li {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
    padding: var(--sp-2) 0;
    border-bottom: 1px solid var(--line);
  }
  .text {
    min-width: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    overflow-wrap: anywhere;
  }
  small {
    display: block;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  li select {
    flex: none;
    max-width: 9.5rem;
    min-height: 2.25rem;
    padding: 0 0.4rem;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    color: var(--text);
    font: inherit;
    font-size: var(--fs-0);
  }
  .foot-note {
    margin-top: calc(-1 * var(--sp-3));
    max-width: 44rem;
  }
  summary {
    cursor: pointer;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .columns {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    gap: var(--sp-3);
    padding-top: var(--sp-3);
  }
  .columns .tag {
    flex-basis: 100%;
  }
  .problem {
    padding-left: var(--sp-3);
    border-left: 3px solid var(--c-grad);
  }
</style>
