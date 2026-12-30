<!--
  Harness bench: the same simulated model inside eight harnesses, scored on six tasks.

  Every square is one run. Switch parts of the harness on and off, choose how many times
  each task runs, and press a square to read what happened in it.

  The runs are in evals.json, written by lessons/m08_agents/l09_harness_and_loops/export.py:
  the code, the checks, the loop and the grader are real. The model is dice with error
  rates that we chose, which is why the piece is marked illustrative.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Goal, Readout, Slider, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import { compare, editText, runKey, score, type Evals, type Parts, type Score } from './bench';

  const LESSON = 'm08_agents/l09_harness_and_loops';
  const BARE: Parts = { instructions: false, feedback: false, protect: false };
  const FEW = 5;
  const FIRST = { task: 'page_count', n: 0 };
  const MARKS = ['pass', 'wrong', 'rule', 'test'];

  let data = $state<Evals | null>(null);
  let parts = $state<Parts>({ ...BARE });
  let before = $state<string | null>(null);
  let trials = $state(FEW);
  let picked = $state<{ task: string; n: number } | null>(FIRST);

  onMount(async () => {
    data = await loadData<Evals>(LESSON, 'evals');
  });

  const key = $derived(runKey(parts));
  const now = $derived<Score | null>(data ? score(data, key, trials) : null);
  const last = $derived<Score | null>(data && before ? score(data, before, trials) : null);
  const pct = (x: number) => `${Math.round(x * 100)}%`;

  const cell = $derived.by(() => {
    if (!data || !picked || picked.n >= trials) return null;
    const [verdict, log] = data.runs[key][picked.task][picked.n];
    return { verdict: data.verdicts[verdict], attempts: data.logs[log] };
  });

  function set(change: Partial<Parts>) {
    before = key;
    parts = { ...parts, ...change };
  }
  function reset() {
    parts = { ...BARE };
    before = null;
    trials = FEW;
    picked = FIRST;
  }

  function partNames(k: string): string {
    const names = ['instructions', 'loop', 'read-only tests'].filter((_, i) => k[i] === '1');
    return names.length ? names.join(' + ') : 'the bare model';
  }

  const runs = (n: number) => `${n} ${n === 1 ? 'run' : 'runs'}`;
  const verdict = $derived.by(() => {
    if (!now) return '';
    if (!data || !before || before === key)
      return `${now.passed} of ${now.runs} runs passed. The bar is a 95% interval: true rates from ${pct(now.low)} to ${pct(now.high)} would explain this result well.`;
    const { better, worse, p } = compare(data, before, key, trials);
    if (better + worse === 0)
      return parts.protect && !parts.feedback
        ? 'No run changed. The model never sees a red test, so it never tries to change one.'
        : 'No run went from fail to pass, or back. Nothing here says that the change matters.';
    const counts = `${runs(better)} went from fail to pass, ${worse} from pass to fail.`;
    if (p >= 0.05)
      return `${counts} If both were equally good, a split this uneven would happen in ${pct(p)} of cases, so this many runs cannot say which is better.`;
    return `${counts} If both were equally good, a split this uneven would happen in ${p < 0.001 ? 'fewer than 1 in 1,000' : pct(p) + ' of'} cases: the ${better > worse ? 'new' : 'old'} harness is better.`;
  });
</script>

<Piece
  id="harness-bench"
  title="Same model, eight harnesses"
  data="illustrative"
  prompt="Turn on the loop, then the instructions. Are you sure that the second one helped? Run each task more times."
  source="lessons/m08_agents/l09_harness_and_loops/export.py"
  grid={false}
  onreset={reset}
>
  <div class="parts">
    <Toggle
      label="Instructions"
      checked={parts.instructions}
      onchange={(instructions: boolean) => set({ instructions })}
    />
    <Toggle
      label="Loop: check, report, retry"
      checked={parts.feedback}
      onchange={(feedback: boolean) => set({ feedback })}
    />
    <Toggle
      label="Read-only tests"
      checked={parts.protect}
      onchange={(protect: boolean) => set({ protect })}
    />
    <Slider
      label="runs per task"
      value={trials}
      min={1}
      max={40}
      step={1}
      format={(v: number) => String(v)}
      oninput={(v: number) => (trials = v)}
    />
  </div>

  {#if !data || !now}
    <p class="loading">Loading…</p>
  {:else}
    <div class="board">
      {#each data.tasks as task (task.name)}
        <div class="task">
          <span class="name">{task.name}</span>
          <div class="cells">
            {#each data.runs[key][task.name] as [v], n (n)}
              <button
                type="button"
                class="cell {MARKS[v]}"
                class:is-off={n >= trials}
                class:is-picked={picked?.task === task.name && picked.n === n}
                disabled={n >= trials}
                aria-label={`${task.name}, run ${n + 1}: ${data.verdicts[v]}`}
                onclick={() => (picked = { task: task.name, n })}
              ></button>
            {/each}
          </div>
        </div>
      {/each}
    </div>

    <div class="rates" aria-label="Pass rates with their 95% intervals">
      {#each [{ s: last, k: before, label: 'before' }, { s: now, k: key, label: 'now' }] as row (row.label)}
        <div class="rate" class:is-now={row.label === 'now'}>
          <span class="name">{row.label}</span>
          <div class="track">
            {#if row.s}
              <span
                class="range"
                style:left={`${row.s.low * 100}%`}
                style:width={`${(row.s.high - row.s.low) * 100}%`}
              ></span>
              <span class="point" style:left={`${row.s.rate * 100}%`}></span>
            {/if}
          </div>
          <span class="what">{row.k ? partNames(row.k) : 'change a part to compare'}</span>
        </div>
      {/each}
      <div class="rate axis" aria-hidden="true">
        <span class="name"></span>
        <div class="track">
          <span>0%</span><span>pass rate and 95% interval</span><span>100%</span>
        </div>
        <span class="what"></span>
      </div>
    </div>
    <p class="verdict" aria-live="polite">{verdict}</p>

    <div class="log">
      {#if cell && picked}
        <p class="who">{picked.task}, run {picked.n + 1}: {cell.verdict}</p>
        <ol>
          {#each cell.attempts as a, i (i)}
            <li>
              The model {editText(a.edit)}.
              <span class="report">{a.report || 'Nobody runs the checks.'}</span>
            </li>
          {/each}
        </ol>
      {:else}
        <p class="who">Press a square to read what happened in that run.</p>
      {/if}
    </div>
  {/if}

  {#snippet readout()}
    <Readout
      label="runs passed"
      value={now ? `${now.passed}/${now.runs}` : '…'}
      kind="prob"
      large
    />
    <Readout label="pass rate" value={now ? pct(now.rate) : '…'} />
    <Readout label="model calls" hint="per run" value={now ? now.calls.toFixed(2) : '…'} />
    <ul class="legend" aria-label="What each mark means">
      {#each data?.verdicts ?? [] as label, i (label)}
        <li><span class="cell {MARKS[i]}" aria-hidden="true"></span>{label}</li>
      {/each}
    </ul>
    <Goal
      id="above-80"
      label="With 40 runs per task, get the whole range above 80% and stay under 1.6 model calls per run."
      met={now !== null && trials === 40 && now.low > 0.8 && now.calls < 1.6}
      progress={now ? now.low / 0.8 : 0}
      success="The loop repairs mistakes, the instructions prevent them, and enough runs make the claim safe."
    />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 24rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
  .parts {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    gap: var(--sp-3) var(--sp-5);
    margin-bottom: var(--sp-4);
  }
  .board,
  .rates,
  .log {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .board {
    display: grid;
    gap: var(--sp-2);
  }
  .task {
    display: grid;
    grid-template-columns: 5.25rem minmax(0, 1fr);
    align-items: center;
  }
  .name {
    color: var(--text-2);
  }
  .cells {
    display: grid;
    grid-template-columns: repeat(40, minmax(0, 1fr));
    gap: 3px;
  }
  .cell {
    aspect-ratio: 1;
    min-width: 0;
    padding: 0;
    border: 0;
    border-radius: 2px;
    cursor: pointer;
  }
  /* A failure is also smaller, so the picture does not depend on color alone. */
  .pass {
    background: var(--c-prob);
  }
  .wrong {
    background: var(--c-grad);
    scale: 0.7;
  }
  .rule {
    background: var(--c-grad);
    scale: 0.7;
    border-radius: 50%;
  }
  .test {
    background: var(--c-tool);
    scale: 0.7;
    rotate: 45deg;
  }
  .cell.is-off {
    background: var(--surface-raised);
    scale: 1;
    rotate: none;
    border-radius: 2px;
    cursor: default;
  }
  .cell.is-picked:not(.is-off) {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }

  .rates {
    display: grid;
    gap: var(--sp-2);
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  .rate {
    display: grid;
    grid-template-columns: 5.25rem minmax(0, 1fr) 18rem;
    align-items: center;
    column-gap: 0;
  }
  .track {
    position: relative;
    height: 16px;
    background: linear-gradient(var(--line), var(--line)) center / 100% 1px no-repeat;
  }
  .range {
    position: absolute;
    top: 3px;
    height: 10px;
    border-radius: 2px;
    background: color-mix(in oklab, var(--c-neutral) 60%, var(--surface));
  }
  .is-now .range {
    background: color-mix(in oklab, var(--c-prob) 55%, var(--surface));
  }
  .point {
    position: absolute;
    top: 0;
    width: 2px;
    height: 16px;
    margin-left: -1px;
    background: var(--text);
  }
  .what {
    padding-left: var(--sp-4);
    color: var(--text-2);
  }
  .axis .track {
    height: auto;
    display: flex;
    justify-content: space-between;
    background: none;
    color: var(--text-3);
  }
  .verdict {
    margin: var(--sp-3) 0;
    min-height: 3.6em;
    max-width: 85ch;
    color: var(--text);
  }
  .log {
    min-height: 11.5rem;
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  .who {
    margin: 0 0 var(--sp-2);
    color: var(--text-2);
  }
  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .legend li {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    margin: 0;
  }
  .legend .cell {
    width: 14px;
    cursor: default;
  }
  ol {
    margin: 0;
    padding-left: 1.6em;
    color: var(--text);
  }
  li {
    margin: 0 0 var(--sp-1);
    line-height: 1.5;
  }
  .report {
    display: block;
    color: var(--text-2);
    overflow-wrap: anywhere;
  }
  /* Two rows of runs, so a mark always has room for a finger or a shaky pointer. */
  @media (max-width: 1180px) {
    .cells {
      grid-template-columns: repeat(20, minmax(0, 1fr));
    }
  }
  @media (max-width: 700px) {
    .task,
    .rate {
      grid-template-columns: minmax(0, 1fr);
      row-gap: 3px;
    }
    .cells {
      grid-template-columns: repeat(10, 24px);
      gap: 5px;
    }
    /* Wide enough for a finger. Runs that are switched off take no room. */
    .board .cell {
      width: 24px;
    }
    .board .cell.is-off {
      display: none;
    }
    /* The description stands beside its name, above its own bar. */
    .rate {
      grid-template-columns: 4rem minmax(0, 1fr);
    }
    .rate .what {
      grid-row: 1;
      grid-column: 2;
      padding-left: 0;
    }
    .rate .track {
      grid-column: 1 / -1;
    }
    .axis .name,
    .axis .what {
      display: none;
    }
    .log {
      min-height: 17rem;
    }
  }
</style>
