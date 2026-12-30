<!--
  The logit lens on GPT-2 small: positions across, depth down, and in every
  cell the token the model would predict if it stopped there. The scene
  reveals one block after another.

  Data: lens.json from lessons/m05_llms/l09_interpretability/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    Readout,
    Legend,
    BarList,
    ElementSize,
    Timeline,
    Goal,
    kindMix,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct, showWhitespace } from '@core/format';
  import { LESSON, depthName, visiblePositions, type LensData } from './lens';

  const DEPTHS = 13; // the embeddings and 12 blocks
  const NAMES: Record<string, string> = {
    george: 'president',
    days: 'weekdays',
    sun: 'sunset',
    mary: 'Mary and John',
    hamlet: 'quotation',
    wall: 'wall',
  };

  let data = $state.raw<LensData | null>(null);
  let sentenceId = $state('george');
  /** Selected position; null follows the last token of the sentence. */
  let picked = $state<number | null>(null);

  const tl = new Timeline({
    duration: 7.8,
    steps: Array.from({ length: DEPTHS }, (_, d) => depthName(d)),
  });

  onMount(async () => {
    data = await loadData<LensData>(LESSON, 'lens');
  });

  function reset() {
    sentenceId = 'george';
    picked = null;
    tl.reset();
  }

  const sentence = $derived(data?.sentences.find((s) => s.id === sentenceId));
  const last = $derived(sentence ? sentence.tokens.length - 1 : 0);
  const position = $derived(picked ?? last);
  const depth = $derived(tl.step);
  // A step rests on its finished picture; the next row fades in at the end of the step.
  const coming = $derived(Math.max(0, (tl.stepT - 0.55) / 0.45));

  const box = new ElementSize(700, 360);
  const LABEL = 82;
  const MIN_COL = 58;
  const columns = $derived(
    sentence
      ? visiblePositions(sentence.tokens.length, Math.floor((box.width - LABEL) / MIN_COL))
      : [],
  );
  const hidden = $derived(sentence ? sentence.tokens.length - 1 - columns.length : 0);

  const opacity = (d: number) => (d <= depth ? 1 : d === depth + 1 ? coming : 0);
  const show = (token: string) => showWhitespace(token).replace(/^·/, '');
  const bars = $derived(
    sentence
      ? sentence.top_tokens[depth][position].map((token, k) => ({
          label: token,
          value: sentence.top_probs[depth][position][k],
          kind: 'prob' as const,
        }))
      : [],
  );
</script>

<Piece
  id="logit-lens"
  title="GPT-2's guess after every block"
  data="real"
  prompt="Press play and read the last column downwards. Then click another column, or try another sentence."
  source="lessons/m05_llms/l09_interpretability/export.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} ready={data !== null}>
    {#snippet children()}
      {#if sentence}
        <div class="frame">
          <div class="panels">
            <p class="sentence">{sentence.text} <strong>…</strong></p>
            <div class="grid-wrap" use:box.observe>
              <table aria-label="Most likely next token by depth and position">
                <thead>
                  <tr>
                    <th class="corner" scope="col">{hidden ? `… ${hidden} more` : 'input'}</th>
                    {#each columns as p (p)}
                      <th scope="col">
                        <button
                          type="button"
                          class:is-on={p === position}
                          aria-pressed={p === position}
                          onclick={() => (picked = p === last ? null : p)}
                        >
                          {show(sentence.tokens[p])}
                        </button>
                      </th>
                    {/each}
                  </tr>
                </thead>
                <tbody>
                  {#each { length: DEPTHS } as _, d (d)}
                    <tr class:is-now={d === depth}>
                      <th scope="row">{depthName(d)}</th>
                      {#each columns as p (p)}
                        {@const prob = sentence.top_probs[d][p][0]}
                        <td class:is-column={p === position}>
                          <span
                            class="cell"
                            class:is-answer={sentence.answer_rank[d][p] === 0}
                            style:opacity={opacity(d)}
                            style:background={kindMix('prob', prob * 0.42)}
                          >
                            {show(sentence.top_tokens[d][p][0])}
                          </span>
                        </td>
                      {/each}
                    </tr>
                  {/each}
                </tbody>
              </table>
            </div>
            <section class="side" aria-label="Top guesses at this depth">
              <p class="note">
                After <strong>“{show(sentence.tokens[position])}”</strong>, at {depthName(depth)}:
              </p>
              <BarList
                label="Five most likely next tokens at this depth"
                items={bars}
                max={1}
                labelWidth="6.5rem"
                showWhitespace
                format={(v) => (v < 0.0005 ? '<0.1%' : fmtPct(v, v < 0.1 ? 1 : 0))}
              />
              <p class="note">
                The model ends up saying <strong>“{show(sentence.answer[position])}”</strong>. At
                this depth that is guess number {(
                  sentence.answer_rank[depth][position] + 1
                ).toLocaleString('en-US')}
                of 50,257.
              </p>
            </section>
          </div>
        </div>
        <Legend items={[{ kind: 'prob', label: 'greener: more certain', mark: 'box' }]} />
        <p class="key"><span class="outline" aria-hidden="true"></span>already the final answer</p>
      {:else}
        <p class="loading">Loading the lens…</p>
      {/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if sentence}
      <Readout
        label="top guess"
        hint={depthName(depth)}
        value={show(sentence.top_tokens[depth][position][0])}
        kind="prob"
        large
      />
      <Readout label="its probability" value={fmtPct(sentence.top_probs[depth][position][0], 0)} />
      <Readout
        label="settles at"
        hint="and stays"
        value={depthName(sentence.first_layer[position])}
      />
      <div class="goal">
        <Goal
          id="m05-l08-stop-at-washington"
          label="On the president sentence, stop at the first block where the last column says Washington."
          met={sentenceId === 'george' && picked === null && depth === 11 && !tl.playing}
          success="Block 11 of 12. From block 5 to block 10 it would have said George Bush."
        />
      </div>
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Sentence"
      bind:value={sentenceId}
      options={Object.keys(NAMES).map((id) => ({ value: id, label: NAMES[id] }))}
      onchange={() => (picked = null)}
    />
  {/snippet}
</Piece>

<style>
  .frame {
    container-type: inline-size;
  }
  .panels {
    display: grid;
    gap: var(--sp-4) var(--sp-5);
    margin-bottom: var(--sp-3);
  }
  .sentence {
    grid-column: 1 / -1;
    margin: 0;
    font-family: var(--font-body);
    color: var(--text-2);
  }
  .goal {
    display: contents;
  }
  /* A film cannot be asked to do something. */
  :global(.instrument.is-capture) .goal {
    display: none;
  }
  .grid-wrap,
  .side {
    min-width: 0;
  }
  @container (min-width: 52rem) {
    .panels {
      grid-template-columns: minmax(0, 1fr) 17rem;
    }
  }
  table {
    width: 100%;
    margin: 0;
    table-layout: fixed;
    border-collapse: separate;
    border-spacing: 2px;
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 1.3;
  }
  th,
  td {
    padding: 0;
    border: 0;
    text-align: center;
    font-weight: 400;
  }
  th[scope='row'],
  .corner {
    width: 78px;
    text-align: left;
    color: var(--text-3);
    white-space: nowrap;
  }
  .is-now th {
    color: var(--text);
  }
  thead button {
    width: 100%;
    padding: 3px 1px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font: inherit;
    color: var(--text);
    background: color-mix(in oklab, var(--c-token) 18%, transparent);
    border: 1px solid transparent;
    border-radius: var(--r-chip);
    cursor: pointer;
  }
  thead button.is-on {
    border-color: var(--c-token);
  }
  thead button:focus-visible {
    outline: var(--focus);
  }
  .cell {
    display: block;
    height: 22px;
    padding: 2px 1px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: var(--text);
    border: 1px solid transparent;
    border-radius: var(--r-chip);
  }
  .cell.is-answer {
    border-color: var(--text);
  }
  td.is-column {
    background: var(--grid);
    border-radius: var(--r-chip);
  }
  .note {
    margin: 0 0 var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .side .note:last-child {
    margin: var(--sp-3) 0 0;
    min-height: 4.5em;
  }
  .key {
    display: flex;
    align-items: center;
    gap: 0.5em;
    margin: var(--sp-1) 0 0;
    font: 400 var(--fs-00) / 1.4 var(--font-mono);
    color: var(--text-2);
  }
  .outline {
    width: 0.7rem;
    height: 0.7rem;
    border: 1px solid var(--text);
    border-radius: 2px;
  }
  strong {
    color: var(--text);
    font-weight: 600;
  }
  .loading {
    margin: 0;
    min-height: 380px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
