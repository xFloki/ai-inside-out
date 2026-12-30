<!--
  A 2×2 matrix shown as what it does to the whole plane. The scene walks through the
  presets exported by Python (each step folds the plane back to the identity and then
  applies the next matrix). The two column handles and the input vector can be dragged.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    ElementSize,
    Piece,
    Readout,
    Scene,
    Segmented,
    Timeline,
    kindMix,
    kindVar,
    phase,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { easeInOut } from '@core/math';
  import Arrow from '../_shared/Arrow.svelte';
  import DragHandle from '../_shared/DragHandle.svelte';
  import PlaneGrid from '../_shared/PlaneGrid.svelte';
  import {
    IDENTITY,
    apply,
    blendFromIdentity,
    columnOf,
    determinant,
    fromColumns,
    type Mat2,
    type Vec2,
  } from '../_shared/linalg';
  import { num, planeScale, vecLabel } from '../_shared/plane';

  const LESSON = 'm00_start_here/l04_math_in_depth';
  const RANGE = 4;
  const REACH = 9; // how far the transformed grid lines extend, in units
  const NAMES = ['Identity', 'Scale', 'Rotate', 'Shear', 'Flip', 'Squash'] as const;
  type Name = (typeof NAMES)[number];

  interface Preset {
    id: string;
    matrix: Mat2;
    determinant: number;
    description: string;
  }
  interface Playground {
    probe: Vec2;
    presets: Preset[];
  }

  let presets = $state<Preset[]>([]);
  let ready = $state(false);
  let probe = $state<Vec2>([1, 2]);
  /** A matrix the learner made by dragging. It applies until the timeline moves again. */
  let custom = $state<{ m: Mat2; t: number } | null>(null);

  // One step per preset after the identity: fold back, then apply the next matrix.
  const tl = new Timeline({ duration: 12, steps: NAMES.length - 1 });
  const uid = $props.id();

  onMount(async () => {
    const data = await loadData<Playground>(LESSON, 'playground');
    presets = data.presets;
    probe = data.probe;
    ready = true;
  });

  const box = new ElementSize(440, 440);
  const size = $derived(Math.max(240, Math.min(box.width, 460)));
  const scale = $derived(planeScale(size, RANGE));

  const matrixOf = (index: number): Mat2 => presets[index]?.matrix ?? IDENTITY;
  $effect(() => {
    if (custom && custom.t !== tl.t) custom = null;
  });
  const live = $derived(custom && custom.t === tl.t ? custom.m : null);

  const shown = $derived.by((): Mat2 => {
    if (live) return live;
    const from = matrixOf(tl.step);
    const to = matrixOf(tl.step + 1);
    if (tl.step === 0) return blendFromIdentity(to, easeInOut(phase(tl.stepT, 0.06, 0.6)));
    if (tl.stepT <= 0.24) return blendFromIdentity(from, 1 - easeInOut(phase(tl.stepT, 0, 0.22)));
    return blendFromIdentity(to, easeInOut(phase(tl.stepT, 0.26, 0.62)));
  });

  // Which preset the picture is showing (or heading to), for the keys and the description.
  const boundary = $derived(Math.round(tl.t / tl.stepDuration));
  const atRest = $derived(Math.abs(tl.t / tl.stepDuration - boundary) < 1e-6);
  // In the first quarter of a step the previous matrix is being undone.
  const folding = $derived(!atRest && tl.step > 0 && tl.stepT <= 0.25);
  // The last third of a step holds still, so the description can be read next to the result.
  const arrived = $derived(atRest || (!folding && tl.stepT >= 0.62));
  const presetIndex = $derived(atRest ? boundary : folding ? tl.step : tl.step + 1);
  const selected = $derived<Name | 'Custom'>(live ? 'Custom' : NAMES[presetIndex]);
  const description = $derived(
    live
      ? 'Your own matrix. Its two columns are the two arrows you can drag.'
      : folding
        ? 'Undoing it: every point slides back to where it started.'
        : arrived
          ? (presets[presetIndex]?.description ?? '')
          : `Applying ${NAMES[presetIndex]}: watch the two blue arrows.`,
  );

  const det = $derived(determinant(shown));
  const image = $derived(apply(shown, probe));
  // v and Mv share a tip near the identity: one label is enough there.
  const apart = $derived(Math.hypot(image[0] - probe[0], image[1] - probe[1]));
  const c1 = $derived(columnOf(shown, 0));
  const c2 = $derived(columnOf(shown, 1));

  const areaNote = $derived.by(() => {
    if (Math.abs(det) < 0.005) return 'Determinant 0: no matrix can undo this.';
    const flipped =
      det < 0 ? ' The determinant is negative because the plane has been flipped over.' : '';
    return `Every area is multiplied by ${fmt(Math.abs(det))}.${flipped}`;
  });

  const px = (v: Vec2) => `${scale.x(v[0])},${scale.y(v[1])}`;
  const gridLines = $derived.by(() => {
    const out: { key: string; x1: number; y1: number; x2: number; y2: number }[] = [];
    for (let i = -REACH; i <= REACH; i++) {
      const [a, b] = [apply(shown, [i, -REACH]), apply(shown, [i, REACH])];
      const [c, d] = [apply(shown, [-REACH, i]), apply(shown, [REACH, i])];
      out.push({
        key: `v${i}`,
        x1: scale.x(a[0]),
        y1: scale.y(a[1]),
        x2: scale.x(b[0]),
        y2: scale.y(b[1]),
      });
      out.push({
        key: `h${i}`,
        x1: scale.x(c[0]),
        y1: scale.y(c[1]),
        x2: scale.x(d[0]),
        y2: scale.y(d[1]),
      });
    }
    return out;
  });
  const unitSquare = $derived(
    [[0, 0] as Vec2, c1, [c1[0] + c2[0], c1[1] + c2[1]] as Vec2, c2].map(px).join(' '),
  );

  const colorI = kindVar('param');
  const colorJ = kindMix('param', 0.62);

  /** Jumps straight to a preset: the film is for the play button. */
  function choose(name: Name) {
    custom = null;
    tl.pause();
    tl.seek(NAMES.indexOf(name) * tl.stepDuration);
  }

  function setColumn(j: 0 | 1, v: Vec2) {
    tl.pause();
    const base = shown;
    const m = j === 0 ? fromColumns(v, columnOf(base, 1)) : fromColumns(columnOf(base, 0), v);
    custom = { m, t: tl.t };
  }

  const pixel = ([x, y]: Vec2): [number, number] => [scale.x(x), scale.y(y)];

  /** What the names of the columns must leave visible: v, Mv and the middle of its arrow. */
  const busy = $derived([pixel(probe), pixel(image), pixel([image[0] * 0.75, image[1] * 0.75])]);

  function reset() {
    custom = null;
    probe = [1, 2];
    tl.reset();
  }
</script>

<Piece
  id="matrix-playground"
  title="A matrix moves the whole plane"
  data="real"
  prompt="Press play and watch five matrices move the grid. Then drag the tips of `col 1` and `col 2` to build your own."
  names={{ 'col 1': colorI, 'col 2': colorJ }}
  source="lessons/m00_start_here/l04_math_in_depth/matrices.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready}>
    {#snippet children()}
      <div class="layout">
        <div class="plane" use:box.observe>
          <svg
            width={size}
            height={size}
            viewBox={`0 0 ${size} ${size}`}
            role="group"
            aria-label="A grid transformed by a 2 by 2 matrix, with the two columns of the matrix drawn as arrows"
          >
            <defs>
              <clipPath id={`${uid}-clip`}>
                <rect
                  x={scale.x(-RANGE)}
                  y={scale.y(RANGE)}
                  width={2 * RANGE * scale.unit}
                  height={2 * RANGE * scale.unit}
                />
              </clipPath>
            </defs>
            <PlaneGrid {scale} faint />
            <g clip-path={`url(#${uid}-clip)`}>
              {#each gridLines as line (line.key)}
                <line class="moved" x1={line.x1} y1={line.y1} x2={line.x2} y2={line.y2} />
              {/each}
              <polygon class="unit" points={unitSquare} />
              <Arrow
                x1={scale.x(0)}
                y1={scale.y(0)}
                x2={scale.x(probe[0])}
                y2={scale.y(probe[1])}
                color="var(--text-3)"
                width={1.75}
                dashed
                label={apart > 0.5 ? 'v' : undefined}
              />
              <Arrow
                x1={scale.x(0)}
                y1={scale.y(0)}
                x2={scale.x(image[0])}
                y2={scale.y(image[1])}
                color={kindVar('vector')}
                label={apart < 0.01 ? 'v = Mv' : 'Mv'}
              />
              <Arrow
                x1={scale.x(0)}
                y1={scale.y(0)}
                x2={scale.x(c2[0])}
                y2={scale.y(c2[1])}
                color={colorJ}
                width={3}
                label="col 2"
                tagWithin={size}
                tagAvoid={[...busy, pixel(c1)]}
              />
              <Arrow
                x1={scale.x(0)}
                y1={scale.y(0)}
                x2={scale.x(c1[0])}
                y2={scale.y(c1[1])}
                color={colorI}
                width={3}
                label="col 1"
                tagWithin={size}
                tagSide={-1}
                tagAvoid={[...busy, pixel(c2)]}
              />
            </g>
            <DragHandle bind:value={probe} {scale} label="Input vector v" kind="neutral" />
            <DragHandle
              value={c2}
              {scale}
              label="Second column of the matrix"
              kind="param"
              onchange={(v) => setColumn(1, v)}
            />
            <DragHandle
              value={c1}
              {scale}
              label="First column of the matrix"
              kind="param"
              onchange={(v) => setColumn(0, v)}
            />
          </svg>
        </div>

        <div class="panel">
          <div
            class="matrix"
            role="img"
            aria-label={`Matrix with rows ${num(shown[0][0])}, ${num(shown[0][1])} and ${num(shown[1][0])}, ${num(shown[1][1])}`}
          >
            <span class="name">M =</span>
            <span class="bracket">
              <span class="entry" style:--mark={colorI}>{num(shown[0][0])}</span>
              <span class="entry" style:--mark={colorJ}>{num(shown[0][1])}</span>
              <span class="entry" style:--mark={colorI}>{num(shown[1][0])}</span>
              <span class="entry" style:--mark={colorJ}>{num(shown[1][1])}</span>
            </span>
          </div>
          <p class="hint">
            The <b class="tag" style:--mark={colorI}>first column</b> is where (1, 0) lands. The
            <b class="tag" style:--mark={colorJ}>second column</b> is where (0, 1) lands.
          </p>
          <p class="eq">
            M<b>v</b> = {num(probe[0])} ·
            <span class="entry" style:--mark={colorI}>{vecLabel(c1)}</span>
            <span class="term">
              + {num(probe[1])} ·
              <span class="entry" style:--mark={colorJ}>{vecLabel(c2)}</span>
            </span>
          </p>
          <p class="eq">= <strong>{vecLabel(image)}</strong></p>
          <p class="note">{description}</p>
          <p class="note">{areaNote}</p>
        </div>
      </div>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="determinant" value={fmt(det)} kind="param" large hint="ad − bc" />
    <Readout label="v" value={vecLabel(probe)} />
    <Readout label="Mv" value={vecLabel(image)} kind="vector" />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Matrix"
      value={selected}
      options={[...NAMES]}
      onchange={(name) => choose(name as Name)}
    />
  {/snippet}
</Piece>

<style>
  .layout {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-5);
    align-items: center;
    justify-content: center;
  }
  .plane {
    flex: 1 1 280px;
    max-width: 460px;
    min-width: 0;
    display: flex;
    justify-content: center;
  }
  svg {
    display: block;
    max-width: 100%;
    height: auto;
  }
  .moved {
    stroke: color-mix(in oklab, var(--c-param) 55%, transparent);
    stroke-width: 1;
  }
  .unit {
    fill: color-mix(in oklab, var(--c-param) 22%, transparent);
    stroke: color-mix(in oklab, var(--c-param) 70%, transparent);
    stroke-width: 1;
  }
  .panel {
    flex: 1 1 260px;
    min-width: 0;
    max-width: 26rem;
    font-family: var(--font-mono);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .matrix {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    font-size: var(--fs-3);
  }
  .bracket {
    display: grid;
    grid-template-columns: repeat(2, minmax(3.2rem, auto));
    gap: var(--sp-1) var(--sp-4);
    padding: var(--sp-2) var(--sp-3);
    border-left: 2px solid var(--text-2);
    border-right: 2px solid var(--text-2);
    border-radius: var(--r-chip);
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  /* Numbers and words stay in the text color; a mark in the column's color says which. */
  .entry {
    padding-bottom: 1px;
    border-bottom: 2px solid var(--mark);
  }
  .tag {
    white-space: nowrap;
  }
  .tag::before {
    content: '';
    display: inline-block;
    width: 0.6em;
    height: 0.6em;
    margin-right: 0.35em;
    border-radius: 2px;
    background: var(--mark);
  }
  .hint,
  .note {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text-2);
  }
  .note {
    min-height: 2.9em;
  }
  .eq {
    margin: var(--sp-3) 0 0;
    line-height: 1.5;
  }
  .term {
    white-space: nowrap;
  }
  .eq + .eq {
    margin-top: 0;
  }
  .eq strong {
    padding-bottom: 1px;
    border-bottom: 2px solid var(--c-vector);
    font-size: var(--fs-3);
  }
</style>
