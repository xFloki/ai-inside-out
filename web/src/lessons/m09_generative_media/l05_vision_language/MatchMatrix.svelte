<!--
  Eight drawings against eight captions while a tiny CLIP trains. Every cell is a cosine
  similarity; training pushes the diagonal up and everything else down. The learner scrubs
  through training and reads single cells.

  All numbers come from tiny_clip.json: a real training run, recorded by the export.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Goal, LineChart, Piece, Readout, Scene, Timeline, signMix } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtSigned } from '@core/format';
  import { LESSON, type TinyClip } from './data';

  const tl = new Timeline({ duration: 8 });
  let run = $state<TinyClip | null>(null);
  let cell = $state<{ r: number; c: number }>({ r: 0, c: 0 });

  onMount(async () => {
    run = await loadData<TinyClip>(LESSON, 'tiny_clip');
  });

  const last = $derived((run?.frames.length ?? 1) - 1);
  const frame = $derived(run?.frames[Math.round(tl.progress * last)]);
  const captions = $derived(run?.captions ?? []);
  /** How many rows have their largest value on the diagonal. */
  const wins = (rows: number[][]) =>
    rows.filter((line, r) => line.indexOf(Math.max(...line)) === r).length;
  const winners = $derived(wins(frame?.cosines ?? []));

  const firstPerfect = $derived(run?.frames.find((f) => wins(f.cosines) === 8));

  /** Paints one 24 × 24 drawing into its thumbnail. */
  function thumbnail(canvas: HTMLCanvasElement, pixels: number[][][]) {
    const ctx = canvas.getContext('2d')!;
    const data = ctx.createImageData(24, 24);
    pixels.flat().forEach((rgb, i) => data.data.set([...rgb, 255], i * 4));
    ctx.putImageData(data, 0, 0);
  }

  function move(event: KeyboardEvent) {
    const step = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[
      event.key
    ];
    if (!step) return;
    event.preventDefault();
    const keep = (v: number) => Math.min(7, Math.max(0, v));
    cell = { r: keep(cell.r + step[0]!), c: keep(cell.c + step[1]!) };
  }
</script>

<Piece
  id="match-matrix"
  title="Learning which caption goes with which drawing"
  data="real"
  prompt="Press play and watch the diagonal. Then point at a cell to read its score."
  source="lessons/m09_generative_media/l05_vision_language/tiny_clip.py"
  onreset={() => {
    cell = { r: 0, c: 0 };
    tl.reset();
  }}
>
  <Scene timeline={tl} ready={run !== null} autoplay>
    <div class="layout">
      <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
      <div
        class="matrix"
        role="application"
        tabindex="0"
        aria-label="Similarity matrix, drawings by captions. Arrow keys move the selected cell. {captions[
          cell.r
        ] ?? ''} drawing with caption {captions[cell.c] ?? ''}: {fmt(
          frame?.cosines[cell.r]?.[cell.c] ?? 0,
        )}"
        onkeydown={move}
      >
        <span class="corner">drawing ↓ caption →</span>
        {#each captions as caption, c (caption)}
          <span class="head" class:is-on={cell.c === c} class:is-new={run?.held_out[c]}>
            <span>{caption}</span>
          </span>
        {/each}
        {#each run?.images ?? [] as pixels, r (r)}
          <span class="thumb" class:is-on={cell.r === r} class:is-new={run?.held_out[r]}>
            <canvas width="24" height="24" {@attach (el) => thumbnail(el, pixels)}></canvas>
          </span>
          {#each captions as caption, c (caption)}
            {@const value = frame?.cosines[r]?.[c] ?? 0}
            <span
              class="cell"
              class:is-match={r === c}
              class:is-on={cell.r === r && cell.c === c}
              style:background={signMix(value * 0.9)}
              onpointerenter={() => (cell = { r, c })}
              onpointerdown={() => (cell = { r, c })}
              role="presentation"
            ></span>
          {/each}
        {/each}
      </div>
      <div class="side">
        <p class="scale" aria-hidden="true">
          <span>−1</span><i
            style:background="linear-gradient(to right, {signMix(-0.9)}, {signMix(0)}, {signMix(
              0.9,
            )})"
          ></i><span>+1</span>
        </p>
        <p class="note">
          <span class="key"><i class="key-match"></i> the right pair</span>
          <span class="key"><i class="key-new"></i> pair never shown in training</span>
        </p>
        {#if run && frame}
          <LineChart
            label="Loss during training"
            series={[
              {
                name: 'loss',
                kind: 'grad',
                points: run.frames.map((f) => ({ x: f.step, y: f.loss })),
              },
            ]}
            xLabel="training step"
            yLabel="loss"
            yDomain={[0, 3.5]}
            cursor={frame.step}
            height={170}
            legend="none"
          />
        {/if}
      </div>
    </div>
    {#snippet position()}step {frame?.step ?? 0}{/snippet}
  </Scene>

  {#snippet readout()}
    <Readout
      label="“{captions[cell.r] ?? ''}” drawing × “{captions[cell.c] ?? ''}”"
      value={fmtSigned(frame?.cosines[cell.r]?.[cell.c] ?? 0)}
      large
    />
    <Readout label="loss" value={fmt(frame?.loss ?? 0)} kind="grad" />
    <Readout
      label="drawings that pick their own caption, among these 8"
      value="{winners} of 8"
      kind="prob"
    />
    <Goal
      id="m09-l05-first-match"
      label="Pause at the first recorded step where all 8 drawings pick their own caption."
      met={!tl.playing && frame !== undefined && frame === firstPerfect}
      success="The last two pairs were never in the training set. The model put them together from parts it knew, although against all 16 captions “blue cross” is right only about half the time."
    />
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 26rem) minmax(0, 1fr);
    gap: var(--sp-6);
    align-items: center;
  }
  @media (max-width: 760px) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-4);
    }
  }
  .matrix {
    display: grid;
    grid-template-columns: 2.4rem repeat(8, minmax(0, 1fr));
    gap: 2px;
    touch-action: pan-y;
  }
  .matrix:focus-visible {
    outline: 2px solid var(--inst-ink);
    outline-offset: 4px;
  }
  .corner {
    align-self: end;
    font-size: var(--fs-00);
    line-height: 1.2;
    color: var(--inst-ink-3);
    writing-mode: vertical-rl;
    transform: rotate(180deg);
    justify-self: center;
  }
  .head {
    display: flex;
    justify-content: center;
    align-items: flex-end;
    height: 7.2rem;
    padding-bottom: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--inst-ink-2);
    white-space: nowrap;
  }
  .head span {
    writing-mode: vertical-rl;
    transform: rotate(180deg);
  }
  .thumb {
    display: grid;
    place-items: center;
    padding: 2px;
    border-radius: 3px;
  }
  .thumb canvas {
    width: 100%;
    image-rendering: pixelated;
    border-radius: 2px;
  }
  .is-new.head span,
  .is-new.thumb {
    outline: 1px dashed var(--inst-ink-3);
    outline-offset: -1px;
  }
  .is-new.head span {
    outline-offset: 2px;
  }
  .head.is-on {
    color: var(--inst-ink);
    font-weight: 600;
  }
  .cell {
    aspect-ratio: 1;
    border-radius: 2px;
  }
  .cell.is-match {
    box-shadow: inset 0 0 0 2px var(--inst-ink-2);
  }
  .cell.is-on {
    outline: 2px solid var(--inst-ink);
    outline-offset: 0;
    z-index: 1;
  }
  .side {
    display: grid;
    gap: var(--sp-3);
    min-width: 0;
  }
  .scale,
  .note {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-4);
    margin: 0;
    font-size: var(--fs-00);
    color: var(--inst-ink-2);
  }
  .scale i {
    flex: 0 1 12rem;
    height: 0.6rem;
    border-radius: 2px;
  }
  .key-match,
  .key-new {
    width: 0.9rem;
    height: 0.9rem;
    border-radius: 2px;
    box-shadow: inset 0 0 0 2px var(--inst-ink-2);
  }
  .key-new {
    box-shadow: none;
    border: 1px dashed var(--inst-ink-3);
  }
  .key {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
  }
</style>
