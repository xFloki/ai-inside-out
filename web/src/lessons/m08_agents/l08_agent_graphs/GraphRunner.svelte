<!--
  Graph runner: an agent drawn as the graph it is, running one step at a time.

  Top: the nodes and arrows, with the state traveling along the arrows. Middle: the
  saved checkpoints; press one to go back to it. Bottom: the state itself, with the
  keys that the last step wrote.

  Every frame comes from runs.json, written by lessons/m08_agents/l08_agent_graphs/export.py:
  the engine in graph.py really ran, paused, crashed and resumed. The model is scripted.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import {
    Piece,
    Scene,
    FlowDiagram,
    Goal,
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
    KEYS,
    finishedBy,
    runName,
    toEdges,
    toMessages,
    toNodes,
    type Choice,
    type Frame,
    type GraphData,
  } from './runs';

  const LESSON = 'm08_agents/l08_agent_graphs';
  const BEAT = 1.6; // seconds of scene per step of the graph
  const START: Choice = {
    ticket: 'chair',
    answer: 'yes',
    crash: false,
    after: 'restart',
    key: false,
  };
  const TICKETS = [
    { value: 'chair', label: 'Chair, 180 euros' },
    { value: 'lamp', label: 'Lamp, 30 euros' },
    { value: 'no_order', label: 'No order number' },
  ];

  let data = $state<GraphData | null>(null);
  let choice = $state<Choice>({ ...START });
  let width = $state(0);
  let filming = $state(false); // a film has no use for the controls, and needs the room
  let replay = false;
  let resumeAt = 0;

  onMount(async () => {
    filming = isCapturing();
    data = await loadData<GraphData>(LESSON, 'runs');
  });

  const name = $derived(runName(choice));
  const frames = $derived<Frame[]>(data?.runs[name] ?? []);
  const narrow = $derived(width > 0 && width < 700);
  const nodes = toNodes();
  const edges = $derived(data ? toEdges(data, narrow) : []);
  const messages = $derived(toMessages(frames, edges, BEAT));

  // Frame i is complete at t = i * BEAT, so the scene rests on finished steps.
  const tl = $derived.by(() => {
    const n = Math.max(1, frames.length - 1);
    return new Timeline({ duration: n * BEAT, steps: n });
  });
  const k = $derived(
    Math.min(Math.max(0, frames.length - 1), Math.max(0, Math.ceil(tl.t / BEAT - 1e-6))),
  );
  const arrived = $derived(1 - (k - tl.t / BEAT)); // 0 to 1 inside the step that leads to frame k
  const frame = $derived<Frame | undefined>(frames[k]);
  /** The state changes when the nodes have run, not when the message leaves. */
  const written = $derived(arrived >= 0.7);
  const shown = $derived(written ? frame : frames[k - 1]);
  const finished = $derived(frames.length > 0 && k === frames.length - 1 && written);
  const waiting = $derived(written && frames[k + 1]?.event === 'answer');

  const active = $derived.by<string[]>(() => {
    if (!frame) return [];
    if (waiting || frame.event === 'answer') return ['approve'];
    if (finished) return frame.ran.includes('check') ? ['END'] : frame.ran;
    return arrived >= 0.4 ? frame.ran : [];
  });
  const done = $derived(
    finishedBy(frames, written ? k : k - 1).filter((id) => !active.includes(id)),
  );

  $effect(() => {
    const timeline = tl;
    if (!replay) return;
    replay = false;
    untrack(() => {
      if (resumeAt > 0) timeline.seek(resumeAt * BEAT);
      resumeAt = 0;
      if (!prefersReducedMotion() && !isCapturing()) timeline.play();
    });
  });

  function pick(change: Partial<Choice>) {
    // Another answer changes nothing before the pause, so the new run goes on from there.
    const pause = frames.findIndex((f) => f.event === 'answer') - 1;
    resumeAt = change.answer && pause > 0 && k >= pause ? pause : 0;
    replay = true;
    choice = { ...choice, ...change };
  }
  function reset() {
    tl.reset();
    choice = { ...START };
  }
  function goTo(i: number) {
    tl.pause();
    tl.seek(i * BEAT);
  }

  const SAYS: Record<string, string> = {
    read: 'A model reads the ticket. It returns one key, the order number or “none”, and the engine saves the state.',
    lookup: 'A tool looks for the order. The arrow out of here depends on what it found.',
    ask: 'Nothing to look up, so another arrow was taken: ask the customer, and stop.',
    policy:
      'Two nodes run in the same step, on the same copy of the state. Both add to “notes”, and a reducer joins the two lists.',
    decide:
      'Plain code compares the amount with the limit of 50 euros and looks for a late order in the notes.',
    approve: 'The person’s answer becomes a decision, and the decision picks the next arrow.',
    refund: 'The refund is paid, once.',
    write: 'A model writes the reply from what is in the state.',
  };

  function explain(): string {
    if (!frame) return '';
    if (frame.event === 'start')
      return 'The state holds the ticket. Every other key is still empty.';
    if (frame.event === 'crash')
      return 'The money left, and then the connection dropped before the answer came back. The step failed, so nothing was saved.';
    if (frame.event === 'restart')
      return 'Starting again: a new state, and all the finished work is forgotten.';
    if (frame.event === 'answer')
      return `The person says ${choice.answer}. It is written into the saved state, and the run goes on from there.`;
    if (waiting)
      return 'The next node needs a person, so the program can stop here, for a minute or a week. The checkpoint has everything.';
    if (finished && name.startsWith('crash'))
      return frame.refunds > 1
        ? 'Finished, and the customer was paid twice: “refund” ran again and nothing told the payment service it was the same request.'
        : 'Finished. “Refund” ran again, and the payment service recognized the key and did not pay twice.';
    if (frame.ran.includes('check'))
      return frame.state.problem
        ? 'The check wants the amount in the reply. It writes the problem down and the arrow goes back.'
        : 'The amount is there. No arrow is left to follow, and the run ends.';
    if (frame.ran.includes('write') && Number(frame.state.drafts) > 1)
      return 'The second draft sees the problem in the state and fixes it.';
    if (frame.ran.includes('refund') && frames.some((f) => f.event === 'crash'))
      return frame.refunds > 1
        ? 'The refund runs again, and it is paid again.'
        : 'The refund runs again. The key is one the service has seen, so no money moves.';
    return SAYS[frame.ran[0]] ?? '';
  }

  const goalMet = $derived(
    finished && name.startsWith('crash') && frame?.refunds === 1 && frame.model_calls === 3,
  );
</script>

<Piece
  id="graph-runner"
  title="An agent as a graph"
  data="scripted"
  prompt="Step through the chair ticket until the graph stops and waits. Then change what the person says."
  source="lessons/m08_agents/l08_agent_graphs/export.py"
  onreset={reset}
>
  <div class="pick" class:is-filming={filming}>
    <Segmented
      label="Ticket"
      value={choice.ticket}
      options={TICKETS}
      onchange={(v: string) => pick({ ticket: v as Choice['ticket'] })}
    />
    <div class="more">
      {#if choice.ticket === 'chair'}
        <Segmented
          label="The person says"
          value={choice.answer}
          options={[
            { value: 'yes', label: 'Yes' },
            { value: 'no', label: 'No' },
          ]}
          onchange={(v: string) => pick({ answer: v as Choice['answer'] })}
        />
      {:else if choice.ticket === 'lamp'}
        <Toggle
          label="Crash while paying"
          checked={choice.crash}
          onchange={(crash: boolean) => pick({ crash })}
        />
        {#if choice.crash}
          <Segmented
            label="After the crash"
            value={choice.after}
            options={[
              { value: 'restart', label: 'Start again' },
              { value: 'resume', label: 'Resume' },
            ]}
            onchange={(v: string) => pick({ after: v as Choice['after'] })}
          />
          <Toggle
            label="Send a key with the refund"
            checked={choice.key}
            onchange={(key: boolean) => pick({ key })}
          />
        {/if}
      {/if}
    </div>
  </div>

  {#key `${data !== null}/${name}`}
    <Scene timeline={tl} ready={data !== null}>
      {#snippet children()}
        {#if !data || !frame || !shown}
          <p class="loading">Loading…</p>
        {:else}
          <p class="ticket">“{data.tickets[choice.ticket]}”</p>
          <div bind:clientWidth={width}>
            <FlowDiagram
              label="The refund agent as a graph"
              {nodes}
              {edges}
              {messages}
              t={tl.t}
              {active}
              {done}
              compact={narrow}
            />
          </div>

          <div class="saved">
            <span class="who">checkpoints</span>
            <ol>
              {#each frames as f, i (i)}
                <li>
                  <button
                    type="button"
                    class:is-now={i === k && written}
                    class:is-saved={i < k || (i === k && written)}
                    class:is-crash={f.event === 'crash'}
                    aria-label={f.event === 'crash'
                      ? 'Go to the crash'
                      : `Go to checkpoint ${f.step}${f.event === 'answer' ? ', with the answer' : ''}`}
                    onclick={() => goTo(i)}
                  >
                    {f.event === 'crash' ? '×' : f.event === 'answer' ? `${f.step}+` : f.step}
                  </button>
                </li>
              {/each}
            </ol>
          </div>

          <dl class="state" aria-label="The state">
            {#each KEYS as key (key)}
              {@const fresh = written && k > 0 && frame.changed.includes(key)}
              <div class="row" class:is-fresh={fresh} class:is-long={key === 'draft'}>
                <dt>{key === 'drafts' ? 'draft count' : key}</dt>
                <dd>{shown.state[key] || '–'}</dd>
              </div>
            {/each}
          </dl>
        {/if}
      {/snippet}

      {#snippet caption()}
        {explain()}
      {/snippet}

      {#snippet position()}
        checkpoint {shown?.step ?? 0}
      {/snippet}
    </Scene>
  {/key}

  {#snippet readout()}
    <Readout
      label="refunds paid"
      value={String(shown?.refunds ?? 0)}
      kind={(shown?.refunds ?? 0) > 1 ? 'grad' : 'tool'}
      large
    />
    <Readout label="model calls" value={String(shown?.model_calls ?? 0)} kind="token" />
    <Legend
      items={[
        { kind: 'token', label: 'model', mark: 'box' },
        { kind: 'tool', label: 'tool', mark: 'box' },
        { kind: 'neutral', label: 'code, person', mark: 'box' },
      ]}
    />
    <Goal
      id="one-refund"
      label="Turn on the crash with the lamp. Finish with one refund and only 3 model calls."
      met={goalMet}
      success="Resuming saves the finished work. The key makes the repeated step harmless. You need both."
    />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 34rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
  .pick {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    gap: var(--sp-3) var(--sp-5);
    margin-bottom: var(--sp-4);
  }
  .pick.is-filming {
    display: none;
  }
  /* A row of its own with a fixed height, so the graph does not move when a switch adds more. */
  .more {
    flex-basis: 100%;
    min-height: 3.75rem;
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    gap: var(--sp-3) var(--sp-5);
  }
  .ticket {
    margin: 0 0 var(--sp-3);
    max-width: 75ch;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .saved {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-3);
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  .who {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  ol {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    margin: 0;
    padding: 0;
  }
  li {
    margin: 0;
  }
  button {
    min-width: 28px;
    height: 28px;
    padding: 0 6px;
    border: 1px dashed var(--line-strong);
    border-radius: var(--r-chip);
    background: none;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
    cursor: pointer;
  }
  button.is-saved {
    border-style: solid;
    color: var(--text);
    background: var(--surface-raised);
  }
  button.is-crash.is-saved {
    border-color: var(--c-grad);
    background: color-mix(in oklab, var(--c-grad) 22%, var(--surface));
  }
  button.is-now {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }

  .state {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    column-gap: var(--sp-5);
    margin: var(--sp-3) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .row {
    display: grid;
    grid-template-columns: 6.5rem minmax(0, 1fr);
    padding: 3px var(--sp-2);
    border-left: 3px solid transparent;
    border-bottom: 1px solid var(--line);
  }
  .row.is-long {
    grid-column: 1 / -1;
  }
  .row.is-fresh {
    border-left-color: var(--text);
    background: var(--surface-raised);
  }
  dt {
    margin: 0;
    font-weight: 400;
    color: var(--text-3);
  }
  dd {
    margin: 0;
    color: var(--text);
    overflow-wrap: anywhere;
  }
  @media (max-width: 700px) {
    .state {
      grid-template-columns: minmax(0, 1fr);
    }
    .row.is-long dd {
      min-height: 4.8em;
    }
    .row:nth-child(3) dd,
    .row:nth-child(2) dd {
      min-height: 3.2em;
    }
  }
</style>
