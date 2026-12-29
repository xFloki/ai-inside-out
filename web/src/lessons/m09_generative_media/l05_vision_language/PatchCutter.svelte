<!--
  A photo is cut into patches, the patches line up, and each one becomes a token. The learner
  changes the patch size and sees the sequence get longer.

  The photos come from photos.json, written by the lesson's export. Cutting happens here.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Scene, Segmented, Step, Timeline, phase } from '@kit';
  import { kindColor, onThemeChange, readToken } from '@kit';
  import { loadData } from '@core/data';
  import { easeInOut, lerp } from '@core/math';
  import PhotoPicker from './PhotoPicker.svelte';
  import { chipSize } from './clip';
  import { LESSON, type Photos } from './data';

  const PIXELS = 224;
  const GAP = 3;
  const LINE_AREA = 116;
  const STEPS = ['A photo', 'Cut it', 'Line up', 'Embed'];

  const tl = new Timeline({ duration: 8, steps: STEPS });
  let photos = $state<Photos | null>(null);
  let name = $state('cat');
  let patch = $state(32);
  let width = $state(0);
  let canvas = $state<HTMLCanvasElement | null>(null);
  let picture = $state<HTMLImageElement | null>(null);
  let themeTick = $state(0);

  onMount(() => {
    void loadData<Photos>(LESSON, 'photos').then((d) => (photos = d));
    return onThemeChange(() => themeTick++);
  });

  const plain = $derived(photos?.images.filter((p) => p.sticker === '') ?? []);
  const src = $derived(plain.find((p) => p.name === name)?.src ?? '');
  $effect(() => {
    if (!src) return;
    const image = new Image();
    image.onload = () => (picture = image);
    image.src = src;
  });

  const side = $derived(PIXELS / patch);
  const count = $derived(side * side);
  const photoSize = $derived(Math.min(width - 24, 264));
  const height = $derived(photoSize + 40 + LINE_AREA);

  $effect(() => {
    void themeTick;
    if (!canvas || !picture || width === 0) return;
    draw(canvas, picture, tl.t / 2);
  });

  /** The whole picture as a function of `t`: 0..1 photo, 1..2 cut, 2..3 line up, 3..4 embed. */
  function draw(el: HTMLCanvasElement, image: HTMLImageElement, t: number) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    el.width = Math.round(width * dpr);
    el.height = Math.round(height * dpr);
    const ctx = el.getContext('2d')!;
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, width, height);
    const cyan = kindColor(el, 'vector');
    const ink = readToken(el, '--inst-ink');
    const surface = readToken(el, '--surface');

    const cut = easeInOut(phase(t, 1, 1.8));
    const embed = phase(t, 3.1, 3.8);
    const gap = cut * Math.min(8, 40 / side);
    const cell = (photoSize - gap * (side - 1)) / side;
    const left = (width - photoSize) / 2;
    const chip = chipSize(count + 1, width, LINE_AREA, GAP);
    const perLine = Math.floor((width + GAP) / (chip + GAP));
    const lineWidth = Math.min(count + 1, perLine) * (chip + GAP) - GAP;
    const slot = (i: number) => ({
      x: (width - lineWidth) / 2 + (i % perLine) * (chip + GAP),
      y: photoSize + 40 + Math.floor(i / perLine) * (chip + GAP),
    });

    // What stays behind: a faint copy, so the eye keeps the place each patch came from.
    if (t > 2) {
      ctx.globalAlpha = 0.28;
      for (let i = 0; i < count; i++) patchAt(i, i % side, Math.floor(i / side));
      ctx.globalAlpha = 1;
    }
    for (let i = count - 1; i >= 0; i--) {
      const go = easeInOut(phase(t, 2 + (0.5 * i) / count, 2.4 + (0.5 * i) / count));
      const col = i % side;
      const line = Math.floor(i / side);
      const to = slot(i + 1);
      const x = lerp(left + col * (cell + gap), to.x, go);
      const y = lerp(line * (cell + gap), to.y, go);
      const size = lerp(cell, chip, go);
      ctx.drawImage(image, col * patch, line * patch, patch, patch, x, y, size, size);
      if (go === 1 && embed > 0) token(x, y, size, String(i + 1), embed);
    }
    if (embed > 0) {
      const { x, y } = slot(0);
      token(x, y, chip, '★', embed);
    }

    function patchAt(_i: number, col: number, line: number) {
      const x = left + col * (cell + gap);
      const y = line * (cell + gap);
      ctx.drawImage(image, col * patch, line * patch, patch, patch, x, y, cell, cell);
    }

    function token(x: number, y: number, size: number, text: string, alpha: number) {
      ctx.globalAlpha = alpha;
      ctx.fillStyle = surface;
      ctx.fillRect(x, y, size, size);
      ctx.globalAlpha = alpha * 0.3;
      ctx.fillStyle = cyan;
      ctx.fillRect(x, y, size, size);
      ctx.globalAlpha = alpha;
      ctx.strokeStyle = cyan;
      ctx.lineWidth = 1;
      ctx.strokeRect(x + 0.5, y + 0.5, size - 1, size - 1);
      ctx.font = `${text.length > 2 ? 11 : 12}px ${readToken(el, '--font-mono')}`;
      // Past 99 tokens the numbers no longer fit side by side, so only every tenth is written.
      const crowded = text !== '★' && Number(text) % 10 !== 0 && size < 28;
      if (size >= 20 && !crowded) {
        ctx.fillStyle = ink;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(text, x + size / 2, y + size / 2 + 1);
      }
      ctx.globalAlpha = 1;
    }
  }
</script>

<Piece
  id="patch-cutter"
  title="A photo becomes a sentence of patches"
  data="real"
  prompt="Press play, then make the patches smaller and watch the line of tokens grow."
  source="lessons/m09_generative_media/l05_vision_language/patches.py"
  onreset={() => {
    name = 'cat';
    patch = 32;
    tl.reset();
  }}
>
  <Scene timeline={tl} ready={picture !== null} autoplay>
    <div class="stage" bind:clientWidth={width} style:height="{Math.max(height, 200)}px">
      <canvas
        bind:this={canvas}
        style:width="{width}px"
        style:height="{height}px"
        role="img"
        aria-label="The {name} photo cut into {count} patches of {patch} by {patch} pixels, which line up and turn into {count +
          1} tokens"
      ></canvas>
    </div>
    {#snippet caption()}
      <Step at={0}>
        224 × 224 pixels. A transformer cannot read this: it reads a list of vectors.
      </Step>
      <Step at={1}>Cut the photo into squares of {patch} × {patch} pixels.</Step>
      <Step at={2}>Put them in reading order: left to right, top to bottom.</Step>
      <Step at={3}>
        Turn each patch into one vector. The extra token ★ belongs to no patch: it collects a
        summary of the whole photo.
      </Step>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="patches" value="{side} × {side} = {count}" kind="token" large />
    <Readout
      label="numbers in one patch"
      value="{patch} × {patch} × 3 = {patch * patch * 3}"
      kind="token"
    />
    <Readout label="tokens" value={String(count + 1)} kind="vector" hint="with ★" />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Patch size in pixels"
      bind:value={patch}
      options={[
        { value: 112, label: '112' },
        { value: 56, label: '56' },
        { value: 32, label: '32' },
        { value: 16, label: '16' },
      ]}
    />
    {#if photos}
      <PhotoPicker names={photos.names} srcs={plain.map((p) => p.src)} bind:value={name} />
    {/if}
  {/snippet}
</Piece>

<style>
  .stage {
    width: 100%;
    min-width: 0;
  }
  canvas {
    display: block;
  }
</style>
