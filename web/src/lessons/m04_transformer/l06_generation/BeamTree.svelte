<!--
  Beam search, one step at a time, on the real model. Every column is one new
  character: each surviving beam proposes its best continuations, all candidates are
  ranked by total log-probability, and only the top few survive.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Legend, Piece, Scene, Timeline, prefersReducedMotion } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { showChar } from '@lessons/m04_transformer/_shared/gpt';
  import { LESSON, type BeamCandidate, type BeamData } from './types';

  const STEPS = 14; // BEAM_TREE["steps"] in export.py
  const tl = new Timeline({ duration: STEPS * 1.4, steps: STEPS });

  let data = $state<BeamData | null>(null);
  let failure = $state<string | null>(null);

  // Real pixels, never scaled: on a narrow screen the tree scrolls sideways and follows the step.
  const COL = 58;
  const ROW = 30;
  const LEFT = 12;
  const TOP = 26; // room for the column numbers
  const HALF = 12; // half the side of a node

  let scroller: HTMLDivElement | undefined = $state();

  const width = $derived(data?.tree.width ?? 3);
  const steps = $derived(data?.tree.steps ?? []);
  const rows = $derived(Math.max(1, ...steps.map((s) => s.length)));
  const W = $derived(LEFT * 2 + (STEPS + 1) * COL);
  const H = $derived(TOP + 10 + rows * ROW);
  // The pruning happens halfway through a step. With reduced motion the steps jump from start to
  // start, so the pruned state is shown at once.
  const still = prefersReducedMotion();
  const decided = $derived(still || tl.step === 0 || tl.stepT >= 0.5 || tl.atEnd);
  const x = (step: number) => LEFT + (step + 1) * COL + COL / 2; // column 0 holds the prompt
  const y = (row: number) => TOP + row * ROW + ROW / 2;

  // The text of each surviving beam after the current step, best first.
  const beams = $derived.by(() => {
    if (!data) return [];
    const upTo = decided ? tl.step : tl.step - 1;
    let texts: string[] = [''];
    let scores: number[] = [0];
    for (let s = 0; s <= upTo; s++) {
      const kept = steps[s].filter((c) => c.kept);
      const nextTexts = kept.map((c) => texts[c.parent] + c.char);
      scores = kept.map((c) => c.score);
      texts = nextTexts;
    }
    return texts.map((text, i) => ({ text, score: scores[i] }));
  });

  // When the new leader comes from a beam that was not leading, the caption says so.
  const overtaker = $derived.by(() => {
    const lead = steps[tl.step]?.[0];
    if (!lead || lead.parent === 0) return null;
    return {
      text: beams[0].text.slice(0, -1),
      char: showChar(lead.char),
      rank: lead.parent + 1,
    };
  });

  // Which kept candidates lie on the path of the current best beam.
  const onBestPath = $derived.by(() => {
    const marks = steps.map(() => -1);
    let row = 0;
    for (let s = decided ? tl.step : tl.step - 1; s >= 0; s--) {
      marks[s] = row;
      row = steps[s][row].parent;
    }
    return marks;
  });

  // Everything to draw: survivors of earlier steps, and every candidate of the current one.
  const marks = $derived.by(() => {
    const out: {
      key: string;
      s: number;
      r: number;
      c: BeamCandidate;
      faded: boolean;
      best: boolean;
    }[] = [];
    for (let s = 0; s <= tl.step && s < steps.length; s++) {
      steps[s].forEach((c, r) => {
        if (!c.kept && s !== tl.step) return;
        out.push({
          key: `${s}-${r}`,
          s,
          r,
          c,
          faded: !c.kept && decided,
          best: c.kept && onBestPath[s] === r,
        });
      });
    }
    return out;
  });

  // Keep the column of the current step in view when the tree is wider than its frame.
  $effect(() => {
    if (!scroller) return;
    scroller.scrollLeft = Math.max(0, x(tl.step) + COL - scroller.clientWidth);
  });

  onMount(() => {
    loadData<BeamData>(LESSON, 'beam')
      .then((loaded) => (data = loaded))
      .catch((error) => (failure = String(error)));
  });
</script>

<Piece
  id="beam-search"
  title="Beam search, step by step"
  data="real"
  prompt="Step forward and watch for a beam that was ranked second or third and later takes the lead."
  source="lessons/m04_transformer/l06_generation/beam_search.py"
  onreset={() => tl.reset()}
>
  {#if failure}
    <p class="status">Could not load the search trace: {failure}</p>
  {:else if !data}
    <p class="status">Loading the search trace…</p>
  {:else}
    <Scene timeline={tl} ready={data !== null}>
      {#snippet children()}
        <div class="scroll" bind:this={scroller}>
          <svg
            viewBox={`0 0 ${W} ${H}`}
            width={W}
            height={H}
            role="img"
            aria-label={`Beam search tree after ${tl.step + 1} of ${STEPS} characters. The best beam reads: ${beams[0]?.text ?? ''}`}
          >
            <text x={x(-1)} y={14} text-anchor="middle" class="axis">prompt</text>
            {#each steps as _, s (s)}
              <text x={x(s)} y={14} text-anchor="middle" class={['axis', { now: s === tl.step }]}>
                {s + 1}
              </text>
            {/each}
            <g class="node root">
              <rect x={x(-1) - HALF} y={y(0) - HALF} width={2 * HALF} height={2 * HALF} rx="4" />
              <text x={x(-1)} y={y(0)} text-anchor="middle" dominant-baseline="central">
                {showChar('\n')}
              </text>
            </g>
            {#each marks as m (m.key)}
              <line
                x1={x(m.s - 1) + HALF}
                y1={y(m.s > 0 ? m.c.parent : 0)}
                x2={x(m.s) - HALF}
                y2={y(m.r)}
                class={['edge', { faded: m.faded, best: m.best }]}
              />
              <g class={['node', { faded: m.faded, best: m.best }]}>
                <rect
                  x={x(m.s) - HALF}
                  y={y(m.r) - HALF}
                  width={2 * HALF}
                  height={2 * HALF}
                  rx="4"
                />
                <text x={x(m.s)} y={y(m.r)} text-anchor="middle" dominant-baseline="central">
                  {showChar(m.c.char)}
                </text>
              </g>
            {/each}
          </svg>
        </div>
        <Legend
          items={[
            { kind: 'prob', label: 'best beam so far', mark: 'line' },
            { kind: 'neutral', label: 'dropped', mark: 'dash' },
          ]}
        />
        <ol class="beams" aria-label="Surviving beams, best first">
          {#each beams as beam, i (i)}
            <li class={{ best: i === 0 }}>
              <span class="rank">{i + 1}</span>
              <span class="text">
                <span class="prompt">{showChar('\n')}</span>{[...beam.text].map(showChar).join('')}
              </span>
              <span class="score">log p {fmt(beam.score, 2)}</span>
            </li>
          {/each}
        </ol>
      {/snippet}
      {#snippet caption()}
        <p>
          {#if tl.step === 0}
            The search starts from one beginning, the prompt. Its {width} most likely next characters
            become the first {width} beams. Each column is one new character.
          {:else if !decided}
            Each of the {width} beams proposes its {width} most likely next characters. All
            {steps[tl.step]?.length ?? 0} candidates are scored by the log-probability of the whole sequence
            so far.
          {:else if overtaker}
            “{overtaker.text}” was ranked {overtaker.rank} of {width}. With “{overtaker.char}” it
            takes the lead: it lost less probability on this character than the beams that were
            ahead.
          {:else}
            Only the {width} best candidates survive. The rest are dropped for good, even if they would
            have led somewhere better.
          {/if}
        </p>
      {/snippet}
    </Scene>
  {/if}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) var(--sp-4);
    text-align: center;
    color: var(--text-2);
  }
  .scroll {
    overflow-x: auto;
  }
  svg {
    display: block;
    max-width: none;
    margin-inline: auto;
  }
  .edge {
    stroke: var(--text-3);
    stroke-width: 1.5;
  }
  .edge.faded {
    stroke: var(--line);
    stroke-dasharray: 2 3;
  }
  .edge.best {
    stroke: var(--c-prob);
    stroke-width: 2.5;
  }
  .node rect {
    fill: var(--surface-raised);
    stroke: var(--text-2);
  }
  .node text {
    fill: var(--text);
    font-family: var(--font-mono);
    font-size: 14px;
  }
  .axis {
    fill: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .axis.now {
    fill: var(--text);
  }
  .node.root rect {
    stroke: var(--c-token);
  }
  .node.root text {
    fill: var(--c-token);
  }
  .node.faded rect {
    stroke: var(--line);
    stroke-dasharray: 2 2;
    fill: var(--surface);
  }
  .node.faded text {
    fill: var(--text-3);
  }
  .node.best rect {
    stroke: var(--c-prob);
    stroke-width: 2;
  }
  .beams {
    list-style: none;
    margin: var(--sp-3) 0 0;
    padding: 0;
    display: grid;
    gap: 3px;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
    min-height: 4.6rem;
  }
  .beams li {
    display: grid;
    grid-template-columns: 1.5rem 1fr auto;
    gap: var(--sp-2);
    align-items: baseline;
  }
  .beams .text {
    color: var(--text);
    white-space: pre;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .beams .best .rank {
    color: var(--text);
    box-shadow: inset 0 0 0 2px var(--c-prob);
  }
  .rank {
    text-align: center;
    border-radius: var(--r-chip);
    line-height: 1.5;
  }
  .prompt {
    color: var(--c-token);
  }
  .score {
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
</style>
