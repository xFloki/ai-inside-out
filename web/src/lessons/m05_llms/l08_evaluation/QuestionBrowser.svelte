<!--
  Every answer of one model: a grid of 200 questions, right or wrong, and the
  probability it gave to each option of the selected one.

  Data: results.json from lessons/m05_llms/l08_evaluation/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Readout, Legend, BarList } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, choice, type Results } from './evals';

  const FIRST = 36; // "The capital of Switzerland is": GPT-2's most confident mistake

  let results = $state.raw<Results | null>(null);
  let model = $state('gpt2');
  let selected = $state(FIRST);

  onMount(async () => {
    results = await loadData<Results>(LESSON, 'results');
  });

  const groups = $derived(
    (results?.tasks ?? []).map((t) => {
      const cells = results!.questions.flatMap((q, i) => {
        if (q.task !== t.key) return [];
        return [{ i, right: choice(results!.probs[model][i]) === q.answer }];
      });
      return { ...t, cells, score: cells.filter((c) => c.right).length };
    }),
  );
  const question = $derived(results?.questions[selected]);
  const probs = $derived(results?.probs[model][selected] ?? []);
  const picked = $derived(choice(probs));
  const nRight = $derived(groups.reduce((n, g) => n + g.score, 0));

  function step(by: number) {
    if (!results) return;
    const total = results.questions.length;
    selected = (selected + by + total) % total;
  }
  function onkeydown(event: KeyboardEvent) {
    const by = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!by) return;
    event.preventDefault();
    step(by);
  }
</script>

<Piece
  id="question-browser"
  title="Read the mistakes"
  data="real"
  prompt="Open a few crosses in the arithmetic row for GPT-2. Then switch to Qwen3 and find the row where it does worse."
  source="lessons/m05_llms/l08_evaluation/export.py"
  grid={false}
  onreset={() => {
    model = 'gpt2';
    selected = FIRST;
  }}
>
  {#if results && question}
    <div class="panels">
      <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
      <div class="groups" role="group" aria-label="Questions by task" {onkeydown}>
        {#each groups as g (g.key)}
          <div class="group">
            <p class="task"><span>{g.label}</span><span>{g.score} of {g.cells.length}</span></p>
            <div class="cells">
              {#each g.cells as c (c.i)}
                <button
                  type="button"
                  class:is-wrong={!c.right}
                  class:is-on={c.i === selected}
                  tabindex={c.i === selected ? 0 : -1}
                  aria-label={`Question ${c.i + 1}, ${c.right ? 'right' : 'wrong'}`}
                  aria-pressed={c.i === selected}
                  onclick={() => (selected = c.i)}
                >
                  {c.right ? '' : '×'}
                </button>
              {/each}
            </div>
          </div>
        {/each}
      </div>
      <div class="detail">
        <p class="prompt">{question.prompt} <span class="blank">…</span></p>
        <BarList
          label="Share of probability among the options"
          max={1}
          labelWidth="8rem"
          format={(v) => fmtPct(v, 1)}
          items={question.options.map((o, k) => ({
            label: `${o.trim()}${k === question.answer ? ' ✓' : k === picked ? ' ×' : ''}`,
            value: probs[k],
            kind: k === question.answer ? 'prob' : 'neutral',
          }))}
        />
        <p class="hint">
          Share of probability among the options. ✓ right answer, × chosen by mistake.
        </p>
        <p class="verdict" aria-live="polite">
          {#if picked === question.answer}
            Right: it chose “{question.options[picked].trim()}”.
          {:else}
            Wrong: it chose “{question.options[picked].trim()}”, with {fmtPct(probs[picked], 0)} confidence.
          {/if}
        </p>
      </div>
    </div>
    <Legend
      items={[
        { kind: 'prob', label: 'right', mark: 'box' },
        { kind: 'grad', label: 'wrong (×)', mark: 'box' },
      ]}
    />
  {:else}
    <p class="loading">Loading the answers…</p>
  {/if}

  {#snippet readout()}
    {#if results}
      <Readout label="right answers" value={`${nRight} of 200`} kind="prob" large />
      <Readout label="selected question" value={`${selected + 1}`} />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Model"
      bind:value={model}
      options={(results?.models ?? []).map((m) => ({ value: m.key, label: m.label }))}
    />
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
    gap: var(--sp-5) var(--sp-6);
    margin-bottom: var(--sp-3);
  }
  .task {
    display: flex;
    justify-content: space-between;
    margin: 0 0 var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
  }
  .group + .group {
    margin-top: var(--sp-3);
  }
  .cells {
    display: grid;
    grid-template-columns: repeat(20, 1fr);
    gap: 2px;
  }
  button {
    aspect-ratio: 1;
    min-width: 0;
    padding: 0;
    border: 0;
    border-radius: 3px;
    background: color-mix(in oklab, var(--c-prob) 45%, var(--surface));
    color: var(--text);
    font: 600 12px/1 var(--font-mono);
    cursor: pointer;
  }
  button.is-wrong {
    background: color-mix(in oklab, var(--c-grad) 60%, var(--surface));
  }
  button.is-on {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }
  button:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .hint {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .groups {
    container-type: inline-size;
  }
  @container (max-width: 24rem) {
    .cells {
      grid-template-columns: repeat(10, 1fr);
    }
  }
  .detail {
    min-width: 0;
  }
  .prompt {
    margin: 0 0 var(--sp-3);
    font-family: var(--font-mono);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .blank {
    color: var(--text-3);
  }
  .verdict {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    color: var(--text);
  }
  .loading {
    margin: 0;
    min-height: 300px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
