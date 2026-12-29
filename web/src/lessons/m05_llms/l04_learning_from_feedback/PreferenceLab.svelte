<!--
  The main piece of the lesson: preference pairs pulling a distribution.

  Six candidate replies to one prompt, each with the probability the toy policy gives it. The
  learner switches preference pairs on and off and sets β; the piece retrains in the browser with
  dpo.ts (a port of the lesson's Python, tested against its export) and the scene plays the 200
  steps: bars move, the loss falls, the distance from the reference grows.
  The replies, the reference logits and the default pairs come from dpo.json.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Slider,
    Toggle,
    Readout,
    Legend,
    LineChart,
    BarList,
    Timeline,
    prefersReducedMotion,
    isCapturing,
  } from '@kit';
  import type { LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct, fmtSigned } from '@core/format';
  import {
    LESSON,
    trainDpo,
    softplusNeg,
    type Pair,
  } from '@lessons/m05_llms/l04_learning_from_feedback/dpo';

  interface Reply {
    id: string;
    label: string;
    kind: string;
    text: string;
  }
  interface Dpo {
    prompt: string;
    replies: Reply[];
    ref_logits: number[];
    ref_probs: number[];
    default_pairs: [number, number][];
    defaults: { beta: number; lr: number; steps: number };
  }

  // Pairs the learner can add on top of the exported defaults. The last one is an annotator who
  // disagrees with the others.
  const EXTRA_PAIRS: Pair[] = [
    [3, 2],
    [1, 5],
    [0, 3],
  ];
  const STEPS = 200;
  const SECONDS = 8;

  let data = $state<Dpo | null>(null);
  let beta = $state(1);
  let active = $state<boolean[]>([]);
  let selected = $state<number | null>(3);

  const tl = new Timeline({ duration: SECONDS, steps: STEPS });

  onMount(async () => {
    const loaded = await loadData<Dpo>(LESSON, 'dpo');
    data = loaded;
    beta = loaded.defaults.beta;
    active = allPairs(loaded).map((_, i) => i < loaded.default_pairs.length);
  });

  function allPairs(d: Dpo): Pair[] {
    return [...d.default_pairs, ...EXTRA_PAIRS];
  }

  const candidates = $derived(data ? allPairs(data) : []);
  const pairs = $derived(candidates.filter((_, i) => active[i]));
  const history = $derived(
    data ? trainDpo(data.ref_logits, pairs, { beta, lr: data.defaults.lr, steps: STEPS }) : null,
  );
  const step = $derived(tl.atEnd ? STEPS : tl.step);
  const probs = $derived(history?.probs[step] ?? []);
  const loss = $derived(history?.loss[step] ?? 0);
  const kl = $derived(history?.kl[step] ?? 0);
  const top = $derived(probs.indexOf(Math.max(...probs)));

  // Two active pairs that ask for opposite things.
  const conflict = $derived(pairs.some(([w, l]) => pairs.some(([a, b]) => a === l && b === w)));

  const name = (i: number) => data?.replies[i]?.label ?? '';
  // The margin of every candidate pair at this step, active or not.
  const marginOf = (pair: Pair): number => {
    const logits = history?.logits[step];
    if (!logits || !data) return 0;
    return (
      logits[pair[0]] - logits[pair[1]] - (data.ref_logits[pair[0]] - data.ref_logits[pair[1]])
    );
  };

  const series = $derived<LineSeries[]>(
    history
      ? [
          {
            name: 'distance from the reference (KL)',
            kind: 'neutral',
            dashed: true,
            points: history.kl.map((v, i) => [i, v]),
          },
          { name: 'loss', kind: 'grad', points: history.loss.map((v, i) => [i, v]) },
        ]
      : [],
  );

  function restart() {
    tl.seek(0);
    if (!prefersReducedMotion() && !isCapturing()) tl.play();
  }

  function reset() {
    if (!data) return;
    beta = data.defaults.beta;
    active = allPairs(data).map((_, i) => i < data!.default_pairs.length);
    selected = 3;
    tl.reset();
  }

  function scrub(x: number | null, dragging: boolean) {
    if (dragging && x !== null) tl.seek((Math.round(x) / STEPS) * SECONDS);
  }
</script>

<Piece
  id="preference-pairs"
  title="Preference pairs pull the distribution"
  data="illustrative"
  prompt="Press play. Then switch on “Blames you beats Fixes it”: one annotator disagrees. Which reply wins now?"
  source="lessons/m05_llms/l04_learning_from_feedback/learning_from_feedback.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={data !== null} speeds>
    {#snippet children()}
      <div class="panels">
        <section class="panel" aria-label="The policy and the training curves">
          <header>
            <h4>{data?.prompt ?? ''} The model replies…</h4>
          </header>
          {#if data && history}
            <BarList
              label="Probability of each candidate reply at this training step, with the reference policy as an outline"
              items={data.replies.map((reply, i) => ({
                label: reply.label,
                value: probs[i],
                note: reply.text,
              }))}
              max={1}
              compare={data.ref_probs}
              compareLabel="before feedback"
              labelWidth="9.5rem"
              bind:selected
            />
            <p class="reply">
              {#if selected !== null}
                <span class="who">{data.replies[selected].label}:</span>
                “{data.replies[selected].text}”
              {:else}
                Select a bar to read the reply.
              {/if}
            </p>
          {:else}
            <p class="loading">Loading…</p>
          {/if}
          {#if history}
            <LineChart
              label="Mean DPO loss and KL divergence from the reference policy over 200 training steps"
              {series}
              xLabel="training step"
              yLabel="loss, KL"
              xDomain={[0, STEPS]}
              height={170}
              cursor={step}
              dimAfterCursor
              oncursor={scrub}
              legend="legend"
            />
          {/if}
        </section>

        <section class="panel" aria-label="The feedback: preference pairs">
          <header>
            <h4>Feedback: which of two replies is better</h4>
          </header>
          <ul class="pairs">
            {#each candidates as pair, i (i)}
              {@const h = marginOf(pair)}
              <li class:is-off={!active[i]}>
                <Toggle
                  label={`${name(pair[0])} beats ${name(pair[1])}`}
                  bind:checked={active[i]}
                  onchange={restart}
                />
                <span class="margin" title="The margin h of this pair and its loss">
                  h {fmtSigned(h)}
                  {#if active[i]}· loss {fmt(softplusNeg(beta * h))}{/if}
                </span>
              </li>
            {/each}
          </ul>
        </section>
      </div>
    {/snippet}

    {#snippet caption()}
      {#if !data || !history}
        Loading…
      {:else if pairs.length === 0}
        No feedback, no gradient. The policy stays at the reference: the outline and the bar are the
        same for every reply.
      {:else if step === 0}
        Step 0. The policy is a copy of the reference, so every margin h is 0 and every pair costs
        ln 2 = 0.69 for any β.
      {:else if conflict && pairs.length === 2}
        Step {step}. The two pairs ask for opposite things and nothing else is asked, so their
        pushes cancel and the policy stays at the reference.
      {:else if conflict}
        Step {step}. Two pairs ask for opposite things, so neither can be satisfied and the loss
        ends at {fmt(history.loss[STEPS])}. Their two replies are tied together, and the other pairs
        decide where both end up. Most likely reply now: “{name(top)}” at {fmtPct(probs[top], 0)}.
      {:else}
        Step {step}. Each pair pushes its winner's logit up and its loser's down. The push fades as
        β·h grows, so the policy moves more and more slowly.
        {#if top >= 0}Most likely reply now: “{name(top)}” at {fmtPct(probs[top], 0)}.{/if}
      {/if}
    {/snippet}

    {#snippet position()}
      step {step}/{STEPS}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="loss" value={fmt(loss, 3)} kind="grad" />
    <Readout label="KL from reference" value={fmt(kl, 3)} />
    <Readout label="pairs in use" value={String(pairs.length)} />
    <Legend items={[{ kind: 'prob', label: 'policy now (outline: the reference)' }]} />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="β: higher stays closer to the reference"
      bind:value={beta}
      min={0.25}
      max={4}
      log
      format={(value) => fmt(value, 2)}
      kind="param"
      width="16rem"
      oninput={restart}
    />
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
    gap: var(--sp-4) var(--sp-6);
  }
  .panel {
    min-width: 0;
  }
  header {
    margin-bottom: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  h4 {
    margin: 0;
    font: inherit;
    letter-spacing: 0;
    color: var(--text-2);
    font-variation-settings: normal;
  }
  .reply {
    margin: var(--sp-3) 0 var(--sp-3);
    min-height: 4.2em;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.4;
    color: var(--text);
  }
  .who {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .pairs {
    list-style: none;
    margin: 0 0 var(--sp-3);
    padding: 0;
    display: grid;
    gap: var(--sp-1);
  }
  .pairs li {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 0 var(--sp-3);
    padding: 2px 0;
    border-bottom: 1px solid var(--line);
  }
  .margin {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
    white-space: nowrap;
  }
  .is-off .margin {
    color: var(--text-3);
  }
  .loading {
    margin: 0;
    min-height: 14rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
  /* On a phone the feedback comes first, so the bars sit next to the play button. */
  @media (max-width: 40rem) {
    .panel:first-child {
      order: 2;
    }
    .pairs li {
      padding-bottom: var(--sp-2);
    }
  }
</style>
