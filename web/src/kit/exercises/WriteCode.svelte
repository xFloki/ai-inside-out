<!--
  WriteCode: a short function the learner writes in the lesson itself. Real Python runs it in the
  browser, compares it with the solution on a few calls, and recognizes the usual mistakes.

    import { WriteCode } from '@kit';
    import { merge } from '@lessons/m03_text_to_numbers/l01_tokenization/write';

    <WriteCode client:visible {...merge} />

  The exercise is data (see write-code.ts), so it can cross from MDX into the island. Expected
  results are never written down: they come from running `solution` on the same calls.

  Python is about 6 MB, so it is downloaded only when the learner clicks into the editor or on
  Run. The editor and Python are loaded with `import()`, so other pages do not pay for them.
  For a longer exercise with several steps and its own picture, see src/build/README.md.
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import type { RunnerState } from '../../build/python/python';
  import Code from '../../build/Code.svelte';
  import Button from '../Button.svelte';
  import Marks from './Marks.svelte';
  import Shell from './Shell.svelte';
  import { richParts } from './rich';
  import type { Grade, WriteSpec } from './write-code';

  let {
    id,
    question,
    task,
    given,
    starter,
    solution,
    hints,
    data,
    calls,
    mistakes,
    right,
    after,
    limit,
  }: WriteSpec = $props();

  const uid = $props.id();
  // svelte-ignore state_referenced_locally
  const first = starter.trim();
  // svelte-ignore state_referenced_locally
  const storageKey = `aio:code:${id}:v1`;

  let text = $state(first);
  let grade = $state.raw<Grade | null>(null);
  /** What to say about the last try. */
  let say = $state('');
  let busy = $state(false);
  let hinted = $state(0);
  let revealed = $state(false);
  let python = $state.raw<RunnerState | null>(null);

  const solved = $derived(Boolean(grade?.ok) && !revealed);
  const mark = $derived(
    grade?.error?.line && grade.error.step
      ? { line: grade.error.line, tone: 'error' as const }
      : null,
  );

  // The editor and Python arrive on their own: a page with exercises loads as fast as one without.
  type Tools = {
    Editor: typeof import('../../build/Editor.svelte').default;
    explainError: typeof import('../../build/teacher').explainError;
    startPython: typeof import('../../build/python/shared').startPython;
  };
  let tools = $state.raw<Tools | null>(null);
  onMount(() => {
    try {
      text = localStorage.getItem(storageKey) ?? first;
    } catch {
      // Storage may be unavailable: the exercise works without it.
    }
    let stop = () => {};
    let gone = false;
    Promise.all([
      import('../../build/Editor.svelte'),
      import('../../build/teacher'),
      import('../../build/python/shared'),
    ]).then(([editor, teacher, shared]) => {
      if (gone) return;
      stop = shared.onPython((state) => (python = state));
      tools = {
        Editor: editor.default,
        explainError: teacher.explainError,
        startPython: shared.startPython,
      };
    });
    return () => {
      gone = true;
      stop();
    };
  });

  function remember() {
    try {
      if (text === first) localStorage.removeItem(storageKey);
      else localStorage.setItem(storageKey, text);
    } catch {
      // See above.
    }
  }

  function edited() {
    grade = null;
    say = '';
    remember();
  }

  function verdict(got: Grade): string {
    if (got.error) {
      const { line, step } = got.error;
      const where = step && line ? `Line ${line}. ` : '';
      return where + tools!.explainError(got.error, text, '1');
    }
    if (got.ok) return right;
    if (got.nothing)
      return 'Your function gives back `None`, which is what Python returns when there is no `return`. End it with one.';
    if (got.mistake !== null) return mistakes[got.mistake].say;
    if (text.trim() === first) return 'This is the code you started with. Now it is your turn.';
    const good = got.cases.filter((c) => c.right).length;
    return `${good} of ${got.cases.length} right. Work out the first wrong one by hand, and see where your code goes another way.`;
  }

  async function run() {
    if (busy || !tools) return;
    busy = true;
    grade = null;
    say = '';
    const code = text;
    try {
      const got = await tools.startPython().grade({
        code,
        given,
        data: $state.snapshot(data),
        calls: $state.snapshot(calls),
        solution,
        mistakes: mistakes.map((m) => m.code),
        after: after?.code,
      });
      if (code !== text) return;
      grade = got;
      say = verdict(got);
    } catch (error) {
      say =
        error instanceof Error && error.message === 'stopped'
          ? 'Your code was still running after 8 seconds, so it was stopped. Look for a loop that never ends.'
          : 'Python did not load, so your code cannot run yet. Check your connection and press Run again.';
    } finally {
      busy = false;
    }
  }

  let hintList = $state<HTMLElement>();
  async function hint() {
    if (hinted < hints.length) hinted += 1;
    else revealed = true;
    await tick();
    hintList?.lastElementChild?.scrollIntoView({ block: 'nearest' });
  }

  function startOver() {
    text = first;
    hinted = 0;
    revealed = false;
    edited();
  }
</script>

{#snippet rich(line: string)}
  {#each richParts(line) as part, i (i)}{#if part.code}<code>
        {part.text}
      </code>{:else}{part.text}{/if}{/each}
{/snippet}

<Shell
  {id}
  kind="Write the code"
  {question}
  {solved}
  status={solved ? 'correct' : revealed ? 'revealed' : grade ? 'incorrect' : 'open'}
>
  {#if task}<p class="task">{@render rich(task)}</p>{/if}
  <div class="sheet" onfocusin={() => tools?.startPython()}>
    {#if given}
      <p class="lang">Already there</p>
      <div class="given"><Code code={given.trim()} /></div>
    {/if}
    <p class="lang">
      <span>Your code, in Python</span>
      <span>
        {#if python?.kind === 'loading'}
          loading Python, {Math.round(python.share * 100)}%
        {:else if python?.kind === 'ready'}
          {python.version}
        {/if}
      </span>
    </p>
    {#if tools}
      <tools.Editor
        label="Your code"
        bind:value={text}
        {mark}
        describedby="{uid}-keys"
        onrun={run}
        onchange={edited}
      />
    {:else}
      <div class="given is-waiting">{text}</div>
    {/if}
  </div>

  {#snippet actions()}
    <Button onclick={run} disabled={busy || !tools}>{busy ? 'Running…' : 'Run'}</Button>
    {#if !revealed && !solved}
      <Button variant="quiet" onclick={hint}>
        {hinted < hints.length ? `Hint ${hinted + 1} of ${hints.length}` : 'Show the answer'}
      </Button>
    {/if}
    {#if text !== first || revealed}
      <Button variant="quiet" onclick={startOver}>Start over</Button>
    {/if}
    <p class="keys" id="{uid}-keys">
      {#if !python}The first run downloads Python, about 6 MB. Your code stays in your browser.{/if}
      <span class="by-key">
        <kbd>Ctrl</kbd> <kbd>Enter</kbd> runs it (<kbd>⌘</kbd> on a Mac), <kbd>Esc</kbd> then
        <kbd>Tab</kbd> leaves the editor.
      </span>
    </p>
  {/snippet}

  {#snippet feedback()}
    {#if say}
      <p class="result">
        <Marks kind={grade?.ok ? 'right' : 'wrong'} />
        <strong>
          {grade?.ok ? 'It works.' : grade?.error || !grade ? 'It stopped.' : 'Not yet.'}
        </strong>
      </p>
      <p>{@render rich(say)}</p>
    {/if}
    {#if grade?.cases.length}
      <ul class="cases">
        {#each grade.cases as { call, got, want, right: agrees } (call)}
          <li>
            <Marks kind={agrees ? 'right' : 'wrong'} size={14} />
            <div>
              <span class="call">{call}</span>
              <span class="visually-hidden">{agrees ? 'right' : 'wrong'}</span>
              <span class="row"><i>gives</i> {got}</span>
              {#if !agrees}<span class="row"><i>should give</i> {want}</span>{/if}
            </div>
          </li>
        {/each}
      </ul>
    {/if}
    {#if grade?.printed}
      <div class="output">
        <p class="output-label">Your code printed</p>
        <samp>{grade.printed.trimEnd()}</samp>
      </div>
    {/if}
    {#if grade?.after && after}
      <p class="use">{@render rich(after.say)}</p>
      <div class="output">
        <p class="output-label">Printed with your function</p>
        <samp>{grade.after}</samp>
      </div>
    {/if}
    {#if hinted}
      <ol class="hints" bind:this={hintList}>
        {#each hints.slice(0, hinted) as line (line)}<li>{@render rich(line)}</li>{/each}
      </ol>
    {/if}
    {#if revealed}
      <div class="output">
        <p class="output-label">One way to write it</p>
        <Code code={solution.trim()} />
      </div>
    {/if}
    {#if limit}<p class="limit">{@render rich(limit)}</p>{/if}
  {/snippet}
</Shell>

<style>
  .task {
    margin: 0 0 var(--sp-4);
  }
  .sheet {
    border: 1px solid var(--line);
    border-radius: var(--r-page);
    background: var(--surface-raised);
    min-width: 0;
    overflow: hidden;
  }
  .lang {
    display: flex;
    justify-content: space-between;
    gap: var(--sp-3);
    margin: 0;
    padding: var(--sp-1) var(--sp-4);
    border-bottom: 1px solid var(--line);
    background: var(--surface-sunk);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.6;
    color: var(--text-2);
  }
  .given {
    padding: var(--sp-3) var(--sp-4);
    font-family: var(--font-mono);
    font-size: 0.875rem;
    font-variant-ligatures: none;
    line-height: 1.6;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    color: var(--text-2);
  }
  /* Code.svelte draws a sheet of its own. Here the frame is already there. */
  .given :global(pre),
  .output :global(pre) {
    margin: 0;
    padding: 0;
    border: 0;
    background: none;
    font: inherit;
  }
  .output :global(pre) {
    margin-top: var(--sp-1);
    font-family: var(--font-mono);
    font-size: 0.875rem;
    line-height: 1.6;
  }
  .given + .lang {
    border-top: 1px solid var(--line);
  }
  /* The room of the editor before it arrives: its line numbers and its line height. */
  .is-waiting {
    padding-left: 3.3em;
    font-size: var(--fs-1);
    line-height: 1.65;
    color: var(--text);
  }
  .keys {
    flex-basis: 100%;
    margin: 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  @media (hover: none) and (pointer: coarse) {
    .by-key {
      display: none;
    }
  }
  .cases {
    display: grid;
    gap: var(--sp-3);
    margin: var(--sp-4) 0 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: 0.875rem;
    font-variant-ligatures: none;
    line-height: 1.5;
  }
  .cases li {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 0.6em;
  }
  .cases li > :global(svg) {
    margin-top: 0.25em;
  }
  .call,
  .row {
    display: block;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .row i {
    font-family: var(--font-body);
    font-style: normal;
    color: var(--text-2);
  }
  .use {
    margin-top: var(--sp-4) !important;
  }
  .output {
    margin-top: var(--sp-3);
    padding: var(--sp-2) var(--sp-4) var(--sp-3);
    border: 1px solid var(--line);
    border-left: 3px solid var(--line-strong);
    border-radius: var(--r-page);
    background: var(--surface-sunk);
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
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .hints {
    margin: var(--sp-4) 0 0;
    padding-left: 1.4em;
  }
  .hints li + li {
    margin-top: var(--sp-2);
  }
  .limit {
    margin-top: var(--sp-4) !important;
    font-size: var(--fs-1);
    color: var(--text-2);
  }
  @media (max-width: 30rem) {
    .lang,
    .given,
    .output {
      padding-inline: var(--sp-3);
    }
  }
</style>
