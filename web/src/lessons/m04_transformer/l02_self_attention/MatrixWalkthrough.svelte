<!--
  MatrixWalkthrough: self-attention on four tokens, one matrix operation per step.
  While the scene plays, the result of each step fills in cell by cell and the line under the
  matrices spells out the arithmetic. Paused, every cell of the result can be hovered or focused.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import { Piece, Scene, Step, Segmented, Toggle, Legend, captureTarget } from '@kit';
  import { loadData } from '@core/data';
  import { SteppingTimeline } from '@lessons/m04_transformer/_shared/stepping.svelte';
  import Matrix from './Matrix.svelte';
  import {
    LESSON,
    STEP_LABELS,
    buildSteps,
    fillOrder,
    type MatrixSpec,
    type StepsFile,
  } from './walkthrough';

  const ID = 'self-attention-steps';
  const STEP_SECONDS = 3;

  let file = $state<StepsFile | null>(null);
  let failed = $state('');
  let head = $state(0);
  let causal = $state(true);
  let picked = $state<{ id: string; i: number; j: number } | null>(null);
  let capturing = $state(false);

  const tl = new SteppingTimeline({
    duration: STEP_LABELS.length * STEP_SECONDS,
    steps: STEP_LABELS,
  });

  onMount(() => {
    capturing = captureTarget() === ID;
    loadData<StepsFile>(LESSON, 'steps')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  $effect(() => {
    void tl.step;
    untrack(() => (picked = null));
  });

  const steps = $derived(file ? buildSteps(file, head, causal) : []);
  const step = $derived(steps[tl.step]);
  // Matrices with no operator between them stay together, so an equation wraps at its operators.
  const groups = $derived.by(() => {
    const out: { op: string; matrices: MatrixSpec[] }[] = [];
    for (const part of step?.parts ?? []) {
      const last = out[out.length - 1];
      if ('op' in part) out.push({ op: part.op, matrices: [] });
      else if (last && !last.op) last.matrices.push(part);
      else out.push({ op: '', matrices: [part] });
    }
    return out;
  });
  const order = $derived(step ? fillOrder(step) : []);
  const animating = $derived(tl.playing || capturing);
  // The first step computes nothing: its matrix is there from the start and the highlight
  // walks over it. Every other step fills its result in, finishing a little before the step ends.
  const filled = $derived(
    !animating || tl.step === 0
      ? order.length
      : Math.min(order.length, Math.floor(tl.stepT * order.length * 1.2)),
  );
  const auto = $derived.by(() => {
    if (!animating || order.length === 0) return null;
    if (tl.step === 0)
      return order[Math.min(order.length - 1, Math.floor(tl.stepT * order.length))];
    return filled > 0 ? order[filled - 1] : null;
  });
  const current = $derived(picked ?? auto);
  const lit = $derived(current && step ? step.highlight(current.id, current.i, current.j) : {});
  const explanation = $derived(
    current && step ? step.explain(current.id, current.i, current.j) : '',
  );

  /** Cells of one result matrix that are filled, given the fill order across matrices. */
  function filledIn(id: string): number {
    let count = 0;
    for (let n = 0; n < filled; n++) if (order[n].id === id) count++;
    return count;
  }

  function reset() {
    head = 0;
    causal = true;
    picked = null;
    tl.reset();
  }
</script>

<Piece
  id={ID}
  title="Self-attention, one matrix at a time"
  data="illustrative"
  prompt="Press play and watch each result fill in. Pause on any step and point at or tap a cell to see the arithmetic behind it."
  source="lessons/m04_transformer/l02_self_attention/self_attention.py"
  onreset={reset}
>
  <Scene timeline={tl} ready={file !== null}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !step}
        <p class="status">Loading…</p>
      {:else}
        <div class="equation">
          {#each groups as group, n (n)}
            {#if group.op}
              <span class="op">{group.op}</span>
            {:else}
              <div class="group">
                {#each group.matrices as part (part.id)}
                  <Matrix
                    spec={part}
                    filled={part.result ? filledIn(part.id) : Infinity}
                    active={current?.id === part.id ? current : null}
                    rows={lit[part.id]?.rows}
                    cols={lit[part.id]?.cols}
                    onpick={part.result
                      ? (cell) => (picked = cell ? { id: part.id, ...cell } : null)
                      : undefined}
                  />
                {/each}
              </div>
            {/if}
          {/each}
        </div>
        <p class="explain" class:is-empty={!explanation} aria-live="polite">
          {explanation ||
            'Point at, tap or focus a cell of the bright matrix to see how it was computed.'}
        </p>
      {/if}
    {/snippet}
    {#snippet caption()}
      <Step at={0}>
        Four tokens, each already turned into a vector of 4 numbers. Stacked, they form the matrix
        X: one row per token.
      </Step>
      <Step at={1}>
        Three matrices turn every token into a query, a key and a value. This head uses 2 numbers
        for each.
      </Step>
      <Step at={2}>
        Multiply the queries by the keys: one score for every pair of tokens. Row i says how much
        token i wants each token.
      </Step>
      <Step at={3}>
        {#if causal}
          A model that predicts the next token must not peek at it. Scores for later tokens are set
          to −∞.
        {:else}
          With the mask off, every token may look at every other one, later ones included. Nothing
          changes in this step.
        {/if}
      </Step>
      <Step at={4}>
        Softmax turns each row of scores into weights that are positive and sum to 1. A score of −∞
        becomes a weight of exactly 0.
      </Step>
      <Step at={5}>
        Each token takes a weighted average of the values. This is the step where it collects what
        the other tokens hand over.
      </Step>
      <Step at={6}>
        The second head did the same with its own three matrices. Put both outputs side by side and
        mix them with one more matrix: the result has the shape of X again.
      </Step>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Legend
      items={[
        { kind: 'neg', label: 'negative' },
        { kind: 'pos', label: 'positive' },
        { kind: 'attention', label: 'attention weight' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Head (steps 2 to 6)"
      bind:value={head}
      options={[
        { value: 0, label: 'Head 0' },
        { value: 1, label: 'Head 1' },
      ]}
    />
    <Toggle label="Causal mask" bind:checked={causal} />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .equation {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-4) var(--sp-3);
    min-height: 11.5rem;
  }
  /* On a phone the matrices wrap: reserve the tallest step, so the page does not jump. */
  @media (max-width: 479px) {
    .equation {
      min-height: 28rem;
    }
  }
  .group {
    display: flex;
    gap: var(--sp-3);
  }
  .op {
    align-self: center;
    padding-top: 1.2rem;
    font-size: var(--fs-1);
    color: var(--text);
    white-space: nowrap;
  }
  .explain {
    margin: var(--sp-4) 0 0;
    padding: var(--sp-2) var(--sp-3);
    min-height: 3.6em;
    border-left: 2px solid var(--text-2);
    background: var(--surface-raised);
    border-radius: 0 var(--r-chip) var(--r-chip) 0;
    color: var(--text);
    line-height: 1.5;
    overflow-wrap: anywhere;
  }
  .explain.is-empty {
    color: var(--text-2);
    border-left-color: var(--line);
  }
  /* Filmed at 1280x720: enlarge the matrices so that the numbers stay readable in a 720px GIF. */
  :global(html.is-capture) .equation {
    zoom: 1.7;
  }
  /* The arithmetic line changes with every cell: in a film it only flickers. */
  :global(html.is-capture) .explain {
    display: none;
  }
</style>
