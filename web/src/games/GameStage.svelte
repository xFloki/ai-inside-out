<!--
  GameStage: the canvas of a 3D game. It loads the world when the page is ready, keeps its size and
  its colors right, asks for pictures, and cleans up. A game gives it a world and one of two ways
  to draw.

  `frame`, for a game that runs by itself: once per animation frame, while it is on screen.

    <GameStage load={() => import('./world').then((m) => m.Meadow)} {frame} bind:world label="…"
               ratio={[0.62, 0.95]} limits={[300, 460]}>
      ...names, bubbles and buttons, placed over the canvas...
    </GameStage>

  `draw`, for a picture that is a function of its props, such as a scene on a Timeline: once at the
  start and then when something it reads changes, or the size, or the theme. No clock.

  Without WebGL, or if the world fails, `flat` is true and the canvas is hidden. Both functions are
  called all the same, with `world` null: the rules go on, and the game shows what it can.
-->
<script lang="ts" generics="W extends World">
  import { onMount, type Snippet } from 'svelte';
  import type { HTMLAttributes } from 'svelte/elements';
  import { ElementSize, onThemeChange } from '@kit';
  import { readPalette } from './palette';
  import { hasWebGL, stageHeight, startLoop } from './stage';
  import type { World } from './world';

  /** Any other attribute goes to the element around the canvas: a class, pointer events. */
  interface Props extends HTMLAttributes<HTMLDivElement> {
    /** The class of the world, imported only when needed. */
    load: () => Promise<new (canvas: HTMLCanvasElement) => W>;
    /** What the picture shows, for screen readers. */
    label: string;
    /** Height for each pixel of width, on a wide screen and on a phone. */
    ratio: readonly [number, number];
    /** The least and the most height, in pixels. */
    limits: readonly [number, number];
    /** Seconds since the last frame, at most a tenth, and the time of the page in seconds. */
    frame?: (dt: number, t: number) => void;
    draw?: () => void;
    /** Keep calling `frame` out of sight: a game is running. */
    always?: boolean;
    world?: W | null;
    /** The size of the canvas in CSS pixels. */
    width?: number;
    height?: number;
    /** There is no 3D picture here. */
    flat?: boolean;
    /** The world is there, or it is known that there is none. */
    ready?: boolean;
    /** The canvas is on screen. */
    seen?: boolean;
    children?: Snippet;
  }
  let {
    load,
    label,
    ratio,
    limits,
    frame,
    draw,
    always = false,
    world = $bindable(null),
    width = $bindable(640),
    height = $bindable(400),
    flat = $bindable(false),
    ready = $bindable(false),
    seen = $bindable(true),
    children,
    ...rest
  }: Props = $props();

  const box = new ElementSize(640, 400);
  // Derived, so that the page the server sends already has the right height.
  const tall = $derived(stageHeight(box.width, ratio, limits));
  let canvas: HTMLCanvasElement;
  let theme = $state(0);

  // The order matters: first the size, then the picture.
  $effect(() => {
    width = box.width;
    height = tall;
  });
  $effect(() => {
    world?.resize(width, height, window.devicePixelRatio || 1);
  });
  $effect(() => {
    void [theme, width, height];
    if (ready) draw?.();
  });

  onMount(() => {
    let gone = false;
    let stopLoop = () => {};
    const stopTheme = onThemeChange(() => {
      world?.setPalette(readPalette(canvas));
      theme += 1;
    });
    const eye = new IntersectionObserver(([entry]) => (seen = entry.isIntersecting));
    eye.observe(canvas);
    void (async () => {
      let made: W | null = null;
      try {
        // Without WebGL there is no reason to download three.
        const Made = hasWebGL() ? await load() : null;
        if (gone) return;
        made = Made && new Made(canvas);
        made?.open(readPalette(canvas));
      } catch (error) {
        console.warn('No 3D world:', error);
        made?.dispose();
        made = null;
      }
      if (gone) return;
      world = made;
      flat = !made;
      ready = true;
      if (frame) stopLoop = startLoop(() => seen || always, frame);
    })();
    return () => {
      gone = true;
      stopLoop();
      eye.disconnect();
      stopTheme();
      world?.dispose();
    };
  });
</script>

<div {...rest} class={['stage', rest.class]} style:height="{tall}px" use:box.observe>
  <canvas bind:this={canvas} class:is-hidden={flat} role="img" aria-label={label}></canvas>
  {@render children?.()}
</div>

<style>
  .stage {
    position: relative;
    overflow: hidden;
  }
  canvas {
    display: block;
    width: 100%;
    height: 100%;
  }
  .is-hidden {
    visibility: hidden;
  }
</style>
