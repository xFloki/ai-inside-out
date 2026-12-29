<!--
  FillCode: a piece of code with blanks. The learner completes it, checks it and,
  when the lesson can execute it, runs it. Set on paper in the reading column.

  In lesson MDX (it is an island, so it needs a client directive):

    import { FillCode } from '@kit';

    <FillCode client:visible
      id="gd-update"
      question="Complete the update so that each step moves `w` and `b` downhill."
      code={`
        for step in range(100):
            dw, db = gradients(w, b, x, y)
            w = {{1}}
            b = b - learning_rate * {{2}}
      `}
      blanks={[
        { accept: ['w - learning_rate * dw', 'w - dw * learning_rate'], hint: 'Step against the gradient.' },
        { accept: ['db'] },
      ]}
      explain="The gradient points uphill, so the update subtracts it, scaled by `learning_rate`."
      output="w=0.55 b=1.44"
    />

  A blank is written `{{1}}`, `{{2}}`, … in `code`, numbered from 1 in the order of
  `blanks`. Each number appears once and not inside a comment. Shared indentation and
  empty lines at both ends of `code` are removed, so the prop can be indented in MDX.

  Answers are compared after normalizing (see fill.ts): spaces around operators, commas
  and brackets do not matter, `'a'` equals `"a"`, `0.10` equals `0.1`; case does matter.
  List every variant that is really right (`w - lr * dw`, `w - dw * lr`).

  Enter in a field checks. A wrong blank keeps its text and shows its `hint`. After two
  failed checks the learner may ask for the answer, which does not count as solving.
  What was typed survives a reload of the tab (sessionStorage); solving is saved for the
  lesson by Shell (localStorage).

  From a Svelte wrapper, `run` adds a Run button that executes whatever is in the blanks:

    <FillCode id="gd-steps" question="…" code={CODE} blanks={BLANKS} explain="…"
      run={([lr, steps]) => `loss ${train(Number(lr), Number(steps)).toFixed(4)}`}
      onsolved={() => (unlocked = true)} />

  `run` may be async. What it returns is shown as the output; an error it throws is
  shown in the same box, labeled "Error". Functions cannot cross from MDX into an
  island, so `run` and `onsolved` work from a .svelte wrapper only.

  Text formatting in `question`, `explain` and `hint`: `backticks` become inline code.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import Button from '../Button.svelte';
  import Marks from './Marks.svelte';
  import Shell from './Shell.svelte';
  import {
    blankContext,
    blankWidth,
    fillProblem,
    matchesAnswer,
    parseFill,
    type FillBlank,
  } from './fill';
  import { richParts } from './rich';

  interface Props {
    /** Unique on the page; the key under which completion is saved. Lowercase, digits, dashes. */
    id: string;
    /** The task, in one sentence. */
    question: string;
    /** The source, with `{{1}}`, `{{2}}`, … where the learner types. */
    code: string;
    /** One entry per placeholder: accepted answers, an optional hint, an optional width in ch. */
    blanks: FillBlank[];
    /** Why the answer is right. Shown once the code is solved or revealed. */
    explain: string;
    /** The language, shown as a label above the code and used to find comments. */
    lang?: string;
    /** What the completed program prints. Shown in the output box once solved or revealed. */
    output?: string;
    /** Wrappers only: executes the code with the current blank values and returns what it prints. */
    run?: (values: string[]) => string | Promise<string>;
    /** Wrappers only: called when every blank is right (also when a solved state is restored). */
    onsolved?: () => void;
  }

  let {
    id,
    question,
    code,
    blanks,
    explain,
    lang = 'python',
    output,
    run,
    onsolved,
  }: Props = $props();

  // A broken exercise stops the build with a message for the author.
  (() => {
    const problem = fillProblem(code, blanks, lang);
    if (problem) throw new Error(`FillCode "${id}": ${problem}`);
  })();

  const uid = $props.id();
  const formId = `${uid}-form`;
  const count = $derived(blanks.length);
  const empty = () => blanks.map(() => '');
  const unchecked = () => blanks.map((): string | null => null);

  const lines = $derived(parseFill(code, lang));
  /** Which blank a hint belongs to, said with the code around it. Only needed with several blanks. */
  const contexts = $derived(blanks.map((_, i) => (count > 1 ? blankContext(lines, i) : '')));

  /** What is in each field. */
  let values = $state<string[]>(empty());
  /** What was in each field at the last check (null: never checked). */
  let checked = $state<(string | null)[]>(unchecked());
  /** Checks that left at least one blank wrong. */
  let fails = $state(0);
  /** The learner asked to see the answer. */
  let revealed = $state(false);

  type Verdict = 'right' | 'wrong' | null;
  /** The verdict of the last check. It stays while the learner edits, so the hints stay too. */
  const verdicts = $derived<Verdict[]>(
    blanks.map((blank, i) => {
      const value = checked[i];
      if (value === null) return null;
      return matchesAnswer(value, blank.accept) ? 'right' : 'wrong';
    }),
  );
  /** The mark beside a field: its verdict, until the field is edited. */
  const marks = $derived<Verdict[]>(verdicts.map((v, i) => (values[i] === checked[i] ? v : null)));

  const solved = $derived(!revealed && verdicts.every((v) => v === 'right'));
  const locked = $derived(solved || revealed);
  /** With `run`, the fields stay open after the end so the learner can keep experimenting. */
  const frozen = $derived(locked && !run);
  const missed = $derived(!locked && verdicts.some((v) => v === 'wrong'));
  const rightCount = $derived(verdicts.filter((v) => v === 'right').length);
  const canCheck = $derived(
    !locked && values.some((v) => v.trim() !== '') && values.some((v, i) => v !== checked[i]),
  );
  const hints = $derived(
    blanks
      .map((blank, i) => ({ i, text: blank.hint ?? '', where: contexts[i] }))
      .filter((h) => verdicts[h.i] === 'wrong' && h.text !== ''),
  );

  /** The last run: what came back, and the values it ran with. */
  let result = $state<{ kind: 'output' | 'error'; text: string; values: string[] } | null>(null);
  let running = $state(false);
  let runSeq = 0;
  const stale = $derived(result !== null && result.values.some((v, i) => v !== values[i]));
  /** What the output box shows: the last run, or the expected output once the code is complete. */
  const shown = $derived(
    result ?? (locked && output ? { kind: 'output' as const, text: output } : null),
  );

  let fields = $state<(HTMLInputElement | null)[]>([]);

  /** True while a line is wider than the block: the block then takes focus, so keys can scroll it. */
  let scrolls = $state(false);
  function watchOverflow(node: HTMLElement) {
    void marks; // A mark beside a field makes its line longer: measure again.
    const measure = () => {
      scrolls = node.scrollWidth > node.clientWidth + 1;
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    return () => observer.disconnect();
  }

  const storageKey = $derived(`aio-fill:${id}`);

  function save() {
    try {
      sessionStorage.setItem(storageKey, JSON.stringify({ values, checked, fails, revealed }));
    } catch {
      // Storage may be unavailable (private mode): the exercise still works.
    }
  }

  onMount(() => {
    try {
      const raw = sessionStorage.getItem(storageKey);
      if (!raw) return;
      const saved = JSON.parse(raw) as Record<string, unknown>;
      const list = <T,>(v: unknown, ok: (x: unknown) => x is T): T[] | null =>
        Array.isArray(v) && v.length === count && v.every(ok) ? (v as T[]) : null;
      const savedValues = list(saved.values, (x): x is string => typeof x === 'string');
      const savedChecked = list(
        saved.checked,
        (x): x is string | null => x === null || typeof x === 'string',
      );
      if (!savedValues || !savedChecked) return;
      values = savedValues;
      checked = savedChecked;
      fails = typeof saved.fails === 'number' && saved.fails > 0 ? Math.floor(saved.fails) : 0;
      revealed = saved.revealed === true;
    } catch {
      // A broken entry is ignored.
    }
  });

  $effect(() => {
    if (solved) untrack(() => onsolved?.());
  });

  function edit(i: number, value: string) {
    if (frozen) return;
    values[i] = value;
    save();
  }

  function check(event?: Event) {
    event?.preventDefault();
    if (!canCheck) return;
    checked = [...values];
    if (!blanks.every((blank, i) => matchesAnswer(values[i], blank.accept))) fails += 1;
    save();
  }

  function reveal() {
    values = blanks.map((blank) => blank.accept.find((a) => a.trim() !== '') ?? '');
    checked = unchecked();
    revealed = true;
    save();
  }

  function retry() {
    values = empty();
    checked = unchecked();
    fails = 0;
    revealed = false;
    result = null;
    runSeq++;
    running = false;
    save();
    fields[0]?.focus();
  }

  async function execute() {
    if (!run || running) return;
    const seq = ++runSeq;
    const ranWith = [...values];
    running = true;
    try {
      const text = await run(ranWith);
      if (seq === runSeq) result = { kind: 'output', text: String(text), values: ranWith };
    } catch (error) {
      const text = error instanceof Error ? error.message || error.name : String(error);
      if (seq === runSeq) result = { kind: 'error', text, values: ranWith };
    } finally {
      if (seq === runSeq) running = false;
    }
  }
</script>

{#snippet rich(text: string)}
  {#each richParts(text) as part, i (i)}{#if part.code}<code>
        {part.text}
      </code>{:else}{part.text}{/if}{/each}
{/snippet}

{#snippet field(i: number)}
  <span class="slot">
    <input
      class={[
        'blank',
        marks[i] === 'right' && 'is-right',
        marks[i] === 'wrong' && 'is-wrong',
        revealed && 'is-revealed',
      ]}
      type="text"
      bind:this={fields[i]}
      style={`--w: ${blankWidth(blanks[i])}`}
      value={values[i]}
      oninput={(event) => edit(i, event.currentTarget.value)}
      readonly={frozen}
      aria-label={`Blank ${i + 1} of ${count}${marks[i] === 'right' ? ', correct' : ''}`}
      aria-invalid={marks[i] === 'wrong' ? 'true' : undefined}
      aria-describedby={verdicts[i] === 'wrong' && blanks[i].hint ? `${uid}-hint-${i}` : undefined}
      autocapitalize="off"
      autocomplete="off"
      spellcheck="false"
      enterkeyhint="done"
      maxlength="200"
    />{#if marks[i]}<span class="mark"><Marks kind={marks[i]} size={14} /></span>{/if}
  </span>
{/snippet}

<Shell
  {id}
  kind="Fill in the code"
  {question}
  {solved}
  status={solved ? 'correct' : revealed ? 'revealed' : missed ? 'incorrect' : 'open'}
>
  <form id={formId} class="fill" onsubmit={check} novalidate>
    <p class="lang">{lang}</p>
    <!-- A region that scrolls must be reachable with the keyboard, so it takes focus while it does. -->
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div
      class="code"
      role="group"
      tabindex={scrolls ? 0 : undefined}
      {@attach watchOverflow}
      aria-label={`Code to complete, ${count} ${count === 1 ? 'blank' : 'blanks'}`}
    >
      {#each lines as line, n (n)}
        <div class="line">
          {#each line as segment, s (s)}
            {#if segment.kind === 'blank'}
              {@render field(segment.index)}
            {:else}
              <span class={segment.kind}>{segment.text}</span>
            {/if}
          {/each}
        </div>
      {/each}
    </div>
  </form>

  {#snippet actions()}
    <div class="fill-actions">
      {#if locked}
        <Button variant="quiet" onclick={retry}>Try again</Button>
      {:else}
        <Button type="submit" form={formId} disabled={!canCheck}>Check</Button>
      {/if}
      {#if run}
        <Button variant="quiet" onclick={execute} disabled={running}>
          <svg viewBox="0 0 10 10" width="10" height="10" aria-hidden="true">
            <path
              d="M2 1.2v7.6a.5.5 0 0 0 .76.43l6.1-3.8a.5.5 0 0 0 0-.86l-6.1-3.8A.5.5 0 0 0 2 1.2Z"
            />
          </svg>
          Run
        </Button>
      {/if}
      {#if !locked && fails >= 2}
        <Button variant="quiet" onclick={reveal}>Show the answer</Button>
      {/if}
    </div>
  {/snippet}

  {#snippet feedback()}
    {#if solved}
      <p class="result"><Marks kind="right" /><strong>Correct.</strong></p>
      <p>{@render rich(explain)}</p>
    {:else if revealed}
      <p class="result"><strong>Here is the answer.</strong></p>
      <p>{@render rich(explain)}</p>
    {:else if missed}
      <p class="result"><Marks kind="wrong" /><strong>Not quite.</strong></p>
      {#if count > 1}
        <p>
          {rightCount} of {count} blanks {rightCount === 1 ? 'is' : 'are'} right. Have another look at
          the {count - rightCount === 1 ? 'one' : 'ones'} marked with a cross.
        </p>
      {:else if hints.length === 0}
        <p>Have another look at the blank and check again.</p>
      {/if}
      {#if hints.length > 0}
        <ul class="hints">
          {#each hints as hint (hint.i)}
            <li id={`${uid}-hint-${hint.i}`}>
              {#if hint.where}<code class="where">{hint.where}</code>{/if}
              <span>{@render rich(hint.text)}</span>
            </li>
          {/each}
        </ul>
      {/if}
    {/if}
    {#if shown || running}
      <div
        class={['output', shown?.kind === 'error' && 'is-error', (running || stale) && 'is-stale']}
        data-output={shown?.kind ?? 'running'}
      >
        <p class="output-label">
          {#if running}
            Running
          {:else if shown?.kind === 'error'}
            Error{stale ? ' from the previous run' : ''}
          {:else}
            Output{stale ? ' of the previous run' : ''}
          {/if}
        </p>
        {#if shown}<samp>{shown.text}</samp>{/if}
      </div>
    {/if}
  {/snippet}
</Shell>

<style>
  .fill {
    margin: 0;
    border: 1px solid var(--line);
    border-radius: var(--r-page);
    background: var(--surface-raised);
    min-width: 0;
  }
  .lang {
    margin: 0;
    padding: var(--sp-1) var(--sp-4);
    border-bottom: 1px solid var(--line);
    background: var(--surface-sunk);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.6;
    color: var(--text-2);
  }
  /* Long lines scroll inside the block; the page never does. */
  .code {
    overflow-x: auto;
    /* A soft edge shows where a long line goes on, as in the code blocks of base.css. */
    background:
      linear-gradient(to left, var(--surface-raised) 40%, transparent) right / 2.5rem 100% no-repeat
        local,
      linear-gradient(to left, color-mix(in oklab, var(--text) 22%, transparent), transparent)
        right / 0.75rem 100% no-repeat scroll;
    padding: var(--sp-3) var(--sp-4);
    font-family: var(--font-mono);
    font-size: 0.875rem;
    font-variant-ligatures: none;
    line-height: 2.2;
    tab-size: 4;
    color: var(--text);
  }
  .code:focus-visible {
    outline: var(--focus);
    outline-offset: -2px;
  }
  .line {
    width: max-content;
    min-width: 100%;
    min-height: 2.2em;
    white-space: nowrap;
  }
  .text,
  .comment {
    white-space: pre;
  }
  .comment {
    color: var(--text-2);
  }

  .slot {
    white-space: nowrap;
  }
  .blank {
    box-sizing: border-box;
    width: calc(var(--w) * 1ch + 0.75rem + 3px);
    height: 1.625rem;
    margin: 0;
    padding: 0 0.375rem;
    border: 1.5px solid var(--text-2);
    border-radius: var(--r-chip);
    background: var(--surface);
    color: var(--text);
    font: inherit;
    line-height: 1.2;
    font-variant-ligatures: none;
    transition:
      border-color var(--t-fast) var(--ease),
      background var(--t-fast) var(--ease);
  }
  .blank:hover:not(:read-only) {
    border-color: var(--text);
  }
  .blank:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
    border-radius: var(--r-chip);
  }
  /* The verdict is carried by the border style and the mark beside the field, not by hue. */
  .blank.is-right {
    border-color: var(--text);
    background: transparent;
  }
  .blank.is-wrong {
    border-style: dashed;
    border-color: var(--text);
  }
  .blank.is-revealed {
    background: transparent;
  }
  .blank:read-only {
    cursor: default;
  }
  .mark {
    display: inline-block;
    margin-left: 0.4rem;
    vertical-align: -0.15em;
    line-height: 0;
  }

  /* Shell lays the buttons out; this wrapper only lifts them to a 44px touch target. */
  .fill-actions {
    display: contents;
  }
  .fill-actions.fill-actions :global(.button) {
    min-height: 2.75rem;
  }
  .fill-actions svg {
    flex: none;
    fill: currentColor;
  }

  .hints {
    list-style: none;
    margin: var(--sp-2) 0 0;
    padding: 0;
  }
  .hints li + li {
    margin-top: var(--sp-2);
  }
  .where {
    margin-right: 0.5em;
    white-space: pre;
  }

  .output {
    margin-top: var(--sp-3);
    padding: var(--sp-2) var(--sp-4) var(--sp-3);
    border: 1px solid var(--line);
    border-left: 3px solid var(--line-strong);
    border-radius: var(--r-page);
    background: var(--surface-sunk);
  }
  .output:first-child {
    margin-top: 0;
  }
  /* An error is told apart by its label and a dashed frame, like a wrong blank. */
  .output.is-error {
    border-style: dashed;
    border-left-style: solid;
    border-color: var(--text-2);
    border-left-color: var(--line-strong);
  }
  .output.is-error .output-label {
    color: var(--text);
    font-weight: 600;
  }
  .output-label {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.6;
    color: var(--text-2);
  }
  .output samp {
    display: block;
    margin-top: var(--sp-1);
    font-family: var(--font-mono);
    font-size: 0.875rem;
    font-variant-ligatures: none;
    line-height: 1.6;
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .output.is-stale samp {
    color: var(--text-2);
  }

  @media (max-width: 30rem) {
    .lang,
    .code {
      padding-inline: var(--sp-3);
    }
    .output {
      padding-inline: var(--sp-3);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .blank {
      transition: none;
    }
  }
</style>
