<!--
  UnmaskRace: the same small transformer writing a sentence in two ways, call by call. Above, the
  diffusion model fills a hidden line in a chosen number of rounds. Below, its left-to-right twin
  writes one character per call. The sentences are the first four each model produced, mistakes
  included.

  Data: runs.json, written by lessons/m11_beyond_transformers/l02_text_diffusion/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Scene, Segmented, Timeline } from '@kit';
  import { loadData } from '@core/data';
  import CellLegend from './CellLegend.svelte';
  import CharCells from './CharCells.svelte';

  interface Runs {
    length: number;
    diffusion: Record<string, { frames: string[]; correct: boolean }[]>;
    left_to_right: { text: string; correct: boolean }[];
  }

  const LESSON = 'm11_beyond_transformers/l02_text_diffusion';
  const CALLS = 44;
  const OPTIONS = ['4', '11', '22', '44'];
  const START = '22';

  let runs = $state<Runs | null>(null);
  let rounds = $state(START);
  let which = $state(0);
  const tl = new Timeline({ duration: 11, steps: CALLS + 1 });

  onMount(async () => {
    runs = await loadData<Runs>(LESSON, 'runs');
  });

  function restart(change: () => void) {
    change();
    tl.reset();
  }

  const hidden = '#'.repeat(CALLS);
  const calls = $derived(tl.atEnd ? CALLS : tl.step);
  const run = $derived(runs?.diffusion[rounds][which]);
  const round = $derived(Math.min(calls, Number(rounds)));
  const canvas = $derived(run?.frames[round] ?? hidden);
  const canvasBefore = $derived(
    round > 0 && round === calls ? run?.frames[round - 1] : canvas, // finished: nothing is new
  );
  const other = $derived(runs?.left_to_right[which]);
  const typed = (n: number) => (other ? other.text.slice(0, n) : '') + hidden.slice(n);

  const verdict = (correct: boolean | undefined, done: boolean) =>
    calls === 0
      ? ''
      : !done
        ? 'writing'
        : correct
          ? 'a correct sentence'
          : 'not a sentence of the game';
</script>

<Piece
  id="unmasking"
  title="A sentence out of the masks"
  data="real"
  prompt="Press play. Then switch to 4 rounds, play again, and read what comes out."
  source="lessons/m11_beyond_transformers/l02_text_diffusion/export.py"
  onreset={() =>
    restart(() => {
      rounds = START;
      which = 0;
    })}
  grid={false}
>
  <Scene timeline={tl} ready={runs !== null} speeds>
    {#snippet children()}
      <div class="race">
        <section>
          <header>
            <h4>Masked diffusion</h4>
            <span class="count">
              <b>{round}</b> of {rounds} calls
              <span class="verdict" class:is-done={round === Number(rounds)}>
                {verdict(run?.correct, round === Number(rounds))}
              </span>
            </span>
          </header>
          <CharCells text={canvas} before={canvasBefore} label="Diffusion model" />
        </section>
        <section>
          <header>
            <h4>Left to right</h4>
            <span class="count">
              <b>{calls}</b> of {CALLS} calls
              <span class="verdict" class:is-done={calls === CALLS}>
                {verdict(other?.correct, calls === CALLS)}
              </span>
            </span>
          </header>
          <CharCells
            text={typed(calls)}
            before={calls > 0 ? typed(calls - 1) : undefined}
            label="Left-to-right model"
          />
        </section>
        <CellLegend />
      </div>
    {/snippet}
    {#snippet position()}
      call {calls}
    {/snippet}
  </Scene>
  {#snippet controls()}
    <Segmented
      label="Rounds of diffusion"
      options={OPTIONS}
      bind:value={() => rounds, (v) => restart(() => (rounds = v))}
    />
    <Button variant="quiet" onclick={() => restart(() => (which = (which + 1) % 4))}>
      Next sentence ({which + 1} of 4)
    </Button>
  {/snippet}
</Piece>

<style>
  .race {
    display: grid;
    gap: var(--sp-5);
  }
  section {
    display: grid;
    gap: var(--sp-2);
    min-width: 0;
  }
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--sp-1) var(--sp-4);
  }
  h4 {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
  }
  .count {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
  }
  .count b {
    color: var(--text);
  }
  .verdict {
    margin-left: 0.8em;
    color: var(--text-3);
  }
  .verdict:empty {
    display: none;
  }
  .verdict.is-done {
    color: var(--text);
  }
  /* Narrow screens: always two lines, so nothing below moves when the verdict arrives. */
  @media (max-width: 40rem) {
    header {
      display: grid;
    }
  }
</style>
