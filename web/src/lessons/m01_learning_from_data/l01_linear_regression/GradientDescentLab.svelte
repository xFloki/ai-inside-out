<!--
  The star piece of the lesson: gradient descent finding a line.

  Left: the data and the current line. Right: the loss of every possible line,
  as a map over (w, b), with a ball at the current parameters. Both pictures are
  a function of the timeline, so the scene can be played, stepped, scrubbed and
  captured. The path is recomputed live when you drag a point, drop the ball
  somewhere else or change the learning rate.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Slider,
    Toggle,
    Button,
    Readout,
    Legend,
    Timeline,
    ElementSize,
    prefersReducedMotion,
    isCapturing,
  } from '@kit';
  import { loadData } from '@core/data';
  import { clamp, easeInOut, lerp, linspace } from '@core/math';
  import { fmt, fmtAuto } from '@core/format';
  import { createRng, randn } from '@core/rng';
  import {
    clipSegment,
    contourRadii,
    curvature,
    fitClosedForm,
    fmtHuge,
    gradientDescent,
    inBox,
    mseLoss,
    risingFrom,
    stableLearningRateLimit,
    type Box,
    type Params,
    type Point,
  } from './gd';

  const LESSON = 'm01_learning_from_data/l01_linear_regression';
  const STEPS = 40;
  const SECONDS_PER_STEP = 0.2;

  interface Run {
    points: Point[];
    start: Params;
    lr: number;
    view: { w: [number, number]; b: [number, number]; x: [number, number]; y: [number, number] };
  }

  // What the page shows before the export has loaded: same ranges, no points.
  const VIEW: Run['view'] = { w: [-3, 3], b: [-3, 3], x: [-2.5, 2.5], y: [-2.5, 3.5] };

  let run = $state<Run | null>(null);
  let points = $state<Point[]>([]);
  let start = $state<Params>({ w: -2, b: 2 });
  let lr = $state(0.1);
  let showErrors = $state(true);
  let dataSeed = 0;

  const tl = new Timeline({ duration: STEPS * SECONDS_PER_STEP, steps: STEPS });
  const dataBox = new ElementSize(480, 380);
  const lossBox = new ElementSize(480, 380);

  onMount(async () => {
    const loaded = await loadData<Run>(LESSON, 'run');
    run = loaded;
    points = loaded.points.map(([x, y]) => [x, y] as Point);
    start = { ...loaded.start };
    lr = loaded.lr;
  });

  const view = $derived(run?.view ?? VIEW);
  const ready = $derived(points.length > 0);

  // ── The numbers: everything below derives from points, start, lr and the timeline ──
  const history = $derived(
    ready ? gradientDescent(points, start, lr, STEPS) : { w: [start.w], b: [start.b], loss: [0] },
  );
  const best = $derived(ready ? fitClosedForm(points) : { w: 0, b: 0 });
  const bestLoss = $derived(ready ? mseLoss(points, best.w, best.b) : 0);
  const lrLimit = $derived(ready ? stableLearningRateLimit(points) : 1);
  const bowl = $derived(ready ? curvature(points) : { lambdaMax: 2, lambdaMin: 2, angle: 0 });

  // The step in progress. On the first frame after play the timeline's time can be a few
  // milliseconds below zero, so the step is held inside 0..STEPS-1.
  const k = $derived(clamp(tl.step, 0, STEPS - 1));
  const stepsTaken = $derived(tl.atEnd ? STEPS : k);
  const at = (values: number[], i: number) => values[Math.min(i, values.length - 1)];

  // What the piece prints: the last step gradient descent has completed. These are
  // the true values, however large. Nothing here is rounded or capped for the picture.
  const w = $derived(at(history.w, stepsTaken));
  const b = $derived(at(history.b, stepsTaken));
  const loss = $derived(at(history.loss, stepsTaken));

  // What the piece draws: between two steps the ball and the line glide, so the eye
  // can follow where each step goes. Gradient descent never evaluates these in-between
  // positions, so they are drawn and never printed.
  const glide = $derived(tl.atEnd ? 1 : tl.t <= 0 ? 0 : easeInOut(tl.stepT));
  const drawW = $derived(lerp(at(history.w, k), at(history.w, k + 1), glide));
  const drawB = $derived(lerp(at(history.b, k), at(history.b, k + 1), glide));

  const diverging = $derived(lr > lrLimit);
  const rising = $derived(diverging ? risingFrom(history.loss) : null);
  // Past 1/λ_max a step jumps across the valley floor instead of approaching it from one side.
  const overshooting = $derived(!diverging && lr > 1 / bowl.lambdaMax);
  const settled = $derived(ready && loss - bestLoss < 0.001);

  // Readout text. A diverging run reaches values like 1e15: print them compactly.
  const show = (value: number) => fmtHuge(value, fmt);
  const showLoss = (value: number) => fmtHuge(value, fmtAuto);

  // ── Geometry ──
  const PAD = { top: 12, right: 12, bottom: 26, left: 30 };
  const panelHeight = (width: number) => clamp(Math.round(width * 0.8), 230, 380);
  const dataH = $derived(panelHeight(dataBox.width));
  const lossH = $derived(panelHeight(lossBox.width));

  const scale =
    (domain: [number, number], lo: number, hi: number) =>
    (value: number): number =>
      lo + ((value - domain[0]) / (domain[1] - domain[0])) * (hi - lo);
  const unscale =
    (domain: [number, number], lo: number, hi: number) =>
    (px: number): number =>
      domain[0] + ((px - lo) / (hi - lo)) * (domain[1] - domain[0]);

  const sx = $derived(scale(view.x, PAD.left, dataBox.width - PAD.right));
  const sy = $derived(scale(view.y, dataH - PAD.bottom, PAD.top));
  const sw = $derived(scale(view.w, PAD.left, lossBox.width - PAD.right));
  const sb = $derived(scale(view.b, lossH - PAD.bottom, PAD.top));
  const px = (value: number) => clamp(value, -4000, 4000).toFixed(1);

  // The line of the model, cut to the plot in data units: at w = −1e15 its ends
  // are far beyond anything a renderer can place.
  const dataView = $derived<Box>({ x: view.x, y: view.y });
  const modelLine = $derived(
    clipSegment(
      [view.x[0], drawW * view.x[0] + drawB],
      [view.x[1], drawW * view.x[1] + drawB],
      dataView,
    ),
  );

  const ticks = (domain: [number, number]) =>
    [-2, 0, 2].filter((t) => t > domain[0] && t < domain[1]);

  // Contours: every line on one of these rings has the same loss. For this loss
  // they are exact ellipses around the best line (see contourRadii in gd.ts).
  const LEVELS = [0.03, 0.12, 0.35, 0.8, 1.6, 2.8, 4.5, 7, 10, 14, 19, 26];
  const ring = linspace(0, 2 * Math.PI, 73);
  const contours = $derived(
    ready
      ? LEVELS.map((excess) => {
          const { steep, shallow } = contourRadii(points, excess);
          const cos = Math.cos(bowl.angle);
          const sin = Math.sin(bowl.angle);
          const d = ring
            .map((a, i) => {
              const u = steep * Math.cos(a);
              const v = shallow * Math.sin(a);
              const cw = best.w + u * cos - v * sin;
              const cb = best.b + u * sin + v * cos;
              return `${i ? 'L' : 'M'}${px(sw(cw))},${px(sb(cb))}`;
            })
            .join('');
          return { excess, d: `${d}Z` };
        }).reverse()
      : [],
  );

  // ── The path on the loss map ──
  type Spot = [w: number, b: number];
  const map = $derived<Box>({ x: view.w, y: view.b });
  const spot = (i: number): Spot => [at(history.w, i), at(history.b, i)];
  const here = $derived<Spot>([drawW, drawB]);
  const xy = ([pw, pb]: readonly [number, number]) => `${px(sw(pw))},${px(sb(pb))}`;

  /** The steps completed so far that landed on the map. */
  const visited = $derived.by(() => {
    const spots: Spot[] = [];
    for (let i = 0; i <= k; i++) if (inBox(spot(i), map)) spots.push(spot(i));
    return spots;
  });

  // A hop is drawn when at least one of its ends is on the map, and it is cut at
  // the map's edge. Once a run has left for good, its hops between two far-away
  // points are left out: the path ends where the ball left.
  const hopShown = (i: number) => inBox(spot(i), map) || inBox(spot(i + 1), map);
  const trailPath = $derived.by(() => {
    let d = '';
    for (let i = 0; i <= k; i++) {
      if (!hopShown(i)) continue;
      const piece = clipSegment(spot(i), i === k ? here : spot(i + 1), map);
      if (piece) d += `M${xy(piece[0])}L${xy(piece[1])}`;
    }
    return d;
  });

  // The ball, or, when it is off the map, a marker on the edge it left through.
  const ballOnMap = $derived(hopShown(k) && inBox(here, map));
  const exit = $derived.by((): { x: number; y: number; turn: number } | null => {
    if (!ready || ballOnMap) return null;
    let edge: readonly [number, number] | null = null;
    if (hopShown(k)) {
      // Where the hop in progress leaves the map, or where it is about to come in.
      edge =
        clipSegment(spot(k), here, map)?.[1] ?? clipSegment(spot(k), spot(k + 1), map)?.[0] ?? null;
    }
    if (!edge) {
      // Both ends of the hop are off the map: point from the lowest loss toward the nearer one.
      const center: Spot = inBox([best.w, best.b], map)
        ? [best.w, best.b]
        : [(view.w[0] + view.w[1]) / 2, (view.b[0] + view.b[1]) / 2];
      edge = clipSegment(center, spot(glide < 0.5 ? k : k + 1), map)?.[1] ?? null;
    }
    if (!edge) return null;
    const turn =
      edge[0] >= view.w[1] ? 0 : edge[0] <= view.w[0] ? 180 : edge[1] >= view.b[1] ? -90 : 90;
    return { x: sw(edge[0]), y: sb(edge[1]), turn };
  });
  // The words beside the marker: inside the map, clear of the marker and of the map's edges.
  // The path reaches the marker from the side of the lowest loss, so the words go on the other side.
  const exitLabel = $derived.by(() => {
    if (!exit) return null;
    const left = PAD.left + 6;
    const right = lossBox.width - PAD.right - 6;
    const top = PAD.top;
    const bottom = lossH - PAD.bottom;
    const sideways = exit.turn === 0 || exit.turn === 180;
    const above = sb(best.b) > exit.y ? exit.y - 14 > top + 34 : exit.y + 24 > bottom - 30;
    return {
      x: sideways ? (exit.turn === 0 ? right : left) : clamp(exit.x, left + 36, right - 36),
      y: sideways
        ? above
          ? exit.y - 14
          : exit.y + 24
        : exit.turn === -90
          ? top + 32
          : bottom - 22,
      anchor: sideways ? (exit.turn === 0 ? 'end' : 'start') : 'middle',
    };
  });
  // "lowest loss" sits under its cross: the path closes in on the cross from the sides.
  const bestLabel = $derived.by(() => {
    const x = clamp(sw(best.w), PAD.left + 42, lossBox.width - PAD.right - 42);
    const y = sb(best.b);
    return { x, y: y + 26 > lossH - PAD.bottom - 22 ? y - 16 : y + 26 };
  });

  // ── Interaction ──
  function restart() {
    tl.seek(0);
    if (!prefersReducedMotion() && !isCapturing()) tl.play();
  }

  function localPoint(event: PointerEvent, element: Element): [number, number] {
    const rect = element.getBoundingClientRect();
    return [event.clientX - rect.left, event.clientY - rect.top];
  }

  let dragging = $state<number | null>(null);
  let focused = $state(0);
  let dataSvg: SVGSVGElement | undefined = $state();
  let lossSvg: SVGSVGElement | undefined = $state();

  function movePoint(index: number, x: number, y: number) {
    points[index] = [
      clamp(x, view.x[0] + 0.1, view.x[1] - 0.1),
      clamp(y, view.y[0] + 0.1, view.y[1] - 0.1),
    ];
  }

  function onPointDown(event: PointerEvent, index: number) {
    dragging = index;
    focused = index;
    (event.currentTarget as Element).setPointerCapture(event.pointerId);
    event.preventDefault();
  }

  function onPointMove(event: PointerEvent) {
    if (dragging === null || !dataSvg) return;
    const [mx, my] = localPoint(event, dataSvg);
    const ux = unscale(view.x, PAD.left, dataBox.width - PAD.right);
    const uy = unscale(view.y, dataH - PAD.bottom, PAD.top);
    movePoint(dragging, ux(mx), uy(my));
  }

  function onPointKey(event: KeyboardEvent, index: number) {
    const step = event.shiftKey ? 0.5 : 0.1;
    const [x, y] = points[index];
    const moves: Record<string, [number, number]> = {
      ArrowLeft: [-step, 0],
      ArrowRight: [step, 0],
      ArrowUp: [0, step],
      ArrowDown: [0, -step],
    };
    if (event.key in moves) {
      movePoint(index, x + moves[event.key][0], y + moves[event.key][1]);
    } else if (event.key === 'PageDown' || event.key === ']') {
      focusPoint((index + 1) % points.length);
    } else if (event.key === 'PageUp' || event.key === '[') {
      focusPoint((index - 1 + points.length) % points.length);
    } else {
      return;
    }
    event.preventDefault();
    event.stopPropagation();
  }

  function focusPoint(index: number) {
    focused = index;
    dataSvg?.querySelector<SVGElement>(`[data-point="${index}"]`)?.focus();
  }

  let dropping = $state(false);

  function dropBall(event: PointerEvent) {
    if (!lossSvg) return;
    const [mx, my] = localPoint(event, lossSvg);
    const uw = unscale(view.w, PAD.left, lossBox.width - PAD.right);
    const ub = unscale(view.b, lossH - PAD.bottom, PAD.top);
    start = {
      w: clamp(uw(mx), view.w[0] + 0.1, view.w[1] - 0.1),
      b: clamp(ub(my), view.b[0] + 0.1, view.b[1] - 0.1),
    };
    tl.pause();
    tl.seek(0);
  }

  function onSurfaceDown(event: PointerEvent) {
    dropping = true;
    (event.currentTarget as Element).setPointerCapture(event.pointerId);
    dropBall(event);
  }

  function onSurfaceUp() {
    if (!dropping) return;
    dropping = false;
    restart();
  }

  function onBallKey(event: KeyboardEvent) {
    const step = event.shiftKey ? 0.5 : 0.1;
    const moves: Record<string, [number, number]> = {
      ArrowLeft: [-step, 0],
      ArrowRight: [step, 0],
      ArrowUp: [0, step],
      ArrowDown: [0, -step],
    };
    if (event.key in moves) {
      start = {
        w: clamp(start.w + moves[event.key][0], view.w[0] + 0.1, view.w[1] - 0.1),
        b: clamp(start.b + moves[event.key][1], view.b[0] + 0.1, view.b[1] - 0.1),
      };
      tl.pause();
      tl.seek(0);
    } else if (event.key === 'Enter') {
      restart();
    } else {
      return;
    }
    event.preventDefault();
    event.stopPropagation();
  }

  /** A fresh, seeded set of 20 points around a new line, drawn the way the lesson's data.py does. */
  function newData() {
    dataSeed += 1;
    const rng = createRng(1000 + dataSeed);
    const trueW = -1.5 + 3 * rng();
    const trueB = -1 + 2 * rng();
    points = Array.from({ length: 20 }, () => {
      const x = -2 + 4 * rng();
      const y = trueW * x + trueB + 0.4 * randn(rng);
      return [x, clamp(y, view.y[0] + 0.1, view.y[1] - 0.1)] as Point;
    });
    restart();
  }

  function reset() {
    if (!run) return;
    points = run.points.map(([x, y]) => [x, y] as Point);
    start = { ...run.start };
    lr = run.lr;
    showErrors = true;
    tl.reset();
  }
</script>

<Piece
  id="gradient-descent"
  title="Gradient descent finds the line"
  data="real"
  prompt="Press play and watch the line settle. Then raise the learning rate past 0.6 and watch what the ball does."
  source="lessons/m01_learning_from_data/l01_linear_regression/gradient_descent.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready} autoplay speeds>
    {#snippet children()}
      <div class="panels">
        <!-- ── The data and the line ── -->
        <section class="panel" aria-label="The data and the current line">
          <header>
            <h4>The data and the line</h4>
            <p class="eq">ŷ = <b>{show(w)}</b>·x {b < 0 ? '−' : '+'} <b>{show(Math.abs(b))}</b></p>
          </header>
          <div use:dataBox.observe>
            <svg
              bind:this={dataSvg}
              width={dataBox.width}
              height={dataH}
              role="group"
              aria-label={`Scatter plot of ${points.length} data points with the model's line. Points can be dragged.`}
              onpointermove={onPointMove}
              onpointerup={() => (dragging = null)}
              onpointercancel={() => (dragging = null)}
            >
              <defs>
                <clipPath id="gd-data-clip">
                  <rect
                    x={PAD.left}
                    y={PAD.top}
                    width={Math.max(0, dataBox.width - PAD.left - PAD.right)}
                    height={Math.max(0, dataH - PAD.top - PAD.bottom)}
                  />
                </clipPath>
              </defs>
              {#each ticks(view.x) as t (t)}
                <line
                  class="grid"
                  x1={sx(t)}
                  x2={sx(t)}
                  y1={PAD.top}
                  y2={dataH - PAD.bottom}
                  class:is-zero={t === 0}
                />
                <text class="tick" x={sx(t)} y={dataH - 8} text-anchor="middle">{t}</text>
              {/each}
              {#each ticks(view.y) as t (t)}
                <line
                  class="grid"
                  x1={PAD.left}
                  x2={dataBox.width - PAD.right}
                  y1={sy(t)}
                  y2={sy(t)}
                  class:is-zero={t === 0}
                />
                <text class="tick" x={PAD.left - 8} y={sy(t) + 4} text-anchor="end">{t}</text>
              {/each}
              <text class="axis" x={dataBox.width - PAD.right} y={dataH - 8} text-anchor="end">
                x
              </text>
              <text class="axis" x={PAD.left - 8} y={PAD.top + 10} text-anchor="end">y</text>

              <g clip-path="url(#gd-data-clip)">
                {#if showErrors}
                  {#each points as [x, y], i (i)}
                    <line
                      class="error"
                      x1={sx(x)}
                      x2={sx(x)}
                      y1={sy(y)}
                      y2={px(sy(drawW * x + drawB))}
                    />
                  {/each}
                {/if}
                {#if modelLine}
                  <line
                    class="model"
                    x1={sx(modelLine[0][0])}
                    x2={sx(modelLine[1][0])}
                    y1={sy(modelLine[0][1])}
                    y2={sy(modelLine[1][1])}
                  />
                {/if}
              </g>
              {#each points as [x, y], i (i)}
                <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
                <g
                  class="point"
                  class:is-dragging={dragging === i}
                  data-point={i}
                  role="img"
                  aria-label={`Point ${i + 1} of ${points.length} at x ${fmt(x, 1)}, y ${fmt(y, 1)}. Arrow keys move it, bracket keys pick another point.`}
                  tabindex={i === focused ? 0 : -1}
                  onpointerdown={(event) => onPointDown(event, i)}
                  onkeydown={(event) => onPointKey(event, i)}
                >
                  <circle class="hit" cx={sx(x)} cy={sy(y)} r="14" />
                  <circle class="dot" cx={sx(x)} cy={sy(y)} r="5" />
                </g>
              {/each}
            </svg>
          </div>
        </section>

        <!-- ── The loss of every possible line ── -->
        <section class="panel" aria-label="The loss for every possible line">
          <header>
            <h4>The loss of every possible line</h4>
            <p class="eq">loss = <b>{showLoss(loss)}</b></p>
          </header>
          <div use:lossBox.observe>
            <svg
              bind:this={lossSvg}
              width={lossBox.width}
              height={lossH}
              role="group"
              aria-label="Map of the loss over slope w and height b, with the path gradient descent has taken. Click to drop the ball somewhere else."
            >
              <defs>
                <clipPath id="gd-loss-clip">
                  <rect
                    x={PAD.left}
                    y={PAD.top}
                    width={Math.max(0, lossBox.width - PAD.left - PAD.right)}
                    height={Math.max(0, lossH - PAD.top - PAD.bottom)}
                    rx="3"
                  />
                </clipPath>
              </defs>
              <g clip-path="url(#gd-loss-clip)">
                <rect class="far" x="0" y="0" width={lossBox.width} height={lossH} />
                {#each contours as contour (contour.excess)}
                  <path class="contour" d={contour.d} />
                {/each}
                <!-- svelte-ignore a11y_no_static_element_interactions -->
                <rect
                  class="surface"
                  x="0"
                  y="0"
                  width={lossBox.width}
                  height={lossH}
                  onpointerdown={onSurfaceDown}
                  onpointermove={(event) => dropping && dropBall(event)}
                  onpointerup={onSurfaceUp}
                  onpointercancel={onSurfaceUp}
                />
                {#if ready}
                  <g class="best" transform={`translate(${px(sw(best.w))},${px(sb(best.b))})`}>
                    <path d="M-5,0H5M0,-5V5" />
                  </g>
                  <path class="trail" d={trailPath} />
                  {#each visited as [tw, tb], i (i)}
                    <circle class="visited" cx={px(sw(tw))} cy={px(sb(tb))} r="2.5" />
                  {/each}
                {/if}
              </g>
              {#each ticks(view.w) as t (t)}
                <text class="tick" x={sw(t)} y={lossH - 8} text-anchor="middle">{t}</text>
              {/each}
              {#each ticks(view.b) as t (t)}
                <text class="tick" x={PAD.left - 8} y={sb(t) + 4} text-anchor="end">{t}</text>
              {/each}
              <text
                class="axis"
                x={lossBox.width - PAD.right - 6}
                y={lossH - PAD.bottom - 8}
                text-anchor="end"
              >
                w, the slope
              </text>
              <text class="axis" x={PAD.left + 6} y={PAD.top + 14}>b, the height</text>
              {#if ready}
                <text
                  class="best-label"
                  x={px(bestLabel.x)}
                  y={px(bestLabel.y)}
                  text-anchor="middle"
                >
                  lowest loss
                </text>
                <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
                <g
                  class="ball"
                  role="img"
                  aria-label={`The current line: w ${show(w)}, b ${show(b)}${exit ? ', off the map' : ''}. Arrow keys move the starting point, Enter restarts.`}
                  tabindex="0"
                  onkeydown={onBallKey}
                  clip-path="url(#gd-loss-clip)"
                >
                  {#if exit}
                    <path
                      class="exit"
                      d="M-11,-6.5L0,0L-11,6.5Z"
                      transform={`translate(${px(exit.x)},${px(exit.y)}) rotate(${exit.turn})`}
                    />
                  {:else}
                    <circle cx={px(sw(drawW))} cy={px(sb(drawB))} r="7.5" />
                  {/if}
                </g>
                {#if exitLabel}
                  <text
                    class="best-label"
                    x={px(exitLabel.x)}
                    y={px(exitLabel.y)}
                    text-anchor={exitLabel.anchor}
                  >
                    off the map
                  </text>
                {/if}
              {/if}
            </svg>
          </div>
        </section>
      </div>
    {/snippet}

    {#snippet caption()}
      {#if !ready}
        Loading the data…
      {:else if diverging}
        A learning rate of {fmt(lr)} is above this data's limit of {fmt(lrLimit)}.
        {#if rising === null}
          Each jump across the valley is a little wider than the last, so the loss will grow without
          end.
        {:else if rising === 1}
          Every step jumps across the valley and lands higher than the last, so the loss grows
          without end.
        {:else}
          The ball jumps across the valley, and from step {rising} on every step lands higher than the
          last: the loss grows without end.
        {/if}
      {:else if stepsTaken === 0}
        The ball starts at w = {fmt(start.w)}, b = {fmt(start.b)}: a line that misses most of the
        points. Each step will move it downhill on the loss map.
      {:else if settled}
        After {stepsTaken} steps the loss is within 0.001 of the lowest possible, {fmt(
          bestLoss,
          3,
        )}. Nobody told the program where that point was.
      {:else if overshooting}
        Step {stepsTaken}. This learning rate is large enough that each step lands on the other side
        of the valley, a little lower each time.
      {:else}
        Step {stepsTaken}. The gradient says which way is uphill, the ball moves the other way, and
        the line through the data follows.
      {/if}
    {/snippet}

    {#snippet position()}
      step {stepsTaken}/{STEPS}
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="w" hint="slope" value={show(w)} kind="param" />
    <Readout label="b" hint="height" value={show(b)} kind="param" />
    <Readout label="loss" value={showLoss(loss)} kind="grad" />
    <Readout label="lowest possible" value={fmtAuto(bestLoss)} />
    <Legend
      items={[
        { kind: 'token', label: 'data', mark: 'dot' },
        { kind: 'prob', label: 'prediction', mark: 'line' },
        { kind: 'grad', label: 'error and loss', mark: 'line' },
        { kind: 'param', label: 'parameters', mark: 'dot' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Learning rate"
      bind:value={lr}
      min={0.01}
      max={1}
      log
      format={(value) => fmt(value, value < 0.1 ? 3 : 2)}
      width="16rem"
      oninput={restart}
    />
    <Toggle label="Show errors" bind:checked={showErrors} />
    <Button variant="quiet" onclick={newData}>New data</Button>
  {/snippet}
</Piece>

<style>
  .panels {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 17.5rem), 1fr));
    gap: var(--sp-4) var(--sp-5);
  }
  .panel {
    min-width: 0;
  }
  header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: baseline;
    gap: 0 var(--sp-3);
    margin-bottom: var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  h4 {
    margin: 0;
    font: inherit;
    letter-spacing: 0;
    color: var(--text-2);
    font-variation-settings: normal;
  }
  .eq {
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .eq b {
    color: var(--text);
    font-weight: 600;
  }
  svg {
    display: block;
    touch-action: none;
    user-select: none;
  }
  .grid {
    stroke: var(--grid);
  }
  .grid.is-zero {
    stroke: var(--grid-strong);
  }
  .tick,
  .axis,
  .best-label {
    font-family: var(--font-mono);
    font-size: 11px;
    fill: var(--text-3);
  }
  .axis {
    fill: var(--text-2);
  }
  .best-label {
    fill: var(--text);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 3px;
    pointer-events: none;
  }

  .error {
    stroke: var(--c-grad);
    stroke-width: 1.5;
  }
  .model {
    stroke: var(--c-prob);
    stroke-width: 2.5;
    stroke-linecap: round;
  }
  .point {
    cursor: grab;
    outline: none;
  }
  .point.is-dragging {
    cursor: grabbing;
  }
  .hit {
    fill: none;
    pointer-events: all;
  }
  .dot {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .point:hover .dot,
  .point.is-dragging .dot {
    stroke: var(--text);
  }
  .point:focus-visible .dot {
    stroke: var(--text);
    stroke-width: 2.5;
  }

  /* High loss is tinted; each ring closer to the best line clears some of the tint away. */
  .far {
    fill: color-mix(in oklab, var(--c-grad) 46%, var(--surface));
  }
  .contour {
    fill: var(--surface);
    fill-opacity: 0.24;
    stroke: var(--c-grad);
    stroke-opacity: 0.35;
    stroke-width: 1;
  }
  .surface {
    fill: none;
    pointer-events: all;
    cursor: crosshair;
  }
  .best path {
    stroke: var(--text);
    stroke-width: 1.5;
    stroke-linecap: round;
  }
  .trail {
    fill: none;
    stroke: var(--c-param);
    stroke-width: 2;
    stroke-linecap: round;
    pointer-events: none;
  }
  .visited {
    fill: var(--c-param);
    stroke: var(--surface);
    stroke-width: 1;
    pointer-events: none;
  }
  .ball {
    outline: none;
    pointer-events: none;
  }
  .ball circle,
  .ball .exit {
    fill: var(--c-param);
    stroke: var(--text);
    stroke-width: 2;
    stroke-linejoin: round;
  }
  .ball:focus-visible circle,
  .ball:focus-visible .exit {
    stroke-width: 4;
  }
</style>
