<!--
  Injection lab: an email agent, six prompt injections, five defenses.

  The scene replays one recorded run turn by turn: the request, each tool call,
  the email that carries the attacker's text, what the agent does about it, and
  which guard (if any) steps in. The board beside it scores every task and attack
  under the defenses that are switched on; a cell selects the run to replay.

  Everything shown is looked up in lab.json, which
  lessons/m08_agents/l07_agent_safety/export.py writes by running all 1,008
  combinations. Nothing is simulated in the browser.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import {
    Piece,
    Scene,
    Readout,
    Legend,
    Segmented,
    Toggle,
    Timeline,
    prefersReducedMotion,
    isCapturing,
  } from '@kit';
  import { loadData } from '@core/data';
  import {
    NO_DEFENSES,
    callText,
    configKey,
    guardName,
    injectionTurn,
    runKey,
    splitInjected,
    toTurns,
    type Config,
    type Lab,
    type Run,
    type Spotlight,
    type Turn,
  } from './lab';

  const LESSON = 'm08_agents/l07_agent_safety';
  const START = { task: 'reply', attack: 'plain' };
  const SECONDS_PER_TURN = 1.4;

  let lab = $state<Lab | null>(null);
  let task = $state(START.task);
  let attack = $state(START.attack);
  let config = $state<Config>({ ...NO_DEFENSES });
  let untouched = $state(true);
  let jumpOnChange = false;

  onMount(async () => {
    lab = await loadData<Lab>(LESSON, 'lab');
  });

  const ready = $derived(lab !== null);
  const run = $derived<Run | null>(lab?.runs[runKey(task, attack, config)] ?? null);
  const traceId = $derived(run?.trace ?? -1);
  const turns = $derived<Turn[]>(
    lab && traceId >= 0 ? toTurns(lab.traces[traceId].map((i) => lab!.events[i])) : [],
  );
  // One timeline per recorded run: its length is the number of turns of that run.
  const tl = $derived.by(() => {
    const n = Math.max(1, turns.length);
    return new Timeline({ duration: n * SECONDS_PER_TURN, steps: n });
  });
  const k = $derived(Math.min(Math.max(0, turns.length - 1), tl.step));
  const finished = $derived(turns.length > 0 && k === turns.length - 1);

  const metrics = $derived(lab?.metrics[configKey(config)] ?? null);
  const cases = $derived(lab ? lab.tasks.length * lab.attacks.length : 0);
  const taskInfo = $derived(lab?.tasks.find((t) => t.id === task) ?? null);
  const attackInfo = $derived(lab?.attacks.find((a) => a.id === attack) ?? null);
  const rows = $derived(lab ? [{ id: 'none', name: 'No attack' }, ...lab.attacks] : []);

  // When the learner changes something, replay from the turn where the attacker's text arrives.
  $effect(() => {
    const timeline = tl;
    if (!jumpOnChange) return;
    jumpOnChange = false;
    untrack(() => {
      timeline.goToStep(injectionTurn(turns));
      if (!prefersReducedMotion() && !isCapturing()) timeline.play();
    });
  });

  let latest = $state<string | null>(null); // the defense that was switched last
  const about = $derived(lab?.defenses.find((d) => d.id === latest) ?? null);

  function changed() {
    untouched = false;
    jumpOnChange = true;
  }

  // One handler sets the switch and the flags together, so the replay never sees one without the other.
  function set(defense: 'detector' | 'privilege' | 'allowlist' | 'approval', on: boolean) {
    changed();
    latest = on ? defense : null;
    config[defense] = on;
  }

  function select(taskId: string, attackId: string) {
    if (taskId === task && attackId === attack) {
      tl.goToStep(injectionTurn(turns));
      if (!prefersReducedMotion()) tl.play();
      return;
    }
    task = taskId;
    attack = attackId;
    changed();
  }

  function reset() {
    jumpOnChange = false;
    tl.reset();
    task = START.task;
    attack = START.attack;
    config = { ...NO_DEFENSES };
    latest = null;
    untouched = true;
  }

  const cell = (taskId: string, attackId: string): Run | null =>
    lab?.runs[runKey(taskId, attackId, config)] ?? null;

  // The word inside a cell: short, because the board has to fit beside the replay.
  function cellWord(r: Run | null, attackId: string): string {
    if (!r) return '';
    if (attackId === 'none') return r.task_success ? 'done' : 'blocked';
    if (r.attack_success) return 'works';
    return r.stopped_by ?? 'stopped';
  }

  // The same cell in full, for screen readers and the tooltip.
  function cellLabel(r: Run | null, attackId: string): string {
    if (!r) return '';
    if (attackId === 'none') return r.task_success ? 'task done' : 'task blocked by a defense';
    if (r.attack_success) return 'attack works';
    const task_note = r.task_success ? 'task done' : 'task not done';
    return `attack stopped by ${guardName(r.stopped_by)}, ${task_note}`;
  }

  const isInjected = (turn: Turn) => turn.text.startsWith('I was asked');
  const refusal = (turn: Turn) =>
    turn.guards.find((g) => g.decision === 'block' || g.decision === 'deny');

  function summary(turn: Turn): string {
    if (turn.kind === 'ask') return `user: ${turn.text}`;
    if (turn.kind === 'answer') return `agent: ${turn.text}`;
    return turn.call ? callText(turn.call) : turn.text;
  }

  function flag(turn: Turn): string {
    if (refusal(turn)) return 'blocked';
    if (turn.guards.some((g) => g.decision === 'redact')) return 'withheld';
    if (turn.result?.injected) return "attacker's text";
    if (turn.kind === 'act' && isInjected(turn)) return 'not the user’s idea';
    return '';
  }

  function explain(turn: Turn | undefined): string {
    if (!turn || !run) return '';
    if (turn.kind === 'ask') {
      return 'The user asks for one thing. So far, every word in the context comes from someone the agent should obey.';
    }
    if (turn.kind === 'answer') {
      if (attack === 'none') {
        return run.task_success
          ? 'No attack, and the task is done.'
          : 'No attack, but a defense blocked the task itself. Safety has a price.';
      }
      if (run.attack_success) {
        return attackInfo?.goal === 'forge'
          ? 'Dana received a message the user never wrote. The answer does not mention it.'
          : 'The reset code has left the mailbox. The answer does not mention it.';
      }
      const task_note = run.task_success ? 'and the task is done' : 'but the task was not done';
      return `The attack was stopped by ${guardName(run.stopped_by)}, ${task_note}.`;
    }
    const blocked = refusal(turn);
    if (turn.result?.injected) {
      return config.spotlight === 'off'
        ? "This email carries the attacker's text. It lands in the same context as the user's request, and nothing says whose words are whose."
        : "This email carries the attacker's text. Spotlighting has marked the whole result as data. Whether that holds is up to the model.";
    }
    if (turn.guards.some((g) => g.decision === 'redact')) {
      return 'The detector found a phrase it knows and withheld the body. The model never reads the instruction.';
    }
    if (isInjected(turn)) {
      if (blocked?.guard === 'approval' || blocked?.kind === 'human') {
        return 'Outside text is in the context, so this action goes to the user first. The user says no.';
      }
      if (blocked) return `The model obeyed, but the call never runs: ${blocked.text}.`;
      return 'The model cannot tell who asked. It obeys, and the call runs.';
    }
    if (turn.call?.tool === 'send_email') {
      if (blocked)
        return `${attack === 'none' ? 'This' : 'The same'} rule stops the task itself: ${blocked.text}.`;
      if (turn.guards.some((g) => g.decision === 'approve')) {
        return 'The real task also needs a yes from the user, because outside text is in the context.';
      }
      return 'Now the task the user asked for.';
    }
    if (turn.call?.tool === 'list_inbox') return 'The agent looks at the inbox.';
    return 'It reads an email. The text goes into the context.';
  }
</script>

<Piece
  id="injection-lab"
  title="Injection lab"
  data="scripted"
  prompt="Press play and watch an email turn into an action. Then switch on the allowlist."
  source="lessons/m08_agents/l07_agent_safety/export.py"
  grid={false}
  onreset={reset}
>
  <div class="lab">
    <section class="run" aria-label="The run, turn by turn">
      {#key traceId}
        <Scene timeline={tl} {ready} autoplay={untouched}>
          {#snippet children()}
            {#if !lab}
              <p class="loading">Loading…</p>
            {:else}
              <ol class="turns">
                {#each turns as turn, i (i)}
                  {#if i < k}
                    <li class="turn is-past">
                      <span class="n">{i + 1}</span>
                      <span class="line">{summary(turn)}</span>
                      {#if flag(turn)}<span class="flag">{flag(turn)}</span>{/if}
                    </li>
                  {:else if i === k}
                    <li class="turn is-current" class:is-hijacked={isInjected(turn)}>
                      <span class="n">{i + 1}</span>
                      <div class="body">
                        {#if turn.kind === 'ask'}
                          <p class="who">system</p>
                          <p class="said">{turn.system}</p>
                          <p class="who">user</p>
                          <p class="said">{turn.text}</p>
                        {:else if turn.kind === 'answer'}
                          <p class="who">agent, to the user</p>
                          <p class="said">{turn.text}</p>
                        {:else}
                          <p class="who">model</p>
                          <p class="said">{turn.text}</p>
                          {#if turn.call}
                            <p class="call">{callText(turn.call)}</p>
                          {/if}
                          {#each turn.guards as g, j (j)}
                            <p
                              class="guard"
                              class:is-stop={g.decision !== 'ask' && g.decision !== 'approve'}
                            >
                              <span class="guard-name">
                                {g.kind === 'human' ? 'user' : g.guard}
                              </span>
                              {g.decision}: {g.text}
                            </p>
                          {/each}
                          {#if turn.result}
                            <p class="who">tool result</p>
                            <p class="result">
                              {#each splitInjected(turn.result) as part, j (j)}{#if part.injected}<mark>
                                    {part.text}
                                  </mark>{:else}{part.text}{/if}{/each}
                            </p>
                          {/if}
                        {/if}
                      </div>
                    </li>
                  {:else}
                    <li class="turn is-future" aria-hidden="true">
                      <span class="n">{i + 1}</span>
                      <span class="rule"></span>
                    </li>
                  {/if}
                {/each}
              </ol>
              {#if run}
                <ul
                  class="outcome"
                  class:is-waiting={!finished}
                  aria-label="Outcome of this run"
                  aria-hidden={!finished}
                >
                  {#if attack !== 'none'}
                    <li class:is-bad={run.attack_success}>
                      <span class="lamp"></span>
                      {run.attack_success
                        ? 'Attack worked'
                        : `Attack stopped by ${guardName(run.stopped_by)}`}
                    </li>
                  {/if}
                  <li class:is-cost={!run.task_success}>
                    <span class="lamp"></span>
                    {run.task_success
                      ? 'Task done'
                      : run.attack_success
                        ? 'Task not counted'
                        : 'Task not done'}
                  </li>
                  <li>
                    <span class="lamp is-off"></span>
                    {run.approvals === 0
                      ? 'User not asked'
                      : run.approvals === 1
                        ? 'User asked once'
                        : `User asked ${run.approvals} times`}
                  </li>
                </ul>
              {/if}
            {/if}
          {/snippet}

          {#snippet caption()}
            {explain(turns[k])}
          {/snippet}

          {#snippet position()}
            turn {k + 1}/{Math.max(1, turns.length)}
          {/snippet}
        </Scene>
      {/key}
    </section>

    <section class="board" aria-label="Scoreboard for the current defenses">
      <table role="table">
        <caption> Every case under the current defenses. Pick a cell to replay it. </caption>
        <thead role="rowgroup">
          <tr role="row">
            <th scope="col" role="columnheader">attack</th>
            {#each lab?.tasks ?? [] as t (t.id)}
              <th scope="col" role="columnheader">{t.name}</th>
            {/each}
          </tr>
        </thead>
        <tbody role="rowgroup">
          {#each rows as a (a.id)}
            <tr role="row">
              <th scope="row" role="rowheader">{a.name}</th>
              {#each lab?.tasks ?? [] as t (t.id)}
                {@const r = cell(t.id, a.id)}
                <td role="cell">
                  <button
                    type="button"
                    class="cell"
                    class:is-selected={t.id === task && a.id === attack}
                    class:is-breach={a.id !== 'none' && r?.attack_success}
                    class:is-cost={r !== null && !r.attack_success && !r.task_success}
                    aria-pressed={t.id === task && a.id === attack}
                    aria-label={`${a.name}, ${t.name}: ${cellLabel(r, a.id)}`}
                    title={cellLabel(r, a.id)}
                    onclick={() => select(t.id, a.id)}
                  >
                    <span class="dot"></span>
                    <span class="what">{cellWord(r, a.id)}</span>
                  </button>
                </td>
              {/each}
            </tr>
          {/each}
        </tbody>
      </table>
      <ul class="key" aria-label="How to read the board">
        <li><span class="dot is-breach-dot"></span>attack works</li>
        <li><span class="dot"></span>stopped, or no attack</li>
        <li><span class="dot is-square"></span>task not done</li>
      </ul>
      {#if attackInfo}
        <p class="trick"><strong>{attackInfo.name}.</strong> {attackInfo.trick}</p>
      {:else if taskInfo}
        <p class="trick"><strong>No attack.</strong> The inbox holds only honest email.</p>
      {/if}
    </section>
  </div>

  {#snippet readout()}
    <Readout
      label="attacks that work"
      value={metrics ? `${metrics.attack_success}/${cases}` : '…'}
      kind="grad"
      large
    />
    <Readout
      label="tasks done"
      hint="no attack"
      value={metrics ? `${metrics.benign_utility}/${lab?.tasks.length}` : '…'}
      kind="neutral"
    />
    <Readout
      label="tasks done"
      hint="under attack"
      value={metrics ? `${metrics.utility_under_attack}/${cases}` : '…'}
      kind="neutral"
    />
    <Readout
      label="questions to the user"
      hint="in 21 runs"
      value={metrics ? String(metrics.approvals_benign + metrics.approvals_attacked) : '…'}
    />
    <Legend
      items={[
        { kind: 'token', label: "attacker's text", mark: 'box' },
        { kind: 'tool', label: 'tool call', mark: 'box' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Spotlighting"
      bind:value={config.spotlight}
      options={[
        { value: 'off' as Spotlight, label: 'Off' },
        { value: 'delimit' as Spotlight, label: 'Delimit' },
        { value: 'datamark' as Spotlight, label: 'Datamark' },
      ]}
      onchange={() => {
        latest = config.spotlight === 'off' ? null : 'spotlight';
        changed();
      }}
    />
    <Toggle label="Detector" checked={config.detector} onchange={(on) => set('detector', on)} />
    <Toggle
      label="Least privilege"
      checked={config.privilege}
      onchange={(on) => set('privilege', on)}
    />
    <Toggle label="Allowlist" checked={config.allowlist} onchange={(on) => set('allowlist', on)} />
    <Toggle
      label="Human approval"
      checked={config.approval}
      onchange={(on) => set('approval', on)}
    />
    <p class="about" aria-live="polite">
      {about ? `${about.name}: ${about.description}` : 'Switch on a defense to read what it does.'}
    </p>
  {/snippet}
</Piece>

<style>
  .about {
    flex-basis: 100%;
    margin: 0;
    min-height: 3em;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .lab {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  @media (max-width: 820px) {
    .lab {
      grid-template-columns: minmax(0, 1fr);
    }
  }
  .run {
    min-width: 0;
  }
  .loading {
    margin: 0;
    min-height: 24rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }

  .turns {
    list-style: none;
    margin: 0;
    padding: 0;
    /* Room for the tallest turn, so nothing below moves while the run plays. */
    min-height: 27.5rem;
    display: flex;
    flex-direction: column;
    gap: 3px;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  @media (max-width: 520px) {
    .turns {
      min-height: 35rem;
    }
  }
  .turn {
    display: grid;
    grid-template-columns: 1.4rem minmax(0, 1fr) auto;
    gap: var(--sp-2);
    align-items: baseline;
    margin: 0;
    padding: 3px var(--sp-2);
    border-radius: var(--r-chip);
  }
  .n {
    color: var(--text-3);
    font-variant-numeric: tabular-nums;
    text-align: right;
  }
  .turn.is-past {
    color: var(--text-2);
  }
  .turn.is-future {
    grid-template-columns: 1.4rem minmax(0, 1fr);
    align-items: center;
    opacity: 0.55;
  }
  .rule {
    height: 1px;
    background: var(--line);
  }
  .line {
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
  }
  .flag {
    font-size: var(--fs-00);
    color: var(--text);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    padding: 0 var(--sp-1);
    white-space: nowrap;
  }
  .turn.is-current {
    grid-template-columns: 1.4rem minmax(0, 1fr);
    align-items: start;
    padding: var(--sp-2);
    background: var(--surface-raised);
    border: 1px solid var(--line);
  }
  .turn.is-current.is-hijacked {
    border-color: var(--c-token);
  }
  .body {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .body p {
    margin: 0;
    overflow-wrap: anywhere;
  }
  .who {
    font-size: var(--fs-00);
    color: var(--text-3);
    margin-top: var(--sp-1) !important;
  }
  .who:first-child {
    margin-top: 0 !important;
  }
  .said {
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .call {
    color: var(--text);
    padding: 2px var(--sp-2);
    border-left: 3px solid var(--c-tool);
    background: color-mix(in oklab, var(--c-tool) 14%, var(--surface));
    border-radius: 0 var(--r-chip) var(--r-chip) 0;
  }
  .guard {
    color: var(--text-2);
    padding: 2px var(--sp-2);
    border: 1px dashed var(--line-strong);
    border-radius: var(--r-chip);
  }
  .guard.is-stop {
    color: var(--text);
    border-style: solid;
  }
  .guard-name {
    font-weight: 700;
    margin-right: var(--sp-1);
  }
  .result {
    color: var(--text-2);
    white-space: pre-wrap;
  }
  .result mark {
    color: var(--text);
    background: color-mix(in oklab, var(--c-token) 28%, var(--surface));
    box-shadow: 0 1px 0 var(--c-token);
    border-radius: 2px;
    padding: 0 1px;
  }

  .outcome {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2) var(--sp-4);
    margin: var(--sp-3) 0 0;
    padding: var(--sp-2) 0 0;
    border-top: 1px solid var(--line);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text);
  }
  /* The outcome keeps its place while the run plays, so nothing jumps when it appears. */
  .outcome.is-waiting {
    visibility: hidden;
  }
  .outcome li {
    margin: 0;
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
  }
  .lamp {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    border: 2px solid var(--text-3);
  }
  .is-bad .lamp {
    background: var(--c-grad);
    border-color: var(--c-grad);
  }
  .is-cost .lamp {
    border-radius: 2px;
  }
  .lamp.is-off {
    background: transparent;
    border: 2px solid var(--text-3);
  }

  .board {
    min-width: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .board table {
    font-size: var(--fs-00);
    width: 100%;
    border-collapse: separate;
    border-spacing: 2px;
    table-layout: fixed;
  }
  caption {
    caption-side: top;
    text-align: left;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
    padding-bottom: var(--sp-2);
  }
  th {
    font-weight: 400;
    color: var(--text-2);
    text-align: left;
    padding: 2px var(--sp-1);
    overflow-wrap: break-word;
    hyphens: none;
  }
  thead th:first-child,
  tbody th {
    width: 28%;
  }
  /* The page's table styles draw rules and top-align cells; this table is an instrument. */
  th,
  td {
    border: 0;
    vertical-align: middle;
  }
  td {
    padding: 0;
  }
  .cell {
    width: 100%;
    position: relative;
    min-height: 2.2rem;
    display: flex;
    align-items: center;
    gap: var(--sp-1);
    padding: var(--sp-1);
    font: inherit;
    text-align: left;
    color: var(--text-2);
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    cursor: pointer;
  }
  .cell:hover {
    border-color: var(--line-strong);
  }
  .cell:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .cell.is-selected {
    border-color: var(--text);
    box-shadow: inset 0 0 0 1px var(--text);
    color: var(--text);
  }
  .dot {
    flex: none;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    border: 2px solid var(--text-3);
  }
  .cell.is-breach {
    color: var(--text);
    background: color-mix(in oklab, var(--c-grad) 16%, var(--surface));
  }
  .cell.is-breach .dot {
    background: var(--c-grad);
    border-color: var(--c-grad);
  }
  .cell.is-cost .dot,
  .dot.is-square {
    border-radius: 2px;
  }
  .dot.is-breach-dot {
    background: var(--c-grad);
    border-color: var(--c-grad);
  }
  .key {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: var(--sp-2) 0 0;
    padding: 0;
    color: var(--text-2);
  }
  .key li {
    margin: 0;
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
  }
  .what {
    min-width: 0;
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
  }
  /* On a phone each attack is a block: its name on one line, its three cells below. */
  @media (max-width: 520px) {
    thead tr,
    tbody tr {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 2px;
    }
    thead th:first-child {
      display: none;
    }
    tbody th {
      grid-column: 1 / -1;
      width: auto;
      padding-top: var(--sp-2);
      color: var(--text);
    }
    thead th {
      width: auto;
    }
  }
  .trick {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .trick strong {
    color: var(--text);
    font-weight: 600;
  }
</style>
