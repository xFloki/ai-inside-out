<!--
  Every call sends the conversation again. One column per call: the part that is
  new is solid, the part the model has been sent before is pale.
-->
<script lang="ts">
  import { Piece, Slider, Readout, Legend, Tooltip, ElementSize } from '@kit';
  import { fmtPct } from '@core/format';
  import { resend } from './resend';

  // The numbers worked through in the lesson text.
  const FIXED = 500;
  const START = { calls: 3, perRound: 300 };
  const MAX_CALLS = 20;

  let calls = $state(START.calls);
  let perRound = $state(START.perRound);

  const result = $derived(resend(calls, FIXED, perRound));
  let hover = $state<{ call: number; prompt: number; x: number } | null>(null);
  const box = new ElementSize(560, 240);
  const HEIGHT = 240;
  const PAD = { top: 22, bottom: 24 };

  const slot = $derived(box.width / Math.max(calls, 8));
  const barWidth = $derived(Math.min(slot * 0.72, 56));
  const left = $derived((box.width - slot * calls) / 2);
  // The scale leaves room above three calls, so that adding calls visibly adds height.
  const top = $derived(Math.max(result.written, 2400));
  const h = (tokens: number) => (tokens / top) * (HEIGHT - PAD.top - PAD.bottom);
  const base = HEIGHT - PAD.bottom;

  const columns = $derived(
    result.prompts.map((prompt, k) => {
      const fresh = k === 0 ? FIXED : perRound;
      return {
        call: k + 1,
        prompt,
        x: left + slot * k + (slot - barWidth) / 2,
        repeated: h(prompt - fresh),
        fresh: h(fresh),
      };
    }),
  );
  // When the columns are thin, only the last one is labeled: other labels would run into their neighbor.
  const labeled = (call: number) => slot >= 40 || call === calls;
  const ticked = (call: number) => slot >= 40 || call === 1 || call % 5 === 0;
  const labelX = (x: number) => Math.min(x + barWidth / 2, box.width - 20);

  function reset() {
    calls = START.calls;
    perRound = START.perRound;
  }
</script>

<Piece
  id="resend"
  title="The same text, sent again and again"
  data="illustrative"
  prompt="Drag `Calls` from 3 to 20. How many times more text is sent than was ever written?"
  source="web/src/lessons/m06_working_with_llms/l04_context_engineering/resend.ts"
  width="text"
  grid={false}
  onreset={reset}
>
  <div class="chart" use:box.observe>
    <svg
      width={box.width}
      height={HEIGHT}
      role="img"
      aria-label={`${calls} calls. The last prompt has ${result.written} tokens. All prompts together have ${result.sent} tokens.`}
    >
      <text class="tick" x="0" y="10">tokens in the prompt of each call</text>
      <line class="base" x1="0" x2={box.width} y1={base} y2={base} />
      {#each columns as c (c.call)}
        <rect
          class="repeated"
          x={c.x}
          y={base - c.repeated}
          width={barWidth}
          height={Math.max(0, c.repeated)}
        />
        <rect
          class="fresh"
          x={c.x}
          y={base - c.repeated - c.fresh}
          width={barWidth}
          height={c.fresh}
        />
        {#if labeled(c.call)}
          <text
            class="value"
            x={labelX(c.x)}
            y={base - c.repeated - c.fresh - 6}
            text-anchor="middle"
          >
            {c.prompt.toLocaleString('en-US')}
          </text>
        {/if}
        {#if ticked(c.call)}
          <text class="tick" x={c.x + barWidth / 2} y={HEIGHT - 7} text-anchor="middle">
            {c.call}
          </text>
        {/if}
      {/each}
      {#each columns as c (c.call)}
        <rect
          class="hit"
          role="presentation"
          x={left + slot * (c.call - 1)}
          y="0"
          width={slot}
          height={HEIGHT}
          onpointerenter={() => (hover = { call: c.call, prompt: c.prompt, x: c.x + barWidth / 2 })}
          onpointerleave={() => (hover = null)}
        />
      {/each}
    </svg>
    <Tooltip x={hover?.x ?? 0} y={40} visible={hover !== null} bound={box.width}>
      {#if hover}
        call {hover.call}: {hover.prompt.toLocaleString('en-US')} tokens
      {/if}
    </Tooltip>
  </div>

  {#snippet readout()}
    <Readout label="written" hint="tokens" value={result.written.toLocaleString('en-US')} />
    <Readout label="sent" hint="tokens" value={result.sent.toLocaleString('en-US')} large />
    <Readout label="sent before" value={fmtPct(1 - result.written / result.sent)} />
    <Legend
      items={[
        { label: 'new in this call', kind: 'token' },
        { label: 'sent before', kind: 'neutral' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Calls"
      bind:value={calls}
      min={1}
      max={MAX_CALLS}
      step={1}
      format={(v) => String(v)}
      kind="token"
    />
    <Slider
      label="Tokens per round"
      bind:value={perRound}
      min={50}
      max={600}
      step={50}
      format={(v) => String(v)}
      kind="token"
    />
  {/snippet}
</Piece>

<style>
  .chart {
    position: relative;
  }
  .hit {
    fill: transparent;
  }
  svg {
    display: block;
  }
  .base {
    stroke: var(--line);
  }
  .fresh {
    fill: var(--c-token);
  }
  .repeated {
    fill: color-mix(in oklab, var(--c-neutral) 80%, var(--surface));
  }
  .value,
  .tick {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    fill: var(--text-2);
  }
  .tick {
    fill: var(--text-3);
  }
</style>
