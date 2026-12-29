<!--
  Workbench: an exercise you program step by step. On the left the task, the editor and the
  teacher; on the right a picture drawn by the learner's own code.

    <Workbench client:only="svelte" twenty={points} lesson="m01_…/l01_…" next="m02_…/l01_…" />
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { Button, Slider, prefersReducedMotion } from '@kit';
  import { fmt, fmtAuto } from '@core/format';
  import { REPO_URL, lessonHref } from '@core/paths';
  import type { Point } from '@lessons/m01_learning_from_data/l01_linear_regression/gd';
  import Editor from './Editor.svelte';
  import Picture from './Picture.svelte';
  import Rich from './Rich.svelte';
  import { THREE, lineFit } from './line-fit';
  import { PythonRunner, type Frame, type RunnerState, type RunResult } from './python/python';
  import { load, save, type Saved } from './store';
  import { explainError, tellFrame } from './teacher';
  import { VIEWS, askFor, mapRows, numbers, readDrawing } from './view';

  interface Props {
    /** The lesson's 20 points, for training. */
    twenty: Point[];
    /** The lesson this exercise belongs to, and the one to read after it. */
    lesson: string;
    next: string;
  }
  let { twenty, lesson, next }: Props = $props();

  // svelte-ignore state_referenced_locally
  const exercise = lineFit(twenty);
  const { steps } = exercise;
  const ids = steps.map((s) => s.id);

  // ── The learner's work ──
  const stored = load(exercise.id, ids);
  let text = $state<Record<string, string>>(
    Object.fromEntries(steps.map((s) => [s.id, stored.text[s.id] ?? s.starter.trimEnd()])),
  );
  let done = $state<string[]>(stored.done);
  let at = $state(Math.max(0, ids.indexOf(stored.at ?? '1')));
  const step = $derived(steps[at]);
  const reachable = $derived(
    steps.findIndex((s) => !done.includes(s.id)) === -1
      ? steps.length - 1
      : steps.findIndex((s) => !done.includes(s.id)),
  );
  const finished = $derived(done.length === steps.length);
  function remember() {
    const saved: Saved = { text: $state.snapshot(text), done: [...done], at: step.id };
    save(exercise.id, saved);
  }

  // ── Python ──
  let runner = $state<RunnerState>({ kind: 'loading', share: 0 });
  let python: PythonRunner;
  let busy = $state(false);
  let printed = $state('');
  let error = $state<{ line: number } | null>(null);

  const points = $derived(step.data === 'three' ? THREE : twenty);
  const view = $derived(VIEWS[step.data]);
  const request = (upTo: number) => ({
    pieces: [['0', ''], ...steps.slice(0, upTo).map((s) => [s.id, text[s.id]])] as [
      string,
      string,
    ][],
    data: { xs: points.map((p) => p[0]), ys: points.map((p) => p[1]) },
  });

  // ── The teacher ──
  type Note = { from: 'you' | 'teacher'; text: string; code?: string; tone?: 'right' };
  let notes = $state<Note[]>([]);
  let hinted = $state(0);
  let log = $state<HTMLElement>();
  async function add(...more: Note[]) {
    notes = [...notes, ...more].slice(-30);
    await tick();
    if (log) log.scrollTop = log.scrollHeight;
  }
  function hint() {
    if (hinted < step.hints.length) {
      add({ from: 'teacher', text: step.hints[hinted] });
      hinted += 1;
    } else
      add({
        from: 'teacher',
        text: 'Here is one way to write it. Read it line by line before you use it, and watch it run afterward.',
        code: step.solution,
      });
  }

  // ── The picture ──
  let knobs = $state({ w: 1, b: 0 });
  let map = $state.raw<(number | null)[] | null>(null);
  let drawing = $state.raw<ReturnType<typeof readDrawing>>({
    curve: null,
    heights: null,
    loss: null,
    slope: null,
  });
  let path = $state.raw<[number, number][]>([]);
  let walked = $state(0);
  let walking = $state(false);

  let drawBusy = false;
  let drawAgain = false;
  /** Asks the learner's functions for the current knobs. While one answer is on its way, only the newest question waits. */
  async function redraw() {
    if (drawBusy) return void (drawAgain = true);
    drawBusy = true;
    try {
      const { w, b } = knobs;
      const xs = points.map((p) => p[0]);
      drawing = readDrawing(await python.draw({ ask: askFor(view, xs, w, b) }));
    } catch {
      // The worker was stopped; the next run draws again.
    }
    drawBusy = false;
    if (drawAgain) {
      drawAgain = false;
      redraw();
    }
  }
  async function repaint() {
    redraw();
    if (!step.map) return;
    const { id } = step;
    const got = await python.draw({ ask: { map: ['loss', mapRows(view)] } }).catch(() => null);
    if (got && id === step.id) map = numbers(got.map);
  }
  function turn(next: Partial<typeof knobs>) {
    knobs = { ...knobs, ...next };
    redraw();
  }

  function walkTo(k: number) {
    walked = Math.min(path.length - 1, Math.max(0, Math.round(k)));
    const [w, b] = path[walked];
    turn({ w, b });
  }
  let timer: ReturnType<typeof setInterval> | undefined;
  function stopWalking() {
    clearInterval(timer);
    walking = false;
  }
  function walk() {
    if (prefersReducedMotion()) return walkTo(path.length - 1);
    if (walked >= path.length - 1) walkTo(0);
    walking = true;
    clearInterval(timer);
    timer = setInterval(() => {
      if (walked >= path.length - 1) stopWalking();
      else walkTo(walked + 1);
    }, 110);
  }

  // ── Watching the code run ──
  let frames = $state.raw<Frame[]>([]);
  let cut = $state(false);
  let watching = $state<number | null>(null);
  const frame = $derived(watching === null ? null : frames[watching]);
  const focus = $derived.by(() => {
    const l = frame?.locals;
    if (!l) return null;
    const hit = points.findIndex(([x, y]) => l.x === x && l.y === y);
    if (hit >= 0) return hit;
    return typeof l.i === 'number' && points[l.i] ? l.i : null;
  });
  const mark = $derived(
    frame
      ? { line: frame.line, tone: 'now' as const }
      : error
        ? { line: error.line, tone: 'error' as const }
        : null,
  );
  function watchAt(i: number) {
    stopWalking();
    path = [];
    watching = Math.min(frames.length - 1, Math.max(0, i));
    const { w, b } = frames[watching].locals ?? {};
    if (typeof w === 'number' && typeof b === 'number' && (w !== knobs.w || b !== knobs.b))
      turn({ w, b });
  }
  function clearRun() {
    stopWalking();
    frames = [];
    watching = null;
    error = null;
    printed = '';
    path = [];
  }

  // ── Actions ──
  async function run() {
    if (busy || runner.kind !== 'ready') return;
    const { id, calls, watch, spy } = step;
    const code = text[id];
    clearRun();
    busy = true;
    let result: RunResult;
    try {
      result = await python.run({ ...request(at + 1), calls, watch, spy });
    } catch {
      busy = false;
      add({
        from: 'teacher',
        text: 'Your code was still running after 8 seconds, so I stopped it and started Python again. Look for a loop that never ends, or a very large number of steps.',
      });
      return;
    }
    busy = false;
    if (id !== step.id) return;
    printed = result.printed;
    frames = result.frames;
    cut = result.cut;
    const failed = result.error;
    if (failed?.line && failed.step === id) error = { line: failed.line };
    const verdict = failed
      ? (step.checkError?.(failed.type) ?? {
          right: false,
          say: explainError(failed, code, id),
        })
      : step.check(result, code);
    if (verdict.right && !done.includes(id)) done = [...done, id];
    remember();
    add({
      from: 'teacher',
      text: (failed?.step === id && failed.line ? `Line ${failed.line}. ` : '') + verdict.say,
      tone: verdict.right ? 'right' : undefined,
    });
    if (spy && !failed) {
      const visited = result.spied.map(([, w, b]) => [w, b]);
      const whole = [...visited, result.watched].filter(
        (p): p is [number, number] => Array.isArray(p) && p.every((v) => typeof v === 'number'),
      );
      path = whole.length > 1 ? whole : [];
      if (whole.length > 1) {
        walkTo(0);
        walk();
      }
    }
    repaint();
  }

  let heading = $state<HTMLElement>();
  let tabs = $state<HTMLElement>();
  async function open(index: number, move = true) {
    clearRun();
    at = index;
    notes = [];
    hinted = 0;
    map = null;
    drawing = { curve: null, heights: null, loss: null, slope: null };
    knobs = { ...step.knobs };
    remember();
    await tick();
    const tab = tabs?.querySelector<HTMLElement>('[aria-current]');
    if (tabs && tab) tabs.scrollLeft = tab.offsetLeft - tabs.offsetLeft - 16;
    if (move) heading?.focus();
    await prepare();
  }
  /** Runs the steps before this one, and this one if it is solved, so that the picture is there. */
  async function prepare() {
    try {
      await python.run(request(at + (done.includes(step.id) ? 1 : 0)));
      repaint();
    } catch {
      // Python did not start, or was stopped: the page says so.
    }
  }

  function startOver() {
    text[step.id] = step.starter.trimEnd();
    clearRun();
    remember();
  }

  onMount(() => {
    python = new PythonRunner((state) => (runner = state));
    open(at, false);
    return () => {
      stopWalking();
      python.close();
    };
  });

  const program = $derived(steps.map((s) => text[s.id].trim()).join('\n\n\n'));
  let copied = $state(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(`xs = [0, 1, 2]\nys = [1, 3, 2]\n\n\n${program}\n`);
      copied = true;
    } catch {
      copied = false;
    }
  }
</script>

<div class="bench">
  <nav aria-label="Steps of the exercise">
    <ol bind:this={tabs}>
      {#each steps as s, i (s.id)}
        <li>
          <button
            type="button"
            class:is-done={done.includes(s.id)}
            aria-current={i === at ? 'step' : undefined}
            disabled={i > reachable}
            onclick={() => i !== at && open(i)}
          >
            <span class="n">{done.includes(s.id) ? '✓' : s.id}</span>
            {s.short}{#if done.includes(s.id)}<span class="visually-hidden">, done</span>{/if}
          </button>
        </li>
      {/each}
    </ol>
  </nav>

  <div class="columns" class:is-watching={watching !== null}>
    <section class="work" aria-label="Step {step.id}">
      <h2 bind:this={heading} tabindex="-1">{step.title}</h2>
      {#each step.task as line (line)}
        <p class="task"><Rich text={line} /></p>
      {/each}

      <div class="on-instrument code">
        {#key step.id}
          <Editor
            label="Your code for step {step.id}"
            bind:value={text[step.id]}
            inks={exercise.inks}
            {mark}
            onrun={run}
            onchange={() => {
              clearRun();
              remember();
            }}
          />
        {/key}
        <div class="bar">
          <Button onclick={run} disabled={busy || runner.kind !== 'ready'}>
            {busy ? 'Running…' : 'Run'}
          </Button>
          <Button
            variant="quiet"
            onclick={() => watchAt(0)}
            disabled={!frames.length || watching !== null}
          >
            Watch it run
          </Button>
          <button type="button" class="plain" onclick={startOver}>Start over</button>
          <span class="state" role="status">
            {#if runner.kind === 'loading'}
              Loading Python, {Math.round(runner.share * 100)}%
            {:else if runner.kind === 'ready'}
              Python {runner.version}
            {/if}
          </span>
        </div>
        {#if runner.kind === 'loading'}
          <div class="load"><span style:width="{runner.share * 100}%"></span></div>
        {/if}

        {#if frame && watching !== null}
          <div class="watch">
            <p aria-live="polite">
              <strong>Line {frame.line}.</strong>
              <Rich text={tellFrame(frame)} />
            </p>
            {#if Object.keys(frame.shown ?? {}).length}
              <dl>
                {#each Object.entries(frame.shown ?? {}) as [name, value] (name)}
                  <div class:is-new={frame.names.includes(name)}>
                    <dt class={exercise.inks[name] ? `k-${exercise.inks[name]}` : ''}>{name}</dt>
                    <dd>{value.replace(/^-/, '−')}</dd>
                  </div>
                {/each}
              </dl>
            {/if}
            <div class="controls">
              <Button
                variant="quiet"
                onclick={() => watchAt(watching! - 1)}
                disabled={watching === 0}
              >
                Back
              </Button>
              <Button
                onclick={() => watchAt(watching! + 1)}
                disabled={watching === frames.length - 1}
              >
                Next line
              </Button>
              <span class="count">
                {watching + 1} of {frames.length}{cut ? ', then I stop recording' : ''}
              </span>
              <button type="button" class="plain" onclick={() => (watching = null)}>Close</button>
            </div>
          </div>
        {/if}
        {#if printed}
          <pre class="printed" aria-label="What your code printed">{printed}</pre>
        {/if}
      </div>
      <p class="keys" id="editor-keys">
        <kbd>Ctrl</kbd> <kbd>Enter</kbd> runs your code (<kbd>⌘</kbd> on a Mac). <kbd>Esc</kbd> then
        <kbd>Tab</kbd> leaves the editor.
      </p>
    </section>

    <section class="teacher" aria-label="Teacher">
      <h3>Teacher</h3>
      {#if runner.kind === 'failed'}
        <p class="note">
          Python did not load, so your code cannot run yet. Check your connection and try again.
        </p>
        <Button variant="quiet" onclick={() => (python.retry(), prepare())}>Try again</Button>
      {/if}
      <div class="log" role="log" aria-label="Conversation" bind:this={log}>
        {#if !notes.length}
          <p class="note">
            {done.includes(step.id)
              ? 'You have solved this one. Run it again, change it, or move on.'
              : 'Change the code and press Run, and I will tell you what it does. “Watch it run” then goes through it line by line. If you are stuck, ask.'}
          </p>
        {/if}
        {#each notes as note, i (i)}
          <div class="note" class:is-you={note.from === 'you'} class:is-right={note.tone}>
            <p><Rich text={note.text} /></p>
            {#if note.code}
              <pre>{note.code.trimEnd()}</pre>
              <Button
                variant="quiet"
                onclick={() => {
                  text[step.id] = note.code!.trimEnd();
                  clearRun();
                  remember();
                }}
              >
                Put it in the editor
              </Button>
            {/if}
          </div>
        {/each}
      </div>
      {#if done.includes(step.id) && at < steps.length - 1}
        <Button onclick={() => open(at + 1)}>Next: {steps[at + 1].title.toLowerCase()}</Button>
      {/if}
      <div class="asks">
        <button type="button" class="ask is-hint" onclick={hint}>
          {hinted < step.hints.length
            ? `Give me a hint (${hinted + 1} of ${step.hints.length})`
            : 'Show me the answer'}
        </button>
        {#each step.questions as { q, a } (q)}
          <button
            type="button"
            class="ask"
            onclick={() => add({ from: 'you', text: q }, { from: 'teacher', text: a })}
          >
            {q}
          </button>
        {/each}
      </div>
      <p class="who">
        A program with written answers, not an AI model. It runs your code, compares the numbers and
        recognizes common mistakes. Nothing you type leaves your browser.
      </p>
    </section>

    <section class="on-instrument see" aria-label="What your code does">
      <Picture
        {points}
        {view}
        {knobs}
        {map}
        {...drawing}
        {path}
        {walked}
        {focus}
        showMap={step.map}
        showSquares={at === 1 || at === 2}
      />
      <div class="readouts">
        {#if path.length > 1}
          <Button variant="quiet" onclick={() => (walking ? stopWalking() : walk())}>
            {walking ? 'Pause' : 'Play'}
          </Button>
          <Slider
            label="Training step"
            value={walked}
            min={0}
            max={path.length - 1}
            step={1}
            format={(v) => `${v} of ${path.length - 1}`}
            oninput={(v) => {
              stopWalking();
              walkTo(v);
            }}
          />
          <p class="now">
            w {fmtAuto(knobs.w)}, b {fmtAuto(knobs.b)}{drawing.loss === null
              ? ''
              : `, loss ${fmtAuto(drawing.loss)}`}
          </p>
        {:else}
          <Slider
            label="w"
            kind="param"
            value={knobs.w}
            min={view.w[0]}
            max={view.w[1]}
            step={0.05}
            format={(v) => fmt(v, 2)}
            oninput={(w) => turn({ w })}
          />
          <Slider
            label="b"
            kind="param"
            value={knobs.b}
            min={view.b[0]}
            max={view.b[1]}
            step={0.05}
            format={(v) => fmt(v, 2)}
            oninput={(b) => turn({ b })}
          />
          {#if drawing.loss !== null && at > 0}
            <p class="now">loss {fmt(drawing.loss, 2)}</p>
          {/if}
        {/if}
      </div>
    </section>
  </div>

  {#if finished}
    <section class="end">
      <h2>You wrote a training loop</h2>
      <p>
        These are your five steps in one program. The loop inside it is the one that trains neural
        networks: predict, score, find the slopes, take a small step.
      </p>
      <pre>{program}</pre>
      <div class="next">
        <Button onclick={copy}>{copied ? 'Copied' : 'Copy it with three points'}</Button>
        <a href={lessonHref(lesson)}>The lesson behind it</a>
        <a href={`${REPO_URL}/tree/main/lessons/${lesson}`}>The same functions in the repository</a>
        <a href={lessonHref(next)}>Next lesson: the neuron</a>
      </div>
    </section>
  {/if}
</div>

<style>
  .bench {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-5);
  }
  ol {
    display: flex;
    gap: var(--sp-1) var(--sp-5);
    margin: 0;
    padding: 0;
    list-style: none;
    overflow-x: auto;
    border-bottom: 1px solid var(--rule);
  }
  nav button {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    min-height: 2.75rem;
    padding: 0;
    border: 0;
    border-bottom: 3px solid transparent;
    background: none;
    color: var(--text-2);
    font: inherit;
    font-size: var(--fs-1);
    white-space: nowrap;
    cursor: pointer;
  }
  nav button[aria-current] {
    border-color: var(--text);
    color: var(--text);
    font-weight: 650;
  }
  nav button:disabled {
    color: var(--text-3);
    cursor: default;
  }
  .n {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .columns {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .columns > * {
    min-width: 0;
  }
  .on-instrument :global(code) {
    background: var(--surface-raised);
  }
  /* The picture and the teacher stay beside the code. On a phone the teacher comes right after it. */
  @media (max-width: 63.99rem) {
    .columns.is-watching .teacher {
      order: 1;
    }
  }
  @media (min-width: 64rem) {
    .columns {
      grid-template: 'work see' auto 'work teacher' 1fr / minmax(0, 5fr) minmax(0, 7fr);
      gap: var(--sp-5) var(--sp-6);
    }
    .work {
      grid-area: work;
    }
    .see {
      grid-area: see;
    }
    .teacher {
      grid-area: teacher;
    }
    .teacher .log {
      max-height: 17rem;
    }
  }
  h2 {
    outline: none;
    scroll-margin-top: 6rem;
    margin: 0 0 var(--sp-3);
  }
  .task {
    margin-bottom: var(--sp-3);
    font-size: 1.0625rem;
    line-height: 1.55;
  }
  .code,
  .see {
    background: var(--surface);
    color: var(--text);
    border: 1px solid var(--line);
    border-radius: var(--r-inst);
    overflow: hidden;
  }
  .code {
    margin-top: var(--sp-4);
  }
  .bar,
  .controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-3);
  }
  .bar {
    padding: var(--sp-3);
    background: var(--surface-sunk);
    border-top: 1px solid var(--line);
  }
  .state {
    margin-left: auto;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .plain {
    min-height: 2rem;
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
  .load {
    height: 3px;
    background: var(--line);
  }
  .load span {
    display: block;
    height: 100%;
    background: var(--text);
  }
  .watch {
    display: grid;
    gap: var(--sp-3);
    padding: var(--sp-4);
    border-top: 1px solid var(--line);
    font-size: var(--fs-1);
    line-height: 1.5;
  }
  .watch p {
    min-height: 3em;
  }
  dl {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  dl div {
    display: flex;
    gap: 0.6em;
    padding: 0.25em 0.6em;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  dl .is-new {
    border-color: var(--text);
    background: var(--surface-raised);
  }
  dd {
    margin: 0;
  }
  .count {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .controls .plain {
    margin-left: auto;
  }
  .printed {
    margin: 0;
    padding: var(--sp-3) var(--sp-4);
    border-top: 1px solid var(--line);
    font-size: var(--fs-0);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .keys {
    margin-top: var(--sp-2);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .teacher {
    display: grid;
    justify-items: start;
    gap: var(--sp-3);
  }
  h3 {
    margin: 0;
  }
  .log {
    display: grid;
    gap: var(--sp-3);
    width: 100%;
    max-height: 26rem;
    overflow-y: auto;
  }
  .note {
    font-size: 1.0625rem;
    line-height: 1.55;
  }
  .note.is-you {
    justify-self: end;
    padding: 0.3em 0.8em;
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    font-size: var(--fs-1);
  }
  .note.is-right p::before {
    content: '✓ ';
    font-weight: 700;
  }
  .note pre,
  .end pre {
    margin: var(--sp-3) 0;
    padding: var(--sp-3) var(--sp-4);
    background: var(--surface-raised);
    border: 1px solid var(--rule);
    overflow-x: auto;
    font-size: var(--fs-0);
    line-height: 1.6;
  }
  .asks {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
  }
  .ask {
    min-height: 2.25rem;
    padding: 0.3em 0.8em;
    border: 1px solid var(--rule);
    border-radius: var(--r-ctl);
    background: none;
    color: var(--text);
    font: inherit;
    font-size: var(--fs-1);
    text-align: left;
    cursor: pointer;
  }
  .ask:hover {
    border-color: var(--text);
  }
  .ask.is-hint {
    border-color: var(--text-2);
    font-weight: 600;
  }
  .who {
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--text-2);
  }
  .see {
    padding: var(--sp-4);
  }
  .readouts {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-3) var(--sp-5);
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  .now {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
  }
  .end {
    padding-top: var(--sp-5);
    border-top: 1px solid var(--rule-strong);
  }
  .end p {
    max-width: var(--w-text);
  }
  .end pre {
    max-height: 24rem;
    overflow: auto;
  }
  .next {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-3) var(--sp-5);
    font-size: var(--fs-1);
  }
</style>
