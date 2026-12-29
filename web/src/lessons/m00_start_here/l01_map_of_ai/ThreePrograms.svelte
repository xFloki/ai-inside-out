<!--
  Three tiny programs on the same toy messages: a rule a person wrote, scores
  learned from 12 labeled examples, and a generator that writes new messages.
  Every result is computed by three_programs.py and read from three_programs.json.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Legend, Piece, Readout, Segmented, signMix } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON } from './field';

  type Label = 'spam' | 'ham';
  type Program = 'rule' | 'learned' | 'generator';

  interface Programs {
    train: { message: string; label: Label }[];
    test: { message: string; label: Label; rule: Label; learned: Label; score: number }[];
    word_scores: Record<string, number>;
    rule_accuracy: number;
    learned_accuracy: number;
    generated: string[];
  }

  const NAMES: Record<Label, string> = { spam: 'spam', ham: 'not spam' };
  const MAX_SCORE = 1.7;

  let data = $state<Programs | null>(null);
  let program = $state<Program>('rule');

  onMount(async () => {
    data = await loadData<Programs>(LESSON, 'three_programs');
  });

  const rows = $derived(
    (data?.test ?? []).map((row) => {
      const answer = program === 'learned' ? row.learned : row.rule;
      return { ...row, answer, correct: answer === row.label, words: row.message.split(' ') };
    }),
  );
  const correct = $derived(rows.filter((r) => r.correct).length);

  function wordStyle(word: string): string {
    if (!data) return '';
    if (program === 'rule') return word === 'free' ? `background:${signMix(0.55)}` : '';
    const score = data.word_scores[word] ?? 0;
    return `background:${signMix(Math.sign(score) * Math.min(1, Math.abs(score) / MAX_SCORE) * 0.7)}`;
  }
  const signed = (x: number) => `${x < 0 ? '−' : '+'}${Math.abs(x).toFixed(1)}`;

  function reset() {
    program = 'rule';
  }
</script>

<Piece
  id="three-programs"
  title="Three programs, one inbox"
  data="illustrative"
  prompt="The written rule gets half of the new messages wrong. Switch to the learned scores: which word does the rule trust too much?"
  source="lessons/m00_start_here/l01_map_of_ai/three_programs.py"
  grid={false}
  onreset={reset}
>
  {#if data}
    {#if program === 'generator'}
      <p class="lead">
        This program does not sort messages. It counted which word follows which in the six spam
        examples, and now it writes new spam one word at a time by picking a word that followed the
        previous one.
      </p>
      <ol class="generated">
        {#each data.generated as message, i (i)}
          <li>{message}</li>
        {/each}
      </ol>
      <p class="note">
        Some of these are not in the examples: the program recombined what it saw. A large language
        model does the same job with a far better idea of what comes next.
      </p>
    {:else}
      <p class="lead">
        {#if program === 'rule'}
          A person wrote one rule: a message that contains <span
            class="word"
            style={wordStyle('free')}
          >
            free
          </span> is spam. Here it is on eight messages it has not seen.
        {:else}
          Nobody wrote a rule. The program counted words in 12 labeled messages and gave each word a
          score: positive leans spam, negative leans not spam. A message is spam when its scores add
          up to more than zero.
        {/if}
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col">New message</th>
            {#if program === 'learned'}<th scope="col" class="num">Sum</th>{/if}
            <th scope="col">Program says</th>
            <th scope="col">Truth</th>
          </tr>
        </thead>
        <tbody>
          {#each rows as row (row.message)}
            <tr>
              <td class="message">
                {#each row.words as word, i (i)}
                  <span
                    class="word"
                    style={wordStyle(word)}
                    title={program === 'learned'
                      ? `${word}: ${signed(data.word_scores[word] ?? 0)}`
                      : undefined}
                  >
                    {word}
                  </span>{' '}
                {/each}
              </td>
              {#if program === 'learned'}<td class="num">{signed(row.score)}</td>{/if}
              <td class:wrong={!row.correct}>
                <span class="mark" aria-hidden="true">{row.correct ? '✓' : '✗'}</span>
                {NAMES[row.answer]}<span class="sr">{row.correct ? ' (correct)' : ' (wrong)'}</span>
              </td>
              <td class="truth">{NAMES[row.label]}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    {/if}
  {:else}
    <p class="lead">Loading the messages…</p>
  {/if}

  {#snippet controls()}
    <Segmented
      label="Program"
      bind:value={program}
      options={[
        { value: 'rule', label: 'A written rule' },
        { value: 'learned', label: 'Learned scores' },
        { value: 'generator', label: 'A generator' },
      ]}
    />
  {/snippet}

  {#snippet readout()}
    {#if program === 'generator'}
      <Readout label="examples it learned from" value="6" />
      <Readout label="messages written" value={String(data?.generated.length ?? 0)} large />
    {:else}
      <Readout label="rules written by a person" value={program === 'rule' ? '1' : '0'} />
      <Readout label="correct on new messages" value={`${correct} / ${rows.length}`} large />
      <Legend
        items={[
          { kind: 'pos', label: 'leans spam', mark: 'box' },
          { kind: 'neg', label: 'leans not spam', mark: 'box' },
        ]}
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .lead,
  .note {
    max-width: 62ch;
    margin: 0 0 var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text);
  }
  .note {
    margin: var(--sp-3) 0 0;
    color: var(--text-2);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-family: var(--font-body);
    font-size: var(--fs-1);
  }
  th {
    padding: var(--sp-1) var(--sp-2);
    border-bottom: 1px solid var(--grid-strong);
    color: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 400;
    letter-spacing: 0.04em;
    text-align: left;
    text-transform: uppercase;
  }
  td {
    padding: var(--sp-2);
    border-bottom: 1px solid var(--grid);
    color: var(--text);
    vertical-align: baseline;
  }
  .num {
    font-family: var(--font-mono);
    text-align: right;
    white-space: nowrap;
  }
  .message {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.9;
  }
  .word {
    padding: 2px 4px;
    border-radius: var(--r-chip);
  }
  .truth {
    color: var(--text-2);
  }
  .mark {
    display: inline-block;
    width: 1.1em;
    font-family: var(--font-mono);
    color: var(--c-prob);
  }
  .wrong,
  .wrong .mark {
    color: var(--c-grad);
    font-weight: 700;
  }
  .sr {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
  .generated {
    margin: 0;
    padding: 0 0 0 var(--sp-5);
    font-family: var(--font-mono);
    font-size: var(--fs-1);
    line-height: 2;
    color: var(--text);
  }
  .generated li::marker {
    color: var(--text-3);
  }
  @media (max-width: 480px) {
    th,
    td {
      padding: var(--sp-1);
    }
    .truth,
    th:last-child {
      display: none;
    }
  }
</style>
