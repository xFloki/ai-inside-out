<!--
  StatementStage: the right side of "Teach your bank statement to sort itself". It shows what the
  learner's functions return for the made-up statement, and never works anything out itself.
-->
<script lang="ts">
  import { onDestroy, untrack } from 'svelte';
  import { BarList, Button, LineChart, Select, Slider } from '@kit';
  import { fmtPct } from '@core/format';
  import type { Bench } from '../exercise';
  import type { DrawRequest, DrawResult, Value } from '../python/python';
  import { CATEGORIES, SAMPLE } from './sample';
  import { EXAMPLES, LABELED, type StatementStageSpec } from './statement';

  let { bench }: { bench: Bench<StatementStageSpec> } = $props();
  const stage = $derived(bench.step.stage);

  const REST = SAMPLE.slice(LABELED);
  const RAW = [0, 1, 7, 8, 14, 15, 13].map((i) => SAMPLE[i].text);
  const TRY = ['CAFE LUNA', 'PHARMACY NORTH', 'PARKING EASTGATE', 'TOOLBOX HARDWARE']
    .map((name) => REST.find((l) => l.text.includes(name))?.text)
    .filter((t): t is string => t !== undefined);
  const LAST = 30;

  let kept = $state.raw<string[][] | null>(null);
  let counts = $state.raw<[string, string, number][] | null>(null);
  let scores = $state.raw<[string, number][] | null>(null);
  let tried = $state(TRY[0]);
  type Guess = [category: string, sure: number];
  let guesses = $state.raw<Guess[] | null>(null);
  let enough = $state(0.5);

  const draw = (ask: DrawRequest['ask']): Promise<DrawResult> =>
    bench.python.draw({ ask }).catch(() => ({}));
  const isGuess = (v: Value): v is [string, number] =>
    Array.isArray(v) && typeof v[0] === 'string' && typeof v[1] === 'number';
  const readGuesses = (v: Value[] | undefined): Guess[] | null => {
    const all = v?.[0];
    return Array.isArray(all) && all.length && all.every(isGuess) ? (all as Guess[]) : null;
  };

  async function redraw() {
    const { id } = bench.step;
    if (stage === 'words') {
      const got = await draw({ w: ['words', RAW.map((t) => [t])] });
      if (id !== bench.step.id) return;
      kept = got.w?.every((v) => Array.isArray(v)) ? (got.w as string[][]) : null;
    } else if (stage === 'counts') {
      const got = await draw({ c: ['list_counts', [[EXAMPLES]]] });
      if (id !== bench.step.id) return;
      const all = got.c?.[0];
      counts = Array.isArray(all) && all.length ? (all as [string, string, number][]) : null;
    } else if (stage === 'score') await rescore();
    else if (stage === 'guess') {
      const got = await draw({ g: ['sort_all', [[EXAMPLES, REST.map((l) => l.text)]]] });
      if (id === bench.step.id) guesses = readGuesses(got.g);
    } else if (stage === 'ask' && bench.result) start();
  }
  async function rescore() {
    const got = await draw({ s: ['score_all', [[EXAMPLES, tried]]] });
    const all = got.s?.[0];
    const ok =
      Array.isArray(all) &&
      all.every(isGuess) &&
      (all as [string, number][]).some(([, s]) => s > 0);
    scores = ok ? (all as [string, number][]) : null;
  }

  // ── Step 1: which pieces of a line survived ──
  /** The words of a raw line, each marked as kept if the learner's list still has it. */
  function pieces(text: string, words: string[]) {
    const left = [...words];
    return text.split(' ').map((raw) => {
      const at = left.findIndex((w) => w === raw || w === raw.toLowerCase());
      const word = at < 0 ? null : left.splice(at, 1)[0];
      return { raw, word };
    });
  }

  // ── Step 2: the table of counts ──
  const table = $derived.by(() => {
    if (!counts) return null;
    const words = new Map<string, Record<string, number>>();
    for (const [category, word, n] of counts)
      words.set(word, { ...words.get(word), [category]: n });
    const total = (row: Record<string, number>) => Object.values(row).reduce((a, b) => a + b, 0);
    return [...words].sort((a, b) => total(b[1]) - total(a[1])).slice(0, 12);
  });

  // ── Step 4: what the program decides and what it leaves ──
  const sorted = $derived(
    guesses
      ?.map(([category, sure], i) => ({ ...REST[i], guess: category, sure }))
      .sort((a, b) => b.sure - a.sure) ?? null,
  );
  const alone = $derived(sorted?.filter((l) => l.sure >= enough) ?? []);
  const rightAlone = $derived(alone.filter((l) => l.guess === l.category).length);
  const unsure = $derived.by(() => {
    const seen = new Map<string, (typeof alone)[number]>();
    for (const l of sorted?.slice(alone.length).reverse() ?? [])
      if (!seen.has(l.text.replace(/\d+/g, ''))) seen.set(l.text.replace(/\d+/g, ''), l);
    return [...seen.values()].slice(0, 6);
  });

  // ── Step 5: asking, against going from the top ──
  type Line = { text: string; category: string };
  let asked = $state.raw<[number, number][]>([]);
  let top = $state.raw<[number, number][]>([]);
  let question = $state.raw<Line[]>([]);
  let playing = $state(false);
  let round = 0;

  async function start() {
    const mine = ++round;
    asked = [];
    top = [];
    question = [];
    playing = true;
    const pair = (l: Line): [string, string] => [l.text, l.category];
    const known = [[pair(SAMPLE[0])], [pair(SAMPLE[0])]];
    const rest: Line[][] = [SAMPLE.slice(1), SAMPLE.slice(1)];
    for (let n = 1; n <= LAST; n++) {
      const texts = rest.map((lines) => lines.map((l) => l.text));
      const got = await draw({
        a: ['sort_all', [[known[0], texts[0]]]],
        t: ['sort_all', [[known[1], texts[1]]]],
        next: ['ask_next', [[known[0], texts[0]]]],
      });
      if (mine !== round) return;
      const right = [got.a, got.t].map((g, side) => {
        const all = readGuesses(g);
        return all && n + all.filter(([c], i) => c === rest[side][i].category).length;
      });
      const at = texts[0].indexOf(String(got.next?.[0]));
      if (right[0] === null || right[1] === null || at < 0) break;
      asked = [...asked, [n, right[0]]];
      top = [...top, [n, right[1]]];
      const line = rest[0][at];
      known[0].push(pair(line));
      rest[0].splice(at, 1);
      known[1].push(pair(rest[1].shift()!));
      if (n < LAST) question = [line, ...question].slice(0, 4);
    }
    playing = false;
  }

  $effect(() => {
    void bench.step.id;
    untrack(() => {
      round += 1;
      playing = false;
      kept = counts = scores = guesses = null;
      asked = top = [];
      question = [];
    });
  });
  $effect(() => {
    if (bench.version > 0) untrack(redraw);
  });
  onDestroy(() => (round += 1));
</script>

<div class="stage">
  {#if stage === 'words'}
    <p class="tag">
      {kept ? 'what your function keeps' : 'lines as the bank writes them'}
    </p>
    <ul class="lines">
      {#each RAW as text (text)}
        <li class="raw">
          {#if kept}
            {#each pieces(text, kept[RAW.indexOf(text)]) as piece, i (i)}
              {#if piece.word}<span class="word">{piece.word}</span>{:else}<del>
                  {piece.raw}
                </del>{/if}{' '}
            {/each}
          {:else}{text}{/if}
        </li>
      {/each}
    </ul>
  {:else if stage === 'counts'}
    {#if table}
      <p class="tag">the words your function saw most, and where</p>
      <table>
        <thead>
          <tr>
            <th scope="col">word</th>
            {#each CATEGORIES as c (c)}<th scope="col">{c}</th>{/each}
          </tr>
        </thead>
        <tbody>
          {#each table as [word, row] (word)}
            <tr>
              <th scope="row">{word}</th>
              {#each CATEGORIES as c (c)}
                <td style:--n={Math.min(1, (row[c] ?? 0) / 5)}>{row[c] ?? ''}</td>
              {/each}
            </tr>
          {/each}
        </tbody>
      </table>
    {:else}
      <p class="tag">the {LABELED} lines you sorted by hand</p>
      <ul class="lines">
        {#each EXAMPLES.slice(0, 9) as [text, category], i (i)}
          <li class="pair"><span>{text}</span><span class="category">{category}</span></li>
        {/each}
      </ul>
      <p class="tag">and {LABELED - 9} more</p>
    {/if}
  {:else if stage === 'score'}
    <p class="tag">how well each category explains this line</p>
    <p class="raw big">{tried}</p>
    {#if scores}
      <BarList
        label="Score of each category"
        items={scores.map(([label, value]) => ({ label, value }))}
        max={Math.max(...scores.map((s) => s[1]))}
        format={(v) => v.toExponential(1).replace('-', '−')}
      />
    {:else}
      <p class="empty">No score above 0 yet. The bars appear when your function gives one.</p>
    {/if}
    <Select label="Line" bind:value={tried} options={TRY} width="26rem" onchange={rescore} />
  {:else if stage === 'guess'}
    {#if sorted}
      <div class="strip" aria-hidden="true">
        {#each sorted as line, i (i)}
          <span
            class:is-right={line.guess === line.category}
            class:is-mine={line.sure < enough}
            title={`${line.text}: ${line.guess}, ${fmtPct(line.sure)}`}
          ></span>
        {/each}
      </div>
      <p class="key">
        <span class="strip"><span class="is-right"></span></span> right
        <span class="strip"><span></span></span> wrong
        <span class="strip">
          <span class="is-right is-mine"></span><span class="is-mine"></span>
        </span>
        not sure enough, so it asks
      </p>
      <p class="sum">
        It decides <strong>{alone.length}</strong> of {sorted.length} lines alone, and
        <strong>{rightAlone}</strong> of those are right. It leaves you
        <strong>{sorted.length - alone.length}</strong>.
      </p>
      <Slider
        label="Sure enough"
        kind="prob"
        bind:value={enough}
        min={0.2}
        max={0.9}
        step={0.01}
        format={(v) => fmtPct(v, 0)}
      />
      <p class="tag">{unsure.length ? 'the lines it is least sure of' : 'nothing left to ask'}</p>
      <ul class="lines short">
        {#each unsure as line, i (i)}
          <li class="pair">
            <span>{line.text}</span>
            <span class="category">{line.guess}? {fmtPct(line.sure, 0)}</span>
          </li>
        {/each}
      </ul>
    {:else}
      <p class="tag">{REST.length} lines that nobody has sorted</p>
      <ul class="lines">
        {#each REST.slice(0, 9) as line, i (i)}
          <li class="pair"><span>{line.text}</span><span class="category">?</span></li>
        {/each}
      </ul>
    {/if}
  {:else}
    <p class="tag">right lines, out of {SAMPLE.length}, after each answer</p>
    <LineChart
      label="Right lines after each answer, when your code chooses the question and when you go from the top"
      series={[
        { name: 'your code asks', kind: 'prob', points: asked },
        { name: 'from the top', kind: 'neutral', points: top, dashed: true },
      ]}
      xDomain={[1, LAST]}
      yDomain={[20, 110]}
      xLabel="answers"
      yLabel="right lines"
      height={250}
      legend="legend"
    />
    <p class="tag">
      {question.length ? 'its last questions, newest first' : 'its questions will appear here'}
    </p>
    <ul class="lines short">
      {#each question as line, i (line.text + i)}
        <li class="pair"><span>{line.text}</span><span class="category">{line.category}</span></li>
      {/each}
    </ul>
    {#if asked.length && !playing}
      <Button variant="quiet" onclick={start}>Play it again</Button>
    {/if}
  {/if}
</div>

<style>
  .stage {
    display: grid;
    gap: var(--sp-3);
    align-content: start;
    min-height: 20rem;
    min-width: 0;
  }
  p {
    margin: 0;
  }
  .tag,
  .key {
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .lines {
    display: grid;
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .lines li {
    padding: var(--sp-2) 0;
    border-bottom: 1px solid var(--line);
    overflow-wrap: anywhere;
    line-height: 1.5;
  }
  .lines.short {
    min-height: 9.5rem;
    align-content: start;
  }
  .raw {
    font-family: var(--font-mono);
  }
  .raw.big {
    font-size: var(--fs-1);
    overflow-wrap: anywhere;
  }
  .word {
    padding: 0.1em 0.35em;
    border-radius: 2px;
    background: color-mix(in oklab, var(--c-token) 28%, transparent);
  }
  del {
    color: var(--text-3);
  }
  .pair {
    display: flex;
    justify-content: space-between;
    gap: var(--sp-3);
  }
  .category {
    flex: none;
    font-family: var(--font-ui, inherit);
    color: var(--text-2);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
  }
  th,
  td {
    padding: 0.3rem 0.4rem;
    border-bottom: 1px solid var(--line);
    text-align: center;
    font-weight: 400;
  }
  thead th {
    vertical-align: bottom;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  th:first-child {
    text-align: left;
    font-family: var(--font-mono);
  }
  td {
    background: color-mix(in oklab, var(--c-param) calc(var(--n) * 60%), transparent);
  }
  .empty {
    padding: var(--sp-5) 0;
    color: var(--text-2);
  }
  .strip {
    display: flex;
    flex-wrap: wrap;
    gap: 3px;
  }
  .strip span {
    width: 14px;
    height: 20px;
    border: 1px solid var(--c-prob);
  }
  .strip .is-right {
    background: var(--c-prob);
  }
  .strip .is-mine {
    border-style: dashed;
  }
  .strip .is-mine.is-right {
    background: color-mix(in oklab, var(--c-prob) 25%, transparent);
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-1) var(--sp-2);
  }
  @media (max-width: 40rem) {
    thead th:not(:first-child) {
      writing-mode: vertical-rl;
      padding: 0.3rem 0;
      text-align: left;
    }
    table th,
    table td {
      padding-inline: 0.15rem;
    }
  }
  .sum {
    min-height: 3em;
    line-height: 1.5;
  }
</style>
