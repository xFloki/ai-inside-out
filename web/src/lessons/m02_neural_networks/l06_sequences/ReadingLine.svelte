<!--
  ReadingLine: a line of Shakespeare read one character at a time by an RNN, a
  GRU or an LSTM. At every character it shows the whole memory (the hidden
  state), the guess for the next character, and how much each earlier character
  still matters for that guess. Everything was computed by export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Timeline,
    Segmented,
    Toggle,
    Readout,
    Heatmap,
    TokenStrip,
    BarList,
  } from '@kit';
  import { loadData, loadTensors, type Tensor } from '@core/data';
  import { fmt, fmtPct, fmtSigned, showWhitespace } from '@core/format';
  import {
    LESSON,
    hiddenColumns,
    influenceShares,
    meanLoss,
    stillCounting,
    type Cell,
    type Models,
  } from './sequences';

  /** Seconds a character stays on screen at normal speed. */
  const PER_CHAR = 0.2;
  /** Characters already read when the piece opens: up to the comma of “I have a daughter,”. */
  const START = 17;

  let models = $state.raw<Models | null>(null);
  let hidden = $state.raw<Record<string, Tensor> | null>(null);
  let influence = $state.raw<Record<string, Tensor> | null>(null);
  let failed = $state('');
  // One timeline per line of text. One step per prediction: after each character except the
  // last, which has no "next" to check.
  let timelines = $state.raw<Timeline[]>([]);

  let cell = $state<Cell>('rnn');
  let line = $state(0);
  let showSpaceUnit = $state(false);
  let memoryWidth = $state(700);

  onMount(() => {
    Promise.all([
      loadData<Models>(LESSON, 'models'),
      loadTensors(LESSON, 'hidden'),
      loadTensors(LESSON, 'influence'),
    ])
      .then(([m, h, g]) => {
        timelines = m.presets.map(({ length }) => {
          const timeline = new Timeline({ duration: (length - 1) * PER_CHAR, steps: length - 1 });
          timeline.goToStep(START);
          return timeline;
        });
        models = m;
        hidden = h;
        influence = g;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const ready = $derived(models !== null && hidden !== null && influence !== null);
  const preset = $derived(models?.presets[line] ?? null);
  const T = $derived(preset?.length ?? 2);
  const tl = $derived(timelines[line] ?? null);
  const t = $derived(tl ? Math.min(T - 2, tl.step) : 0);

  const chars = $derived(preset ? Array.from(preset.text) : []);
  const shares = $derived.by(() => {
    const g = influence?.[`${cell}/${line}`];
    return g ? influenceShares(g.data, T, t) : [];
  });
  const states = $derived.by(() => {
    const h = hidden?.[`${cell}/${line}`];
    return h && models ? hiddenColumns(h.data, T, models.hidden_size, t) : [];
  });
  const predictions = $derived(preset?.predictions[cell] ?? null);
  const guesses = $derived(
    predictions
      ? predictions.top_chars[t].map((ch, i) => ({
          label: showWhitespace(ch),
          value: predictions.top_probs[t][i],
          note: ch === chars[t + 1] ? 'this is what came next' : undefined,
        }))
      : [],
  );
  const truth = $derived(chars[t + 1] ?? '');
  const pTruth = $derived(predictions?.p_next[t] ?? NaN);
  const hit = $derived(predictions ? predictions.top_chars[t][0] === truth : false);
  const hiddenSize = $derived(models?.hidden_size ?? 64);
  const info = $derived(models?.cells[cell] ?? null);
  const spaceUnit = $derived(info?.space_unit ?? null);

  const LINES = ['I have a…', 'A man well…', 'We will go…', 'And every day…'];

  function reset() {
    cell = 'rnn';
    line = 0;
    showSpaceUnit = false;
    for (const timeline of timelines) {
      timeline.pause();
      timeline.goToStep(START);
    }
  }
</script>

<Piece
  id="reading-line"
  title="One line, one character at a time"
  data="real"
  prompt="Switch from RNN to LSTM and look at the very first character. Then drag back to the start and press play."
  source="lessons/m02_neural_networks/l06_sequences/export.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !ready || !tl || !preset}
    <p class="status">Loading…</p>
  {:else}
    {#key tl}
      <Scene timeline={tl} {ready} speeds>
        {#snippet children()}
          <div class="stage">
            <Segmented
              label="Model"
              bind:value={cell}
              options={[
                { value: 'rnn', label: 'RNN' },
                { value: 'gru', label: 'GRU' },
                { value: 'lstm', label: 'LSTM' },
              ]}
            />
            <section class="read">
              <p class="caption">
                read so far · the fill of a character is how much it still matters for the next
                guess
              </p>
              <div class="strip">
                <TokenStrip
                  label="Characters read so far. The fill of each is its influence on the prediction of the next character."
                  tokens={chars.slice(0, t + 1)}
                  weights={shares}
                  weightKind="grad"
                  selected={t}
                  onselect={(index) => index !== null && tl.goToStep(index)}
                  format={(w) => `${fmtPct(w, 0)} of the strongest`}
                  showWhitespace
                  dense
                />
              </div>
            </section>
            <div class="split">
              <section class="memory" bind:clientWidth={memoryWidth}>
                <p class="caption">
                  {cell === 'lstm'
                    ? 'its hidden state h (its cell state c, 64 more numbers, is not shown)'
                    : 'its memory'} · {hiddenSize} hidden units (rows) after each character (columns),
                  blue below zero, orange above
                </p>
                <Heatmap
                  label={`Hidden state of the ${info?.name} after each character of the line`}
                  values={states}
                  colLabels={memoryWidth > 560 ? chars.map(showWhitespace) : undefined}
                  diverging
                  domain={[-1, 1]}
                  showValues={false}
                  cellSize={16}
                  minCellSize={7}
                  aspect={3.2}
                  highlightCol={showSpaceUnit ? null : t}
                  highlightRow={showSpaceUnit && spaceUnit ? spaceUnit.unit : null}
                  format={(v) => fmtSigned(v, 2)}
                  rowTitle="hidden unit"
                  colTitle="character"
                  legend
                  align="start"
                />
                {#if showSpaceUnit && spaceUnit}
                  <p class="note">
                    Unit {spaceUnit.unit} of the {info?.name}: on average
                    {fmtSigned(spaceUnit.mean_after_space, 2)} right after a space and
                    {fmtSigned(spaceUnit.mean_elsewhere, 2)} after any other character, over
                    {spaceUnit.n_chars.toLocaleString('en-US')} characters of text it never trained on.
                    Nobody told it to keep track of spaces. It is the clearest of {spaceUnit.n_tracking}
                    units that do.
                  </p>
                {/if}
              </section>
              <section class="guess">
                <p class="caption">its three best guesses for the next character</p>
                <BarList
                  label="The three most likely next characters"
                  items={guesses}
                  kind="prob"
                  max={1}
                  labelWidth="2rem"
                />
                <p class="truth">
                  What came next:
                  {#if truth === ' '}a space{:else}<span class="ch">{truth}</span>{/if}
                  {#if hit}
                    · its first guess
                  {:else}
                    · it gave that {fmtPct(pTruth, 1)}
                  {/if}
                </p>
              </section>
            </div>
          </div>
        {/snippet}
        {#snippet position()}
          <span class="position">guess {t + 1}/{T - 1}</span>
        {/snippet}
      </Scene>
    {/key}
  {/if}

  {#snippet readout()}
    {#if ready && models && predictions}
      <Readout label="characters read" value={`${t + 1}`} hint={`of ${T}`} kind="token" />
      <Readout
        label="still count"
        value={`${stillCounting(shares)}`}
        hint="at 10% of the strongest or more"
        kind="grad"
      />
      <Readout label="given to the true next character" value={fmtPct(pTruth, 1)} kind="prob" />
      <Readout
        label="loss so far"
        value={fmt(meanLoss(predictions.p_next, t), 2)}
        hint="mean per character"
        kind="grad"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Line"
      bind:value={line}
      options={LINES.map((label, value) => ({ value, label }))}
    />
    <Toggle label="Point out the space unit" bind:checked={showSpaceUnit} />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6);
    color: var(--text-2);
  }
  .stage {
    display: grid;
    gap: var(--sp-5);
  }
  .caption {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  /* Room for two rows of chips, so the picture below does not jump when the line wraps. */
  .strip {
    min-height: 4.2rem;
  }
  .split {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-5);
  }
  @media (min-width: 56rem) {
    .strip {
      min-height: 0;
    }
    .split {
      grid-template-columns: minmax(0, 3fr) minmax(14rem, 1fr);
    }
  }
  .memory,
  .guess,
  .read {
    min-width: 0;
  }
  .note,
  .truth {
    margin: var(--sp-3) 0 0;
    max-width: 62ch;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text);
  }
  .ch {
    font-family: var(--font-mono);
    padding: 0 var(--sp-1);
    border: 1px solid var(--line-strong);
    border-radius: 3px;
  }
  .position {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
</style>
