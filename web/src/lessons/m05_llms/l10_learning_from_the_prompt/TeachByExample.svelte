<!--
  Teach by example: Qwen3 0.6B sorts words into two groups whose names change. The learner sets
  how many solved examples the prompt holds and what the groups are called.

  Data: few_shot.json from lessons/m05_llms/l10_learning_from_the_prompt/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Readout, LineChart, Goal, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, promptLines, type FewShotFile, type LabelSet } from './prompt';

  const NAMES: { value: LabelSet; label: string }[] = [
    { value: 'invented', label: 'Invented' },
    { value: 'true', label: 'True' },
    { value: 'swapped', label: 'Swapped' },
  ];

  let data = $state.raw<FewShotFile | null>(null);
  let failed = $state('');
  let labels = $state<LabelSet>('invented');
  let shots = $state('0');

  onMount(() => {
    loadData<FewShotFile>(LESSON, 'few_shot')
      .then((file) => (data = file))
      .catch((error: Error) => (failed = error.message));
  });

  const at = $derived(data ? data.shots.indexOf(Number(shots)) : 0);
  const now = $derived(data?.results[labels][at]);
  const lines = $derived(promptLines(now?.prompt ?? ''));
  const names = $derived(data?.labels[labels]);
  const series = $derived<LineSeries[]>(
    data
      ? NAMES.map(({ value, label }) => ({
          name: `${label.toLowerCase()} names`,
          kind: value === labels ? ('prob' as const) : ('neutral' as const),
          dashed: value === 'true' ? true : value === 'swapped' ? ('dotted' as const) : false,
          points: data!.results[value].map((r, i) => [i, r.right / r.of] as [number, number]),
        }))
      : [],
  );
</script>

<Piece
  id="teach-by-example"
  title="Teach a rule without training"
  data="real"
  prompt="Give the model 2 examples, then 8, then 32. Then swap the names of the two groups."
  source="lessons/m05_llms/l10_learning_from_the_prompt/few_shot.py"
  grid={false}
  onreset={() => {
    labels = 'invented';
    shots = '0';
  }}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !data || !now || !names}
    <p class="status">Loading the answers…</p>
  {:else}
    <div class="panels">
      <section class="paper" aria-label="The prompt and the answer">
        <h4>What the model reads</h4>
        <div class="prompt">
          {#if lines.examples.length === 0}
            <span class="none">(no examples)</span>
          {/if}
          {#each lines.examples as line, i (i)}
            <span>{line}</span>
          {/each}
          <span class="question">
            {lines.question}
            <strong class:is-right={now.answer === names[1]}>{now.answer}</strong>
          </span>
        </div>
        <p class="note">
          The last word is the model's pick between “{names[0]}” and “{names[1]}”. Here an animal is
          called “{names[0]}” and a tool “{names[1]}”. We compare the first token of each name (for
          an invented one, its first letter) and write out the winner.
        </p>
      </section>
      <section aria-label="Words sorted correctly">
        <h4>Words sorted correctly, of {now.of}</h4>
        <LineChart
          {series}
          label={`Share of ${now.of} words sorted correctly against the number of examples. With ${labels} names and ${shots} examples: ${now.right}.`}
          xLabel="examples in the prompt"
          xDomain={[0, data.shots.length - 1]}
          xTicks={data.shots.map((_, i) => i)}
          xFormat={(i) => String(data!.shots[Math.round(i)] ?? '')}
          yDomain={[0, 1]}
          yFormat={(v) => fmtPct(v, 0)}
          cursor={at}
          height={250}
          legend="legend"
          showPoints
        />
      </section>
    </div>
  {/if}

  {#snippet readout()}
    <Readout label="right" value={now ? `${now.right} of ${now.of}` : '–'} kind="prob" large />
    <Readout label="parameters changed" value="0" kind="param" />
    <Goal
      id="m05-l10-rule-learned"
      label="Get at least 55 of 60 words right with the invented names."
      met={labels === 'invented' && (now?.right ?? 0) >= 55}
      success="Without examples it got 29, so it did not know this rule. The rule came from the prompt."
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Examples in the prompt"
      bind:value={shots}
      options={(data?.shots ?? [0]).map((k) => ({ value: String(k), label: String(k) }))}
    />
    <Segmented label="Names of the groups" bind:value={labels} options={NAMES} />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .panels {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
    gap: var(--sp-5);
  }
  section {
    min-width: 0;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  .prompt {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(8.4rem, 1fr));
    align-content: start;
    gap: 0 var(--sp-2);
    min-height: 21rem;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.6;
    color: var(--text-2);
  }
  .none {
    color: var(--text-3);
  }
  .question {
    grid-column: 1 / -1;
    margin-top: var(--sp-2);
    font-size: var(--fs-0);
    color: var(--text);
  }
  .question strong {
    padding: 0.1em 0.4em;
    border: 1px solid var(--c-grad);
    border-radius: var(--r-chip);
  }
  .question strong.is-right {
    border-color: var(--c-prob);
  }
  .note {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-2);
  }
</style>
