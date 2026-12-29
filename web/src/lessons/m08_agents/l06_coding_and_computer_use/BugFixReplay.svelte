<!--
  Bug-fix replay: a coding agent repairs a small project, one model call at a time.

  Left: the file, with the edit of the current call. Right: the model's words, the
  tool it called and what came back. Below: one lamp per test, as of the last run.

  Everything is in replay.json, written by
  lessons/m08_agents/l06_coding_and_computer_use/export.py: the edits are applied to
  real files and the test output comes from real pytest runs. The model is scripted.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Readout, Legend, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import { shortenRules, testNames, toTurns, type Replay } from './replay';

  const exact = (n: number) => n.toLocaleString('en-US'); // the prose quotes exact counts
  const LESSON = 'm08_agents/l06_coding_and_computer_use';
  const CALLS = 9;
  const tl = new Timeline({ duration: CALLS * 2, steps: CALLS });

  let replay = $state<Replay | null>(null);
  onMount(async () => {
    replay = await loadData<Replay>(LESSON, 'replay');
  });

  const turns = $derived(replay ? toTurns(replay.steps) : []);
  // The picture turns at the start of a step, so pressing "next" answers at once.
  const at = $derived(Math.ceil(tl.t / tl.stepDuration - 1e-6));
  const k = $derived(Math.min(at, Math.max(0, turns.length - 1)));
  const turn = $derived(turns[k]);
  const names = $derived(replay ? testNames(replay.files['test_paging.py']) : []);
  // The file enters the context when the agent reads it, not before.
  const readAt = $derived(turns.findIndex((t) => t.tool === 'read_file'));
  const known = $derived(readAt >= 0 && k >= readAt);

  interface Line {
    n: number | null;
    text: string;
    mark: '' | 'old' | 'new';
  }
  const lines = $derived.by<Line[]>(() => {
    if (!replay || !turn) return [];
    const out: Line[] = [];
    replay.versions[turn.version]
      .trimEnd()
      .split('\n')
      .forEach((text, i) => {
        const edited = turn.edit?.line === i + 1;
        if (edited) out.push({ n: null, text: turn.edit!.old, mark: 'old' });
        out.push({ n: i + 1, text, mark: edited ? 'new' : '' });
      });
    return out;
  });

  const args = (a: Record<string, string>) =>
    Object.entries(a)
      .map(([key, value]) => `${key}: ${value.trim()}`)
      .join(', ');

  const status = (name: string) =>
    !turn?.tests ? 'unknown' : turn.tests.failing.includes(name) ? 'fails' : 'passes';

  const CAPTIONS = [
    'The task says only that tests fail. The system prompt lists two skills by name, and the agent loads the one that fits.',
    'It reproduces the problem before touching anything. Two of five tests fail, and pytest says what each one expected.',
    'It has never seen this project, so it looks around.',
    'Now the code is in the context. Until this call, the model had only read about it in error messages.',
    'A small edit that explains both failures. It looks right. Will all five tests pass?',
    'Both failures are gone and a test that used to pass is now red. Only running the code could show that.',
    'The new message, assert 3 == 2, says what was wrong with the fix. The second edit rounds up.',
    'Five green. Now the agent has evidence that it is done, not just a feeling.',
    'It stops and reports. The report can be checked against the last test run.',
  ];
</script>

<Piece
  id="bug-fix-replay"
  title="A coding agent fixes a bug"
  data="scripted"
  prompt="Step to call 5, read the edit, and guess how many tests will pass. Then step once more."
  source="lessons/m08_agents/l06_coding_and_computer_use/export.py"
  grid={false}
  onreset={() => tl.reset()}
>
  <Scene timeline={tl} ready={replay !== null}>
    {#snippet children()}
      {#if !replay || !turn}
        <p class="loading">Loading…</p>
      {:else}
        <div class="bench">
          <section class="file" class:is-unread={!known} aria-label="The file being fixed">
            <p class="head">
              {replay.edited_file}
              <span class="note">{known ? 'in the context' : 'not read yet'}</span>
            </p>
            <div class="code">
              {#each lines as line, i (i)}<span class="line {line.mark}">
                  <span class="n">{line.mark === 'old' ? '−' : (line.n ?? '')}</span>{line.text ||
                    ' '}
                </span>{/each}
            </div>
          </section>

          <section class="say" aria-label="The current model call">
            {#each turns as t, i (i)}
              <div class="panel" class:is-on={i === k} aria-hidden={i !== k}>
                <p class="who">model, call {i + 1}</p>
                <p class="thought">{t.thought}</p>
                {#if t.tool}
                  <p class="call">{t.tool}({args(t.args)})</p>
                  <p class="who">tool result{t.tool === 'load_skill' ? ', SKILL.md' : ''}</p>
                  <div class="result">{shortenRules(t.result)}</div>
                {/if}
              </div>
            {/each}
          </section>
        </div>

        <ul class="tests" aria-label="Tests, as of the last run">
          {#each names as name (name)}
            <li class={status(name)}>
              <span class="lamp" aria-hidden="true"></span>
              <span class="name">{name}</span>
              <span class="visually-hidden">{status(name)}</span>
            </li>
          {/each}
        </ul>
      {/if}
    {/snippet}

    {#snippet caption()}
      {CAPTIONS[k]}
    {/snippet}

    {#snippet position()}
      call {k + 1}/{CALLS}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout
      label="tests passing"
      hint={turn?.ranTests ? 'just now' : 'last run'}
      value={turn?.tests ? `${turn.tests.passed}/${names.length}` : 'not run'}
      kind="prob"
      large
    />
    <Readout
      label="context"
      hint="tokens, estimated"
      value={turn ? exact(turn.contextTokens) : '…'}
      kind="token"
    />
    <Legend
      items={[
        { kind: 'tool', label: 'tool call', mark: 'box' },
        { kind: 'prob', label: 'test passes', mark: 'dot' },
        { kind: 'grad', label: 'test fails', mark: 'box' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 26rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
  .bench {
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
    gap: var(--sp-5);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  @media (max-width: 820px) {
    .bench {
      grid-template-columns: minmax(0, 1fr);
    }
  }
  .file,
  .say {
    min-width: 0;
  }
  .head {
    margin: 0 0 var(--sp-2);
    color: var(--text);
  }
  .note,
  .who {
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .note {
    margin-left: var(--sp-2);
  }
  .code {
    padding: var(--sp-2) 0;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    min-height: 23rem;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    color: var(--text);
    font-size: var(--fs-00);
    line-height: 1.55;
  }
  .is-unread .code {
    color: var(--text-3);
  }
  .line {
    display: block;
    padding: 0 var(--sp-2) 0 2.4em;
    text-indent: -2.4em; /* a long line continues under its own code, not under the number */
  }
  .line .n {
    display: inline-block;
    width: 2.4em;
    padding-right: 0.8em;
    text-indent: 0;
    text-align: right;
    color: var(--text-3);
  }
  .line.old {
    color: var(--text-2);
    text-decoration: line-through;
    background: color-mix(in oklab, var(--c-grad) 14%, var(--surface));
  }
  .line.old .n {
    display: inline-block;
    text-decoration: none;
  }
  .line.new {
    background: color-mix(in oklab, var(--c-tool) 22%, var(--surface));
    box-shadow: inset 3px 0 0 var(--c-tool);
  }

  /* All calls share one cell, so the height never changes while the replay plays. */
  .say {
    display: grid;
    align-content: start;
  }
  .panel {
    grid-area: 1 / 1;
    min-width: 0;
    visibility: hidden;
  }
  .panel.is-on {
    visibility: visible;
  }
  .who {
    margin: 0 0 2px;
  }
  .thought {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .call {
    margin: 0 0 var(--sp-3);
    padding: 2px var(--sp-2);
    border-left: 3px solid var(--c-tool);
    background: color-mix(in oklab, var(--c-tool) 14%, var(--surface));
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .result {
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-2);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  @media (max-width: 820px) {
    /* Short windows, so that the edit, the call and the buttons fit on one phone screen.
       The shadow at the lower edge says that there is more, and goes away at the end.
       The code itself is always shown whole. */
    .result {
      overflow-y: auto;
      background:
        linear-gradient(var(--inst-bg), var(--inst-bg)) bottom / 100% 14px no-repeat local,
        linear-gradient(transparent, color-mix(in oklab, var(--text) 30%, transparent)) bottom /
          100% 14px no-repeat scroll;
    }
    .result {
      height: calc(8 * 1.5em);
    }
    .code {
      min-height: 0;
    }
  }

  .tests {
    list-style: none;
    margin: var(--sp-4) 0 0;
    padding: var(--sp-3) 0 0;
    border-top: 1px solid var(--line);
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .tests li {
    margin: 0;
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
  }
  .tests li.fails {
    color: var(--text);
  }
  .lamp {
    flex: none;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    border: 2px solid var(--text-3);
  }
  .passes .lamp {
    background: var(--c-prob);
    border-color: var(--c-prob);
  }
  .fails .lamp {
    background: var(--c-grad);
    border-color: var(--c-grad);
    border-radius: 2px;
  }
  .name {
    overflow-wrap: anywhere;
  }
</style>
