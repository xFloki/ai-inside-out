<!--
  Whisper tiny writes down what it hears, one token at a time, and shows which part of the sound
  it was looking at. Five recorded runs: clean speech, two levels of noise, silence and a tune.

  Everything comes from whisper.json and mels.bin, recorded from the real model by the export.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Readout, Scene, Segmented, Timeline } from '@kit';
  import { loadData, loadTensors, type Tensor } from '@core/data';
  import { fmtPct, showWhitespace } from '@core/format';
  import SpectrogramView from './SpectrogramView.svelte';
  import { LESSON, SAMPLE_RATE, toFloat, type Whisper } from './data';
  import { Player } from './player.svelte';

  const LABELS: Record<string, string> = {
    speech: 'clean speech',
    noisy: 'noisy',
    very_noisy: 'very noisy',
    silence: 'silence',
    tune: 'a tune',
  };
  const tl = new Timeline({ duration: 6 });
  const player = new Player();
  let whisper = $state.raw<Whisper | null>(null);
  let mels = $state.raw<Record<string, Tensor> | null>(null);
  let sounds = $state.raw<Record<string, Tensor> | null>(null);
  let name = $state('speech');

  onMount(() => {
    void Promise.all([
      loadData<Whisper>(LESSON, 'whisper'),
      loadTensors(LESSON, 'mels'),
      loadTensors(LESSON, 'sounds'),
    ]).then(([w, m, s]) => {
      whisper = w;
      mels = m;
      sounds = s;
    });
    return () => player.close();
  });

  const clip = $derived(whisper?.clips.find((c) => c.name === name));
  const seconds = $derived((sounds?.[name]?.shape[0] ?? SAMPLE_RATE) / SAMPLE_RATE);
  /** The exported picture is rows of pitch; the view wants slices of time. */
  const picture = $derived.by(() => {
    const mel = mels?.[name];
    if (!mel) return null;
    const [bins, slices] = mel.shape as [number, number];
    const values = new Float32Array(bins * slices);
    for (let k = 0; k < bins; k++)
      for (let s = 0; s < slices; s++) values[s * bins + k] = mel.data[k * slices + s]! / 255;
    return { values, bins, slices };
  });

  const count = $derived(clip?.tokens.length ?? 1);
  const written = $derived(Math.min(count, Math.floor(tl.progress * count * 1.0001 + 0.35)));
  const current = $derived(written > 0 ? clip?.tokens[written - 1] : undefined);
  const text = $derived(
    clip?.tokens
      .slice(0, written)
      .map((t) => t.text)
      .join('')
      .trim() ?? '',
  );
  const looks = $derived.by(() => {
    const a = current?.attention ?? [];
    return `M0 1${a.map((v, i) => `L${i} ${(1 - v).toFixed(3)}L${i + 1} ${(1 - v).toFixed(3)}`).join('')}L${a.length} 1Z`;
  });
</script>

<Piece
  id="whisper-reads"
  title="Whisper writes down what it hears"
  data="real"
  prompt="Listen to the clean clip and compare with the text. Then try silence."
  source="lessons/m09_generative_media/l06_audio/with_libraries.py"
  grid={false}
  onreset={() => {
    name = 'speech';
    player.stop();
    tl.reset();
  }}
>
  <Scene timeline={tl} ready={picture !== null && clip !== undefined} autoplay>
    <SpectrogramView
      {picture}
      {seconds}
      yLabel="80 mel rows, low to high"
      height={220}
      label="Log-mel spectrogram of the {LABELS[name]} clip, the picture Whisper reads"
    />
    <p class="name">
      {#if current}Where the model looks while it writes <b>{showWhitespace(current.text)}</b>
      {:else}Where the model looks while it writes{/if}
    </p>
    <svg
      viewBox="0 0 {current?.attention.length ?? 1} 1"
      preserveAspectRatio="none"
      class="looks"
      aria-hidden="true"
    >
      <path d={looks} />
    </svg>
    <ol class="tokens" aria-label="Tokens written so far">
      {#each clip?.tokens ?? [] as token, i (i)}
        <li class:is-out={i >= written} class:is-now={i === written - 1}>
          <button
            type="button"
            onclick={() => {
              tl.pause();
              tl.seek(((i + 0.8) / count) * tl.duration);
            }}
          >
            {showWhitespace(token.text)}<small>{fmtPct(token.p, 0)}</small>
          </button>
        </li>
      {/each}
    </ol>
    {#snippet caption()}
      {#if name === 'tune'}
        It would rather write “{clip?.text_without_bans}”. The library forbids brackets, so “you” is
        what is left.
      {:else if name === 'silence'}
        Nothing to hear, and still a most likely next word.
      {:else}
        Each token appears with the chance the model gave it.
      {/if}
    {/snippet}
    {#snippet position()}token {written} of {count}{/snippet}
  </Scene>

  {#snippet readout()}
    <!-- A row of its own, so that the growing text does not push the others around. -->
    <div class="written"><Readout label="Whisper writes" value={text || '…'} kind="prob" /></div>
    <Readout
      label="really in the clip"
      value={name === 'silence' || name === 'tune' ? 'no words at all' : (whisper?.spoken ?? '')}
      kind="token"
    />
    <Readout label="its own guess that nobody speaks" value={fmtPct(clip?.no_speech ?? 0, 0)} />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Clip"
      bind:value={name}
      options={Object.entries(LABELS).map(([value, label]) => ({ value, label }))}
      onchange={() => {
        player.stop();
        tl.reset();
      }}
    />
    <Button
      disabled={!sounds}
      onclick={() => (player.playing ? player.stop() : player.play(toFloat(sounds![name]!.data)))}
    >
      {player.playing ? 'Stop' : 'Listen to the clip'}
    </Button>
  {/snippet}
</Piece>

<style>
  .written {
    flex: 1 0 100%;
    min-width: 0;
  }
  .name {
    margin: var(--sp-3) 0 var(--sp-1);
    font-size: var(--fs-0);
    color: var(--inst-ink-2);
  }
  .name b {
    font-family: var(--font-mono);
    color: var(--inst-ink);
  }
  .looks {
    display: block;
    width: calc(100% - 34px);
    height: 44px;
    margin-left: 34px;
    border-bottom: 1px solid var(--inst-edge);
  }
  .looks path {
    fill: color-mix(in oklab, var(--c-attention) 65%, var(--surface));
  }
  .tokens {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    margin: var(--sp-4) 0 0;
    padding: 0;
    list-style: none;
  }
  .tokens li.is-out {
    visibility: hidden;
  }
  button {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    padding: 2px 6px;
    border: 1px solid var(--c-prob);
    border-radius: var(--r-chip);
    background: none;
    color: var(--inst-ink);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    cursor: pointer;
  }
  .is-now button {
    background: color-mix(in oklab, var(--c-prob) 22%, var(--surface));
  }
  button:focus-visible {
    outline: 2px solid var(--inst-ink);
    outline-offset: 2px;
  }
  small {
    font-size: var(--fs-00);
    color: var(--inst-ink-2);
  }
</style>
