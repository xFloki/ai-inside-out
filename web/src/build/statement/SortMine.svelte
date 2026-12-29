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
  import { GIVEN, statement } from './statement';
  import { evidence } from './trust';
  import { chunks, chunkSize, examplesFrom } from './size';
  import {
    decode,
    guessColumns,
    parseTable,
    readEntries,
    shopOf,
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

  const SHOWN = 10;
  const MONEY_IN = 'Money in';

  // ── The files ──
  type Source = { name: string; table: Table; columns: Columns };
  let sources = $state.raw<Source[]>([]);
  let pasted = $state('');
  let problem = $state('');
  let picker = $state<HTMLInputElement>();
  let top = $state<HTMLElement>();

  /** `old`: from a file this tool wrote before. Such a line teaches, and is not new spending. */
  type Line = Entry & { order: number; old: boolean };
  const idOf = (e: Entry) => `${e.date}|${e.text}|${e.amount}`;
  const read = $derived(
    sources.map((s) =>
      readEntries(s.table, s.columns).map((e) => ({ ...e, old: s.columns.by !== null })),
    ),
  );
  /** Lines of an old file that a new one brings again: they teach, and are counted once. */
  const repeated = $derived.by(() => {
    const fresh = new Map<string, number>();
    for (const e of read.flat()) if (!e.old) fresh.set(idOf(e), (fresh.get(idOf(e)) ?? 0) + 1);
    return new Set(
      read.flat().filter((e) => {
        const left = e.old ? (fresh.get(idOf(e)) ?? 0) : 0;
        if (left) fresh.set(idOf(e), left - 1);
        return left > 0;
      }),
    );
  });
  const everything = $derived<Line[]>(read.flat().map((e, order) => ({ ...e, order })));
  const entries = $derived(everything.filter((_, i) => !repeated.has(read.flat()[i])));
  const onlyOld = $derived(entries.every((e) => e.old));

  /** Per file: what was read, so that a wrong column shows before the first question. */
  const reading = $derived(
    read.map((lines, i) => {
      const before = new Set(
        read
          .filter((r, k) => k < i && r[0]?.old === lines[0]?.old)
          .flat()
          .map(idOf),
      );
      const sum = (sign: number) =>
        lines.reduce((n, e) => n + Math.max(0, sign * (e.amount ?? 0)), 0);
      return {
        name: sources[i].name,
        lines: lines.length,
        spent: sum(-1),
        into: sum(1),
        again: lines.filter((e) => before.has(idOf(e))).length,
        amounts: lines.some((e) => e.amount !== null),
        unread: sources[i].table.unread,
        first: lines.slice(0, 3),
      };
    }),
  );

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
    begin().then(toQuestion);
  }
  function removeFile(i: number) {
    sources = sources.filter((_, k) => k !== i);
    if (sources.length) begin();
    else clear();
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
    given = [];
    copied = '';
    split = [];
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
      const pieces = statement.steps.map((s) => [s.id, text[s.id]]);
      const got = await python.run({
        given: GIVEN,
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

  // ── Lines with the same pieces are one shop, and one question ──
  interface Group {
    key: string;
    pieces: string[];
    text: string;
    entries: Line[];
    /** The other ways its lines are written, so that a wrong match shows. */
    also: string[];
  }
  /** `backed`: the program knows enough of the line's words. See trust.ts. */
  type Guess = { category: string; sure: number; backed: boolean };
  let groups = $state.raw<Group[]>([]);
  let answers = $state.raw<Record<string, string>>({});
  /** The questions answered here, in order, for "Undo". */
  let given = $state.raw<{ key: string; before: string | undefined }[]>([]);
  let skipped = $state.raw<string[]>([]);
  /** Shops the person has split: each way of writing them is then its own question. */
  let split = $state.raw<string[]>([]);
  let guesses = $state.raw<Record<string, Guess>>({});
  let current = $state<string | null>(null);
  let working = $state(false);
  let enough = $state(0.5);
  let round = 0;

  let own = $state.raw<string[]>([]);
  let fresh = $state('');
  const categories = $derived([
    ...new Set([...CATEGORIES, MONEY_IN, ...own, ...Object.values(answers)]),
  ]);

  async function begin() {
    const mine = ++round;
    working = true;
    try {
      const all = new Map<string, Group>();
      const found: Record<string, string> = {};
      // Two answers under one name in an old file: the person had taken that shop apart.
      const said = new Map<string, string>();
      const apart = new Set(split);
      for (const e of everything) {
        if (!e.category) continue;
        const { key } = shopOf(e);
        if (said.has(key) && said.get(key) !== e.category) apart.add(key);
        said.set(key, e.category);
      }
      const keyOf = (e: Entry) => {
        const { key } = shopOf(e);
        return apart.has(key) ? `${key} = ${e.text}` : key;
      };
      for (const e of everything) if (e.category) found[keyOf(e)] = e.category;
      for (const e of entries) {
        const shop = shopOf(e);
        const key = keyOf(e);
        const group = all.get(key) ?? {
          key,
          pieces: shop.pieces,
          text: e.text,
          entries: [],
          also: [],
        };
        group.entries.push(e);
        if (e.text !== group.text && !group.also.includes(e.text)) group.also.push(e.text);
        all.set(key, group);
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
    const known = groups.filter((g) => answers[g.key]);
    const rest = groups.filter((g) => !answers[g.key]);
    if (!known.length) {
      if (mine !== round) return;
      guesses = {};
      current = rest.find((g) => !skipped.includes(g.key))?.key ?? null;
      return;
    }
    const examples = examplesFrom(
      known.map((g) => ({ text: g.text, times: g.entries.length, category: answers[g.key] })),
    );
    const size = chunkSize(
      rest.map((g) => g.text),
      new Set(known.map((g) => answers[g.key])).size,
    );
    // Who paid you says nothing about where a transfer of yours went, so the two are kept apart.
    const isIn = (g: Group) => (g.entries[0].amount ?? 0) > 0;
    const about = (side: Group[]) =>
      evidence(
        side
          .filter((g) => answers[g.key])
          .map((g) => ({ words: g.pieces, category: answers[g.key] })),
        side.map((g) => g.pieces),
      );
    const proofIn = about(groups.filter(isIn));
    const proofOut = about(groups.filter((g) => !isIn(g)));
    const next: Record<string, Guess> = {};
    for (const part of chunks(rest, size)) {
      const got = await py.draw({
        ask: { s: ['sort_all', [[examples, part.map((g) => g.text)]]] },
      });
      if (mine !== round) return;
      const all = got.s?.[0];
      if (!Array.isArray(all)) throw new Error('no guesses');
      part.forEach((g, k) => {
        const [category, sure] = all[k] as Value[];
        next[g.key] = {
          category: String(category),
          sure: Number(sure),
          backed: (isIn(g) ? proofIn : proofOut).backs(g.pieces, String(category)),
        };
      });
    }
    // The learner's function chooses. In a long statement it chooses in rounds.
    let open = rest
      .filter((g) => !skipped.includes(g.key) && !decides(next[g.key]))
      .map((g) => g.text);
    while (open.length > 1) {
      const winners: string[] = [];
      for (const part of chunks(open, Math.max(2, size))) {
        const got = await py.draw({ ask: { q: ['ask_next', [[examples, part]]] } });
        if (mine !== round) return;
        const pick = got.q?.[0];
        if (typeof pick !== 'string') throw new Error('no question');
        winners.push(pick);
      }
      open = winners;
    }
    if (mine !== round) return;
    guesses = next;
    current =
      rest.find((g) => g.text === open[0] && !skipped.includes(g.key) && !decides(next[g.key]))
        ?.key ?? null;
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
    if (working) return;
    given = [...given, { key, before: answers[key] }];
    answers = { ...answers, [key]: category };
    again();
  }
  function undo() {
    if (working) return;
    const { key, before } = given.at(-1)!;
    const { [key]: _, ...rest } = answers;
    answers = before === undefined ? rest : { ...rest, [key]: before };
    given = given.slice(0, -1);
    again();
  }
  function takeApart(key: string) {
    if (working) return;
    split = [...split, key];
    begin();
  }
  function skip(key: string) {
    if (working) return;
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
    const sums = new Map<string, number>();
    for (const r of now.rows)
      for (const e of r.entries) {
        if (e.old && !onlyOld) continue;
        const name = r.category ?? 'not sorted yet';
        // A refund takes away from what its category cost.
        if (name !== MONEY_IN) sums.set(name, (sums.get(name) ?? 0) - (e.amount ?? 0));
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

  const sorted = (): SortedEntry[] =>
    now.rows
      .flatMap((r) => r.entries.map((e) => ({ ...e, category: r.category, by: r.by })))
      .sort((a, b) => a.order - b.order);
  /** Whether this person's spreadsheet writes 3,20. */
  const comma = (1.5).toLocaleString(navigator.language).includes(',');
  let copied = $state('');
  async function copyRows() {
    try {
      await navigator.clipboard.writeText(toCsv(sorted(), '\t', comma));
      copied = 'Copied. Paste them into a spreadsheet.';
    } catch {
      copied = 'This browser did not let me copy.';
    }
  }
  function download() {
    const rows = sorted();
    const url = URL.createObjectURL(
      new Blob(['\ufeff' + toCsv(rows, comma ? ';' : ',', comma)], { type: 'text/csv' }),
    );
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
  let question = $state<HTMLElement>();
  /** The button that was pressed is gone, so the keyboard goes on from the first question. */
  async function toQuestion() {
    await tick();
    question?.focus({ preventScroll: true });
  }
  const euros = (v: number) => fmt(v, 2);
</script>

<section class="mine" id="your-statement" bind:this={top} aria-labelledby="mine-title">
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
      <div class="reading">
        {#each reading as r, i (i)}
          <div class="tag">
            Read {r.lines}
            {r.lines === 1 ? 'line' : 'lines'} from {r.name}: {euros(r.spent)} went out,
            {euros(r.into)} came in.
            {#if reading.length > 1}
              <button type="button" class="plain" onclick={() => removeFile(i)}>Remove it</button>
            {/if}
            {#if !r.amounts}
              <p class="problem">
                I found no amounts in this file. Open the line below and choose the column.
              </p>
            {/if}
            {#if r.again}
              <p class="problem">
                {r.again} of these lines were already here, so they count twice. If it is the same file,
                remove it.
              </p>
            {/if}
            {#if r.unread.length}
              <details class="problem">
                <summary>
                  {r.unread.length}
                  {r.unread.length === 1 ? 'row does' : 'rows do'} not fit the table, so I left
                  {r.unread.length === 1 ? 'it' : 'them'} out. Show
                </summary>
                <ul>
                  {#each r.unread.slice(0, 50) as row, k (k)}<li>{row}</li>{/each}
                </ul>
              </details>
            {/if}
          </div>
        {/each}
        <details>
          <summary>Something wrong? See the first lines and choose the columns</summary>
          {#each sources as s, i (i)}
            {@const names = s.table.names.map((label, value) => ({ value, label }))}
            {@const some = [{ value: -1, label: 'none' }, ...names]}
            {@const pick = (v: number) => (v < 0 ? null : v)}
            <div class="columns">
              <ul>
                {#each reading[i].first as e, k (k)}
                  <li>
                    {e.date || 'no date'} · {e.text} ·
                    {e.amount === null ? 'no amount' : euros(e.amount)}
                  </li>
                {/each}
              </ul>
              <Select
                label="Description"
                value={s.columns.text}
                options={names}
                onchange={(text) => setColumn(i, { text })}
              />
              <Select
                label={s.columns.moneyIn === null ? 'Amount' : 'Money out'}
                value={s.columns.amount ?? -1}
                options={some}
                onchange={(v) => setColumn(i, { amount: pick(v) })}
              />
              <Select
                label="Money in, if it has its own column"
                value={s.columns.moneyIn ?? -1}
                options={some}
                onchange={(v) => setColumn(i, { moneyIn: pick(v) })}
              />
              <Select
                label="Date"
                value={s.columns.date ?? -1}
                options={some}
                onchange={(v) => setColumn(i, { date: pick(v) })}
              />
              {#if s.columns.moneyIn === null}
                <Button
                  variant="quiet"
                  onclick={() => setColumn(i, { flip: !s.columns.flip, way: null })}
                >
                  Swap money in and money out
                </Button>
              {/if}
            </div>
          {/each}
        </details>
      </div>

      <div
        class="ask"
        class:is-open={asking || working}
        aria-live="polite"
        bind:this={question}
        tabindex="-1"
      >
        {#if runner?.kind === 'failed'}
          <p>Python did not load, so nothing can run. Check your connection and reload the page.</p>
        {:else if asking}
          {@const income = (asking.entries[0].amount ?? 0) > 0}
          {@const guess = trusted && !income ? guesses[asking.key] : undefined}
          {@const n = asking.entries.length}
          <p class="tag">
            What is this?{n > 1 ? ` You have ${n} lines like it.` : ''}
          </p>
          <p class="line">{asking.text}</p>
          {#if asking.also.length && asking.pieces.length <= 2}
            <p class="tag">
              Also written {asking.also.slice(0, 3).join(', ')}{asking.also.length > 3
                ? ` and ${asking.also.length - 3} more ways`
                : ''}.
              <button type="button" class="plain" onclick={() => takeApart(asking.key)}>
                They are not the same
              </button>
            </p>
          {/if}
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
                class:is-guess={(income ? MONEY_IN : guess?.category) === c}
                aria-disabled={working}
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
            <button type="button" class="plain" onclick={() => skip(asking.key)}>
              Skip this one
            </button>
            {#if given.length}
              <button type="button" class="plain" onclick={undo}>Undo the last answer</button>
            {/if}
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
              ? `You skipped ${now.open} ${now.open === 1 ? 'line' : 'lines'}. You can sort them in the list below.`
              : `You sorted ${now.rows.filter((r) => r.by === 'you').length} shops. That covers ${now.you} lines, and the program worked out the other ${now.program}. Look through the list below before you trust it.`}
          </p>
          <p class="tag">
            The first statement takes an answer for most shops. The next one is quicker: open it
            together with the file you download now, and only new shops need you.
          </p>
          <div class="start">
            <Button onclick={download}>Download it sorted</Button>
            <Button variant="quiet" onclick={copyRows}>Copy the rows</Button>
            <span class="tag" role="status">{copied}</span>
          </div>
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
            <span class="swatch by-you"></span>{now.you} lines from your answers,
            <span class="swatch by-program"></span>{now.program} sorted by the program,
            <span class="swatch"></span>{now.open} still open.
            {trusted ? '' : 'It starts to decide alone once it knows three categories.'}
          </p>
        </div>

        {#if trusted || !asking}
          <div class="halves">
            <div>
              <h3>
                Where the money went{onlyOld || !entries.some((e) => e.old)
                  ? ''
                  : ', without the old file'}
              </h3>
              {#if money.length}
                <BarList label="Money spent per category" items={money} format={euros} />
              {:else}
                <p class="tag">No spending found. Check the columns above.</p>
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
        {/if}
        <div class="foot">
          {#if asking}<Button variant="quiet" onclick={download}>Download it as it is</Button>{/if}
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
          It decides alone when it is sure enough and has already seen the rarest word of the line,
          usually the shop’s name, in that category. The file you download remembers which answers
          were yours.
        </p>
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
    align-content: start;
    outline: none;
  }
  /* Room for a question, so that the rest stays in place while Python works. */
  .ask.is-open {
    min-height: 15rem;
  }
  .reading {
    display: grid;
    gap: var(--sp-2);
  }
  .reading li {
    display: block;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    overflow-wrap: anywhere;
  }
  .swatch {
    display: inline-block;
    width: 0.7em;
    height: 0.7em;
    margin-right: 0.35em;
    border: 1px solid var(--line-strong);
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
  .choices button[aria-disabled='true'] {
    opacity: 0.6;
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
  .columns ul {
    flex-basis: 100%;
  }
  .problem {
    padding-left: var(--sp-3);
    border-left: 3px solid var(--c-grad);
  }
</style>
