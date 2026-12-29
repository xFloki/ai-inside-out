<!--
  ScoreBoard: five ways to answer the same questions with the same model. One row per way,
  one cell per question; pick a question to read what each of them answered.

    <ScoreBoard client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { GROUPS, LESSON, tally, type ScoresData } from './research';

  let data = $state<ScoresData | null>(null);
  let failed = $state('');
  let picked = $state<string>('engine');

  onMount(() => {
    loadData<ScoresData>(LESSON, 'scores')
      .then((loaded) => (data = loaded))
      .catch((error: Error) => (failed = error.message));
  });

  const question = $derived(data?.questions.find((q) => q.id === picked) ?? null);
</script>

<Piece
  id="score-board"
  title="Same model, same questions, five ways"
  data="real"
  grid={false}
  prompt="Compare the rows. Then press a question number and read what each version answered."
  source="lessons/m13_capstones/c02_research_agent/evaluate.py"
  onreset={() => (picked = 'engine')}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !data || !question}
    <p class="status">Loading…</p>
  {:else}
    {@const scores = data}
    <div class="scroll">
      <table class="board">
        <thead>
          <tr>
            <th scope="col">right answers</th>
            {#each GROUPS as group (group.hops)}
              <th scope="colgroup">{group.label}</th>
            {/each}
            <th scope="col" class="num">all</th>
            <th scope="col" class="num">turns in the loop</th>
          </tr>
        </thead>
        <tbody>
          {#each scores.systems as system (system.id)}
            {@const counts = tally(scores, system.id)}
            <tr>
              <th scope="row">{system.label}</th>
              {#each GROUPS as group, g (group.hops)}
                <td data-label={group.label}>
                  <span class="cells" aria-hidden="true">
                    {#each scores.questions.filter((q) => q.hops === group.hops) as q (q.id)}
                      <span
                        class="cell"
                        title={`Question ${scores.questions.indexOf(q) + 1}: ${q.question}`}
                        class:is-right={system.results[q.id].correct}
                        class:is-picked={q.id === picked}
                      ></span>
                    {/each}
                  </span>
                  <span class="count">{counts.groups[g].right} of {counts.groups[g].total}</span>
                </td>
              {/each}
              <td class="num" data-label="all">
                <strong>{counts.all.right}</strong> of {counts.all.total}
              </td>
              <td class="num" data-label="turns in the loop">
                {system.calls ? fmt(system.calls, 1) : 'none'}
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    <p class="key" aria-hidden="true">
      <span class="cell is-right"></span> right
      <span class="cell"></span> wrong
      <span class="cell is-picked"></span> the question below
    </p>

    <div class="pick" role="group" aria-label="Question">
      {#each GROUPS as group (group.hops)}
        <div>
          <span class="count">{group.label}</span>
          <div class="buttons">
            {#each scores.questions as q, i (q.id)}
              {#if q.hops === group.hops}
                <button
                  type="button"
                  aria-pressed={q.id === picked}
                  aria-label={`Question ${i + 1}: ${q.question}`}
                  onclick={() => (picked = q.id)}
                >
                  {i + 1}
                </button>
              {/if}
            {/each}
          </div>
        </div>
      {/each}
    </div>

    <div class="answers" aria-live="polite">
      <p class="question">{question.question}</p>
      <dl>
        {#each scores.systems as system (system.id)}
          {@const score = system.results[picked]}
          <div>
            <dt>{system.label}</dt>
            <dd>
              <span class="mark" class:is-right={score.correct}>
                {score.correct ? '✓ right' : '✗ wrong'}
              </span>
              {score.answer}
            </dd>
          </div>
        {/each}
      </dl>
    </div>
  {/if}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
  .scroll {
    overflow-x: auto;
  }
  .board {
    width: 100%;
    border-collapse: collapse;
    font-variant-numeric: tabular-nums;
  }
  .board th,
  .board td {
    padding: var(--sp-2) var(--sp-3) var(--sp-2) 0;
    border-bottom: 1px solid var(--line);
    text-align: left;
    vertical-align: middle;
    white-space: nowrap;
    color: var(--text);
    font-weight: 400;
  }
  .board thead th {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .board .num {
    text-align: right;
  }
  .cells {
    display: flex;
    gap: 3px;
  }
  .cell {
    width: 12px;
    height: 18px;
    box-sizing: border-box;
    border: 1px solid var(--line-strong);
  }
  .cell.is-right {
    background: var(--c-prob);
    border-color: var(--c-prob);
  }
  .cell.is-picked {
    outline: 2px solid var(--text);
    outline-offset: 0;
  }
  .key {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    margin: var(--sp-3) 0 0;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key .cell:not(:first-child) {
    margin-left: var(--sp-3);
  }
  .count {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .buttons {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1);
  }
  .pick {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2) var(--sp-5);
    margin-top: var(--sp-4);
  }
  .pick button {
    min-width: 2rem;
    height: 2rem;
    padding: 0;
    font: inherit;
    color: var(--text-2);
    background: none;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    cursor: pointer;
  }
  .pick button[aria-pressed='true'] {
    color: var(--text);
    border-color: var(--text);
    box-shadow: inset 0 0 0 1px var(--text);
  }
  .pick button:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .answers {
    margin-top: var(--sp-4);
    min-height: 15rem;
  }
  .question {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-body);
    font-weight: 600;
    line-height: 1.5;
    color: var(--text);
  }
  dl {
    margin: 0;
  }
  dl > div {
    display: grid;
    grid-template-columns: 11rem minmax(0, 1fr);
    gap: var(--sp-3);
    padding: var(--sp-2) 0;
    border-top: 1px solid var(--line);
  }
  dt {
    color: var(--text-2);
  }
  dd {
    margin: 0;
    font-family: var(--font-body);
    line-height: 1.45;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  .mark {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    margin-right: var(--sp-2);
    font-weight: 600;
  }
  .mark.is-right {
    font-weight: 400;
    color: var(--text-2);
  }
  @media (max-width: 40rem) {
    .board,
    .board tbody,
    .board tr {
      display: block;
    }
    .board thead {
      display: none;
    }
    .board tr {
      padding: var(--sp-3) 0;
      border-bottom: 1px solid var(--line);
    }
    .board tbody th {
      display: block;
      padding: 0 0 var(--sp-1);
      border: 0;
      font-weight: 600;
    }
    .board td,
    .board .num {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0 var(--sp-2);
      padding: 2px 0;
      border: 0;
      text-align: left;
    }
    .board td::before {
      content: attr(data-label);
      flex: 0 0 6.5rem;
      white-space: normal;
      font-size: var(--fs-00);
      line-height: 1.3;
      color: var(--text-2);
    }
    .cells {
      gap: 2px;
    }
    .board .cell {
      width: 9px;
    }
    dl > div {
      grid-template-columns: minmax(0, 1fr);
      gap: 0;
    }
    .answers {
      min-height: 26rem;
    }
  }
</style>
