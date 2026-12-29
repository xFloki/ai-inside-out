<!--
  One training window, taken apart: 10 characters are 9 questions of the form "what comes next?".
  For the checkpoint chosen with the slider, each row shows the probability the model gives to
  the true answer and what that answer costs. The average of the costs is the loss of the window.
  The probabilities come from training.json (window_probs), written by export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct, showWhitespace } from '@core/format';
  import { LESSON, windowLoss, type Training } from '@lessons/m05_llms/l01_pretraining/training';

  let data = $state<Training | null>(null);
  let chosen = $state(0);

  onMount(async () => {
    data = await loadData<Training>(LESSON, 'training');
  });

  const checkpoints = $derived(data?.checkpoints ?? []);
  const now = $derived(checkpoints[Math.min(chosen, Math.max(0, checkpoints.length - 1))]);
  const text = $derived(data?.window ?? '');
  const rows = $derived(
    now
      ? now.window_probs.map((p, t) => ({
          context: text.slice(0, t + 1),
          target: text[t + 1],
          p,
          cost: -Math.log(Math.max(p, 5e-5)),
        }))
      : [],
  );
  const loss = $derived(now ? windowLoss(now.window_probs) : 0);
</script>

<Piece
  id="window-questions"
  title="One window of text is nine questions"
  data="real"
  prompt="Move the slider from step 0 to step 3,000. Which answers become cheap, and which stay expensive?"
  source="lessons/m05_llms/l01_pretraining/train.py"
  width="text"
  onreset={() => (chosen = 0)}
>
  {#if data && now}
    <table>
      <caption class="visually-hidden">
        For each position of the window “{text}”: the characters seen so far, the character that
        follows, the probability the model gives it at step {now.step}, and its cost.
      </caption>
      <thead>
        <tr>
          <th scope="col">the model has read</th>
          <th scope="col">next</th>
          <th scope="col" class="num">p(next)</th>
          <th scope="col" class="num">cost, −ln&nbsp;p</th>
        </tr>
      </thead>
      <tbody>
        {#each rows as row, t (t)}
          <tr>
            <td class="context">{showWhitespace(row.context)}</td>
            <td><span class="target">{showWhitespace(row.target)}</span></td>
            <td class="num bar">
              <span class="track">
                <span class="fill" style:width={`${Math.max(1, row.p * 100)}%`}></span>
              </span>
              <span class="value">{fmtPct(row.p, 1)}</span>
            </td>
            <td class="num">{fmt(row.cost)}</td>
          </tr>
        {/each}
      </tbody>
      <tfoot>
        <tr>
          <th scope="row" colspan="3">loss of this window: the average cost</th>
          <td class="num total">{fmt(loss)}</td>
        </tr>
      </tfoot>
    </table>
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet readout()}
    {#if data && now}
      <Readout label="training step" value={now.step.toLocaleString('en-US')} />
      <Readout label="loss of this window" value={fmt(loss)} kind="grad" />
      <Readout label="uniform guess" value={fmt(data.baselines.uniform)} hint="ln 65" />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Training step"
      bind:value={chosen}
      min={0}
      max={Math.max(1, checkpoints.length - 1)}
      step={1}
      format={(i) => (checkpoints[i]?.step ?? 0).toLocaleString('en-US')}
      kind="neutral"
      width="16rem"
    />
  {/snippet}
</Piece>

<style>
  table {
    width: 100%;
    border-collapse: collapse;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  th {
    font-weight: 400;
    color: var(--text-2);
    text-align: left;
    font-size: var(--fs-00);
  }
  th,
  td {
    padding: var(--sp-1) var(--sp-2);
    border-bottom: 1px solid var(--line);
    white-space: nowrap;
  }
  .num {
    text-align: right;
  }
  .context {
    color: var(--c-token);
  }
  .target {
    display: inline-block;
    min-width: 1.6em;
    padding: 0 var(--sp-1);
    text-align: center;
    border: 1px solid var(--c-prob);
    border-radius: var(--r-chip);
  }
  .bar {
    width: 34%;
  }
  /* The bar and its number sit side by side, so a long bar never runs under the number. */
  .track {
    display: inline-block;
    width: calc(100% - 8ch);
    height: 0.9em;
    vertical-align: middle;
    text-align: left;
  }
  .fill {
    display: block;
    height: 100%;
    border-radius: 0 3px 3px 0;
    background: color-mix(in oklab, var(--c-prob) 45%, var(--surface));
  }
  .value {
    display: inline-block;
    width: 6ch;
  }
  tfoot th,
  tfoot td {
    border-bottom: 0;
    padding-top: var(--sp-2);
    color: var(--text);
    font-size: var(--fs-0);
  }
  .total {
    font-weight: 600;
  }
  @media (max-width: 40rem) {
    th,
    td {
      padding: var(--sp-1);
    }
    th {
      white-space: normal;
    }
    .track {
      display: none;
    }
    .bar {
      width: auto;
    }
  }
  .visually-hidden {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
  .loading {
    margin: 0;
    min-height: 14rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
