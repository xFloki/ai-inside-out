<!--
  Pattern gallery: five ways to wire model calls together, each replayed on real inputs.

  The diagram is the pattern; the replay sends one input through it. Boxes with a
  amber tab are model calls, plain boxes are ordinary code. Below the diagram, the
  current step shows what the model was sent and what it answered, and the clock
  chart shows which calls ran one after another and which ran at the same time.

  Everything comes from patterns.json, written by
  lessons/m08_agents/l04_patterns/export.py: the prompts, the replies, the token
  counts and the simulated clock. The model is scripted (see tasks.py), the
  plumbing around it is the code in patterns.py.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import {
    Piece,
    Scene,
    FlowDiagram,
    Readout,
    Legend,
    Segmented,
    Timeline,
    prefersReducedMotion,
    isCapturing,
  } from '@kit';
  import { loadData } from '@core/data';
  import {
    diagramEdges,
    diagramNodes,
    doneBefore,
    SHORT_LABEL,
    toBeats,
    toMessages,
    visit,
    type Gallery,
    type Pattern,
    type PatternRun,
    type PatternStep,
  } from './gallery';

  const LESSON = 'm08_agents/l04_patterns';
  const BEAT = 1.5; // seconds of scene per beat
  const SHORT: Record<string, string> = {
    chain: 'Chain',
    route: 'Route',
    sections: 'Sections',
    vote: 'Vote',
    orchestrate: 'Orchestrate',
    evaluate: 'Evaluate',
  };

  let gallery = $state<Gallery | null>(null);
  let patternId = $state('chain');
  let runId = $state('clear');
  let untouched = $state(true);
  let replay = false;
  let width = $state(0);

  onMount(async () => {
    gallery = await loadData<Gallery>(LESSON, 'patterns');
  });

  const ready = $derived(gallery !== null);
  const pattern = $derived<Pattern | null>(
    gallery?.patterns.find((p) => p.id === patternId) ?? null,
  );
  const run = $derived<PatternRun | null>(pattern?.runs.find((r) => r.id === runId) ?? null);
  const beats = $derived(run ? toBeats(run) : []);
  const narrow = $derived(width > 0 && width < 560);
  const nodes = $derived(pattern && run ? diagramNodes(pattern, run, narrow) : []);
  const edges = $derived(pattern ? diagramEdges(pattern, nodes, narrow) : []);
  const messages = $derived(toMessages(beats, edges, BEAT));
  const calls = $derived(run ? run.steps.filter((s) => s.kind === 'llm') : []);

  // One timeline per run: as many steps as the run has beats.
  const tl = $derived.by(() => {
    const n = Math.max(1, beats.length);
    return new Timeline({ duration: n * BEAT, steps: n });
  });
  const k = $derived(Math.min(Math.max(0, beats.length - 1), tl.step));
  const beat = $derived(beats[k]);
  const finished = $derived(beats.length > 0 && k === beats.length - 1);

  // After the learner picks something, play the new run from the start.
  $effect(() => {
    const timeline = tl;
    if (!replay) return;
    replay = false;
    untrack(() => {
      if (!prefersReducedMotion() && !isCapturing()) timeline.play();
    });
  });

  function pickPattern(id: string) {
    const next = gallery?.patterns.find((p) => p.id === id);
    if (!next) return;
    untouched = false;
    replay = true;
    patternId = id;
    runId = next.runs[0].id;
  }

  function pickRun(id: string) {
    untouched = false;
    replay = true;
    runId = id;
  }

  function reset() {
    tl.reset();
    patternId = 'chain';
    runId = 'clear';
    untouched = true;
  }

  const label = (id: string) => {
    const full = pattern?.nodes.find((n) => n.id === id)?.label ?? id;
    return narrow ? (SHORT_LABEL[full] ?? full) : full;
  };
  const seconds = (s: number) => `${s.toFixed(1)} s`;
  const firstLine = (text: string) => text.split('\n')[0];

  function stepTitle(step: PatternStep): string {
    if (!run) return '';
    const rounds = run.steps.filter((s) => s.node === step.node).length;
    return rounds > 1 ? `${label(step.node)}, round ${visit(run, step)}` : label(step.node);
  }

  function explain(): string {
    if (!run || !beat) return '';
    if (k === 0) return `The input arrives: ${run.label.toLowerCase()}.`;
    if (finished) {
      return `Done: ${run.outcome}. ${run.summary.calls} model ${run.summary.calls === 1 ? 'call' : 'calls'}, ${run.summary.tokens} tokens, ${seconds(run.summary.seconds)} on the simulated clock.`;
    }
    if (beat.steps.length > 1) {
      const start = beat.steps[0].t_start;
      return `${beat.steps.length} model calls at the same time. The clock moves by the slowest one, ${seconds(beat.clock - start)}, not by the sum.`;
    }
    const step = beat.steps[0];
    if (step.kind === 'code') {
      return `${label(step.node)} is ordinary code, not a model call. It decides: ${step.note.replace(/^after \w+: /, '')}.`;
    }
    return `${stepTitle(step)} is one model call: ${step.input_tokens} tokens in, ${step.output_tokens} out.`;
  }

  // Clock chart geometry, in percent of the run's length.
  const total = $derived(Math.max(run?.summary.seconds ?? 1, 0.1));
  const left = (s: PatternStep) => (s.t_start / total) * 100;
  const span = (s: PatternStep) => Math.max(((s.t_end - s.t_start) / total) * 100, 1.5);
  const isPast = (s: PatternStep) => {
    const index = beats.findIndex((b) => b.steps.includes(s));
    return index >= 0 && index < k;
  };
</script>

<Piece
  id="pattern-gallery"
  title="Pattern gallery"
  data="scripted"
  prompt="Choose Route and send the student discount ticket. Which box gets it wrong, and which box saves the reply?"
  source="lessons/m08_agents/l04_patterns/export.py"
  onreset={reset}
>
  <div class="pick">
    <Segmented
      label="Pattern"
      value={patternId}
      options={(gallery?.patterns ?? []).map((p) => ({ value: p.id, label: SHORT[p.id] ?? p.id }))}
      onchange={pickPattern}
    />
    <Segmented
      label="Input"
      value={runId}
      options={(pattern?.runs ?? []).map((r) => ({ value: r.id, label: r.label }))}
      onchange={pickRun}
    />
  </div>
  {#key `${ready}/${patternId}/${runId}`}
    <Scene timeline={tl} {ready} autoplay={untouched}>
      {#snippet children()}
        {#if !pattern || !run || !beat}
          <p class="loading">Loading…</p>
        {:else}
          <div class="gallery" bind:clientWidth={width}>
            <FlowDiagram
              label={`${pattern.title}: ${run.label}`}
              {nodes}
              {edges}
              {messages}
              t={tl.t}
              active={beat.nodes}
              done={doneBefore(beats, k)}
            />

            <div class="below">
              <!-- Every step is laid out in the same cell and one is visible, so the height never changes. -->
              <section class="now" aria-label="The current step">
                {#each beats as b, i (i)}
                  <div class="panel" class:is-on={i === k} aria-hidden={i !== k}>
                    {#if i === 0}
                      <p class="who">input</p>
                      <p class="text">{run.input}</p>
                    {:else if i === beats.length - 1}
                      <p class="who">
                        {run.end === 'out'
                          ? 'result'
                          : run.result
                            ? 'last draft, not accepted'
                            : 'stopped'}
                      </p>
                      <p class="text">
                        {run.result || 'Nothing is published: the gate stopped the chain.'}
                      </p>
                    {:else}
                      {#each b.steps as step (step.node + step.t_start)}
                        <div class="step" class:is-code={step.kind === 'code'}>
                          <p class="who">
                            {stepTitle(step)}
                            <span class="sort">{step.kind === 'llm' ? 'model call' : 'code'}</span>
                          </p>
                          {#if step.kind === 'llm'}
                            {#if b.steps.length === 1}
                              <p class="tag">sent</p>
                              <p class="text is-prompt">{step.prompt}</p>
                              <p class="tag">answered</p>
                            {:else}
                              <p class="text is-prompt">{firstLine(step.prompt)} …</p>
                            {/if}
                            <p class="text">{step.reply}</p>
                          {:else}
                            <p class="text">{step.note}</p>
                          {/if}
                        </div>
                      {/each}
                    {/if}
                  </div>
                {/each}
              </section>

              <section class="clock" aria-label="When each model call ran, on the simulated clock">
                <p class="who">model calls on the clock</p>
                <ol class="bars">
                  {#each calls as step, i (i)}
                    <li>
                      <span class="name">{firstLine(stepTitle(step))}</span>
                      <span class="track">
                        <span
                          class="bar"
                          class:is-now={beat.steps.includes(step)}
                          class:is-past={isPast(step) || finished}
                          style:left={`${left(step)}%`}
                          style:width={`${span(step)}%`}
                        ></span>
                      </span>
                    </li>
                  {/each}
                </ol>
                <p class="axis"><span>0 s</span><span>{seconds(total)}</span></p>
              </section>
            </div>
          </div>
        {/if}
      {/snippet}

      {#snippet caption()}
        {explain()}
      {/snippet}

      {#snippet position()}
        step {k + 1}/{Math.max(1, beats.length)}
      {/snippet}
    </Scene>
  {/key}

  {#snippet readout()}
    <Readout
      label="model calls"
      hint={run ? `of ${run.summary.calls}` : ''}
      value={beat ? String(beat.calls) : '…'}
      kind="token"
      large
    />
    <Readout label="tokens" hint="so far" value={beat ? String(beat.tokens) : '…'} />
    <Readout label="clock" hint="simulated" value={beat ? seconds(beat.clock) : '…'} />
    <p class="decides">
      <strong>Who decides the path.</strong>
      {pattern?.decided_by ?? ''}
      <br />
      <strong>Use it when.</strong>
      {pattern?.when_to_use ?? ''}
    </p>
    <Legend
      items={[
        { kind: 'token', label: 'model call (scripted)', mark: 'box' },
        { kind: 'neutral', label: 'input or code', mark: 'box' },
        { kind: 'prob', label: 'output', mark: 'box' },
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
  .pick {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3) var(--sp-5);
    margin-bottom: var(--sp-4);
  }
  .gallery {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
  }
  .below {
    display: grid;
    grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  @media (max-width: 720px) {
    .below {
      grid-template-columns: minmax(0, 1fr);
    }
  }
  .now,
  .clock {
    min-width: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .now {
    display: grid;
  }
  .panel {
    grid-area: 1 / 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    visibility: hidden;
  }
  .panel.is-on {
    visibility: visible;
  }
  .step {
    padding-left: var(--sp-2);
    border-left: 3px solid var(--c-token);
  }
  .step.is-code {
    border-left-color: var(--line-strong);
  }
  .who,
  .tag {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .tag {
    margin-top: var(--sp-1);
  }
  .who {
    color: var(--text-2);
  }
  .sort {
    margin-left: var(--sp-2);
    color: var(--text-3);
  }
  .text {
    margin: 2px 0 var(--sp-1);
    font: inherit;
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .text.is-prompt {
    max-height: 9em;
    overflow-y: auto;
    color: var(--text-2);
  }

  .bars {
    list-style: none;
    margin: var(--sp-2) 0 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .bars li {
    display: grid;
    grid-template-columns: 7.75rem minmax(0, 1fr);
    gap: var(--sp-2);
    align-items: center;
  }
  .name {
    font-size: var(--fs-00);
    color: var(--text-2);
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
  }
  .track {
    position: relative;
    height: 10px;
    background: var(--surface);
    border-radius: 2px;
  }
  .bar {
    position: absolute;
    top: 0;
    bottom: 0;
    border: 1px solid var(--line-strong);
    border-radius: 2px;
  }
  .bar.is-past {
    background: color-mix(in oklab, var(--c-token) 45%, var(--surface));
    border-color: transparent;
  }
  .bar.is-now {
    background: var(--c-token);
    border-color: transparent;
  }
  .axis {
    margin: var(--sp-1) 0 0;
    padding-left: calc(7.75rem + var(--sp-2));
    display: flex;
    justify-content: space-between;
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .decides {
    margin: 0;
    flex-basis: 100%;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .decides strong {
    color: var(--text);
    font-weight: 600;
  }
</style>
