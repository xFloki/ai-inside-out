<!--
  UnrolledSteps: the first four characters of a line going through the RNN.
  One box per step, but it is the same cell with the same weights every time:
  the only thing that changes from box to box is the hidden state handed on.
  The guesses are the trained RNN's, from models.json.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Scene, Step, Timeline, FlowDiagram } from '@kit';
  import type { FlowEdge, FlowMessage, FlowNode } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct, showWhitespace } from '@core/format';
  import { LESSON, type Models } from './sequences';

  const N = 4;
  /** Seconds per character: the inputs arrive, then the guess leaves. */
  const PER_STEP = 2;

  let models = $state.raw<Models | null>(null);
  let failed = $state('');
  const tl = new Timeline({ duration: N * PER_STEP, steps: N });

  onMount(() => {
    loadData<Models>(LESSON, 'models')
      .then((d) => (models = d))
      .catch((error: Error) => (failed = error.message));
  });

  const preset = $derived(models?.presets[0] ?? null);
  const quote = (ch: string) => `“${showWhitespace(ch)}”`;

  const nodes = $derived.by((): FlowNode[] => {
    if (!preset) return [];
    const guesses = preset.predictions.rnn;
    const out: FlowNode[] = [];
    for (let i = 0; i < N; i++) {
      // Wide screens: time runs left to right. Narrow screens: top to bottom.
      out.push({
        id: `x${i}`,
        label: quote(preset.text[i]),
        sub: `input ${i + 1}`,
        kind: 'token',
        shape: 'pill',
        x: i,
        y: 2,
        cx: 0,
        cy: i,
      });
      out.push({
        id: `h${i}`,
        label: 'RNN cell',
        sub: i === 0 ? 'h = zeros' : 'same weights',
        kind: 'vector',
        x: i,
        y: 1,
        cx: 1,
        cy: i,
      });
      out.push({
        id: `y${i}`,
        label: `${quote(guesses.top_chars[i][0])} ${fmtPct(guesses.top_probs[i][0], 0)}`,
        sub: 'best guess',
        kind: 'prob',
        shape: 'pill',
        x: i,
        y: 0,
        cx: 2,
        cy: i,
      });
    }
    return out;
  });

  const edges = $derived.by((): FlowEdge[] => {
    const out: FlowEdge[] = [];
    for (let i = 0; i < N; i++) {
      out.push({ from: `x${i}`, to: `h${i}`, kind: 'token' });
      out.push({ from: `h${i}`, to: `y${i}`, kind: 'prob' });
      if (i + 1 < N) out.push({ from: `h${i}`, to: `h${i + 1}`, kind: 'vector' });
    }
    return out;
  });

  const messages = $derived.by((): FlowMessage[] => {
    const out: FlowMessage[] = [];
    for (let i = 0; i < N; i++) {
      const at = i * PER_STEP;
      out.push({ edge: [`x${i}`, `h${i}`], at: at + 0.1, duration: 0.7 });
      if (i > 0)
        out.push({ edge: [`h${i - 1}`, `h${i}`], at: at + 0.1, duration: 0.7, label: 'h' });
      out.push({ edge: [`h${i}`, `y${i}`], at: at + 1.0, duration: 0.7 });
    }
    return out;
  });

  const step = $derived(tl.step);
  const done = $derived(Array.from({ length: step }, (_, i) => [`x${i}`, `h${i}`, `y${i}`]).flat());
</script>

<Piece
  id="unrolled-rnn"
  title="The same cell, four times"
  data="real"
  prompt="Press play, or step with the arrow keys. Follow what is handed from cell to cell."
  source="lessons/m02_neural_networks/l06_sequences/rnn.py"
  onreset={() => tl.reset()}
  width="text"
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else}
    <Scene timeline={tl} ready={models !== null}>
      {#snippet children()}
        {#if nodes.length}
          <FlowDiagram
            label="A recurrent network unrolled over four characters: each cell takes one character and the hidden state of the cell before it, and gives a guess and a new hidden state"
            {nodes}
            {edges}
            {messages}
            t={tl.t}
            active={[`h${step}`]}
            {done}
          />
        {:else}
          <p class="status">Loading…</p>
        {/if}
      {/snippet}
      {#snippet caption()}
        <Step at={0}>
          The first character goes in. There is no memory yet, so the hidden state starts as 64
          zeros. Out come a guess for the next character and a new hidden state, <span class="h">
            h
          </span>.
        </Step>
        <Step at={1}>
          The second character goes into the same cell, together with <span class="h">h</span> from the
          first step. That vector is everything the network knows about what it has read.
        </Step>
        <Step at={2}>
          Again. The cell cannot look back at the first two characters: it only sees the third one
          and the 64 numbers handed over.
        </Step>
        <Step at={3}>
          And again, for as long as the text goes on. Four boxes are drawn here, but there is one
          set of weights. The diagram is the same loop, unrolled in time.
        </Step>
      {/snippet}
    </Scene>
  {/if}
</Piece>

<style>
  .h {
    font-family: var(--font-mono);
  }
  .status {
    margin: 0;
    padding: var(--sp-6);
    color: var(--text-2);
  }
</style>
