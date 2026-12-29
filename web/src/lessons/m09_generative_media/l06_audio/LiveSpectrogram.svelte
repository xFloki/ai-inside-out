<!--
  Sound turned into a picture. Pick a recorded or synthetic sound, or use your own microphone,
  and change how long each analyzed slice is.

  The recording comes from sounds.bin (written by the export). The analysis runs here, with the
  same math as spectrogram.py. Microphone sound stays in memory and is never sent anywhere.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Goal, Piece, Readout, Scene, Segmented, Timeline, Toggle } from '@kit';
  import { loadTensors } from '@core/data';
  import SpectrogramView from './SpectrogramView.svelte';
  import { LESSON, SAMPLE_RATE, toFloat } from './data';
  import { Player } from './player.svelte';
  import { notesAndClicks, resample, spectrogram, toDecibels, whistle } from './spectral';

  type Source = 'speech' | 'whistle' | 'notes' | 'tune' | 'mic';
  const LENGTH = 48_000;
  const SECONDS = LENGTH / SAMPLE_RATE;
  const SIZE = 2048;
  const TOP: Record<Source, number> = {
    speech: 5000,
    whistle: 4000,
    notes: 2000,
    tune: 2000,
    mic: 5000,
  };
  const SAYS: Record<Source, string> = {
    speech:
      'A person reads one sentence. Stripes are vowels: one voice, many pitches at once. Fuzzy tall patches are sounds like “s”.',
    whistle: 'A synthetic whistle that rises and falls. One pitch at a time, so one line.',
    notes: 'Two synthetic notes, close together, and two quick clicks in the middle.',
    tune: 'Plucked notes, one after the other. You could almost write the score from this.',
    mic: 'You, for three seconds.',
  };

  const tl = new Timeline({ duration: SECONDS });
  const player = new Player();
  const fit = (s: Float32Array) => {
    const out = new Float32Array(LENGTH);
    out.set(s.subarray(0, LENGTH));
    return out;
  };

  let sounds = $state.raw<Partial<Record<Source, Float32Array>>>({});
  let source = $state<Source>('speech');
  let window_ = $state(512);
  let audible = $state(false);
  let recording = $state(false);
  let problem = $state('');
  let stopRecording: (() => void) | null = null;

  onMount(() => {
    void loadTensors(LESSON, 'sounds').then((t) => {
      sounds = {
        ...sounds,
        speech: fit(toFloat(t.speech!.data)),
        tune: fit(toFloat(t.tune!.data)),
        whistle: whistle(LENGTH, SAMPLE_RATE),
        notes: notesAndClicks(LENGTH, SAMPLE_RATE),
      };
    });
    return () => {
      stopRecording?.();
      player.close();
    };
  });

  const samples = $derived(sounds[source] ?? null);
  const bins = $derived(Math.floor((TOP[source] / SAMPLE_RATE) * SIZE) + 1);
  const picture = $derived(
    samples ? toDecibels(spectrogram(samples, window_, recording ? 640 : 160, SIZE, bins)) : null,
  );
  const wave = $derived.by(() => {
    if (!samples) return '';
    // One vertical line per column: from the lowest to the highest sample in it.
    const columns = 300;
    const step = LENGTH / columns;
    let path = '';
    for (let c = 0; c < columns; c++) {
      let low = 0;
      let high = 0;
      for (let i = c * step; i < (c + 1) * step; i++) {
        low = Math.min(low, samples[i]!);
        high = Math.max(high, samples[i]!);
      }
      path += `M${c + 0.5} ${(20 - 19 * high).toFixed(1)}V${(20.4 - 19 * low).toFixed(1)}`;
    }
    return path;
  });

  // The clock of the scene is the master; the sound follows it.
  $effect(() => {
    if (tl.playing && audible && samples) player.play(samples, tl.t);
    else player.stop();
  });

  async function record() {
    problem = '';
    if (!navigator.mediaDevices?.getUserMedia) {
      problem = 'This browser gives the page no microphone.';
      return;
    }
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      problem = 'No microphone, or permission was denied. The other sounds work without one.';
      return;
    }
    tl.pause();
    const context = new AudioContext();
    const input = context.createMediaStreamSource(stream);
    // Deprecated in favor of worklets, but it works in every browser without a separate file.
    const tap = context.createScriptProcessor(4096, 1, 1);
    const wanted = Math.round(SECONDS * context.sampleRate);
    const heard = new Float32Array(wanted);
    let filled = 0;
    source = 'mic';
    recording = true;
    tl.seek(0);
    tap.onaudioprocess = (event) => {
      const chunk = event.inputBuffer.getChannelData(0);
      heard.set(chunk.subarray(0, wanted - filled), filled);
      filled = Math.min(wanted, filled + chunk.length);
      sounds = { ...sounds, mic: fit(resample(heard, context.sampleRate, SAMPLE_RATE)) };
      tl.seek((filled / wanted) * SECONDS);
      if (filled === wanted) stopRecording?.();
    };
    input.connect(tap);
    tap.connect(context.destination);
    stopRecording = () => {
      stopRecording = null;
      tap.disconnect();
      input.disconnect();
      stream.getTracks().forEach((track) => track.stop());
      void context.close();
      recording = false;
    };
  }
</script>

<Piece
  id="live-spectrogram"
  title="See a sound"
  data="real"
  prompt="Turn the sound on and press play. Then record your own voice, or whistle."
  source="lessons/m09_generative_media/l06_audio/spectrogram.py"
  grid={false}
  onreset={() => {
    stopRecording?.();
    source = 'speech';
    window_ = 512;
    problem = '';
    tl.reset();
  }}
>
  <Scene timeline={tl} ready={picture !== null} autoplay>
    <div class="stack">
      <p class="name">
        The wave: air pressure, {SAMPLE_RATE.toLocaleString('en-US')} numbers per second
      </p>
      <svg viewBox="0 0 300 40" preserveAspectRatio="none" class="wave" aria-hidden="true">
        <path d={wave} />
      </svg>
      <p class="name">The spectrogram: which pitches, when</p>
      <SpectrogramView
        {picture}
        seconds={SECONDS}
        top={TOP[source]}
        playhead={tl.atEnd || tl.t === 0 ? null : tl.t}
        label="Spectrogram of the chosen sound. {SAYS[source]}"
      />
    </div>
    {#snippet caption()}{problem || SAYS[source]}{/snippet}
    {#snippet position()}{tl.t.toFixed(1)} s{/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="each slice lasts" value="{(window_ / SAMPLE_RATE) * 1000} ms" kind="param" />
    <Readout
      label="pitches closer than this blur together"
      value="≈ {Math.round((4 * SAMPLE_RATE) / window_)} Hz"
      kind="vector"
    />
    <Goal
      id="m09-l06-split-notes"
      label="Choose “two notes, two clicks” and make the notes appear as two separate lines."
      met={source === 'notes' && window_ === 2048}
      success="Now look at the clicks: they smeared into one. A long slice hears pitch well and time badly."
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Sound"
      bind:value={source}
      disabled={recording}
      onchange={() => tl.seek(0)}
      options={[
        { value: 'speech', label: 'speech' },
        { value: 'whistle', label: 'whistle' },
        { value: 'notes', label: 'two notes, two clicks' },
        { value: 'tune', label: 'tune' },
        ...(sounds.mic ? [{ value: 'mic' as const, label: 'you' }] : []),
      ]}
    />
    <Segmented
      label="Slice length"
      bind:value={window_}
      options={[
        { value: 128, label: '8 ms' },
        { value: 512, label: '32 ms' },
        { value: 2048, label: '128 ms' },
      ]}
    />
    <Toggle label="Sound on" bind:checked={audible} />
    <Button onclick={record} disabled={recording}>
      {recording ? 'Listening…' : 'Record 3 seconds'}
    </Button>
  {/snippet}
</Piece>

<style>
  .stack {
    display: grid;
    gap: var(--sp-2);
    min-width: 0;
  }
  .name {
    margin: 0;
    font-size: var(--fs-0);
    color: var(--inst-ink-2);
  }
  .wave {
    display: block;
    width: calc(100% - 34px);
    margin-left: 34px;
    height: 56px;
  }
  .wave path {
    fill: none;
    stroke: var(--c-token);
    stroke-width: 0.8;
  }
</style>
