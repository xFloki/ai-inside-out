<!--
  Two draggable vectors and everything the dot product says about them:
  the term-by-term sum, the lengths, the angle, and the shadow of a on b.
-->
<script lang="ts">
  import { ElementSize, Piece, Readout, kindMix, kindVar } from '@kit';
  import { fmt } from '@core/format';
  import { cosine, dot, norm } from '@core/math';
  import Arrow from './Arrow.svelte';
  import DragHandle from './DragHandle.svelte';
  import PlaneGrid from './PlaneGrid.svelte';
  import { angleDegrees, project, type Vec2 } from './linalg';
  import { num, planeScale } from './plane';

  // The same starting vectors as export.py (linalg.test.ts checks the arithmetic against it).
  const START_A: Vec2 = [3, 1];
  const START_B: Vec2 = [1, 3];
  const RANGE = 4;

  let a = $state<Vec2>(START_A);
  let b = $state<Vec2>(START_B);

  const box = new ElementSize(440, 440);
  const size = $derived(Math.max(240, Math.min(box.width, 460)));
  const scale = $derived(planeScale(size, RANGE));

  const product = $derived(dot(a, b));
  const cos = $derived(cosine(a, b));
  const angle = $derived(angleDegrees(a, b));
  const shadow = $derived(project(a, b));
  const hasAngle = $derived(norm(a) > 0 && norm(b) > 0);

  const colorA = kindVar('vector');
  const colorB = kindMix('vector', 0.58);

  const verdict = $derived.by(() => {
    if (!hasAngle) return 'A vector of length 0 has no direction, so the dot product is 0.';
    if (Math.abs(product) < 1e-9)
      return 'Exactly 0: the arrows are at right angles. Neither says anything about the other.';
    if (product > 0)
      return 'Positive: the arrows point broadly the same way (less than 90° apart).';
    return 'Negative: the arrows point broadly opposite ways (more than 90° apart).';
  });

  // The arc that marks the angle between the two arrows, near the origin.
  const arc = $derived.by(() => {
    if (!hasAngle || angle < 1) return '';
    const r = 26;
    const ta = Math.atan2(a[1], a[0]);
    const tb = Math.atan2(b[1], b[0]);
    const ox = scale.x(0);
    const oy = scale.y(0);
    let delta = tb - ta;
    while (delta > Math.PI) delta -= 2 * Math.PI;
    while (delta < -Math.PI) delta += 2 * Math.PI;
    const sweep = delta > 0 ? 0 : 1; // screen y points down
    return `M${ox + r * Math.cos(ta)},${oy - r * Math.sin(ta)} A${r},${r} 0 0 ${sweep} ${ox + r * Math.cos(tb)},${oy - r * Math.sin(tb)}`;
  });

  function reset() {
    a = START_A;
    b = START_B;
  }
</script>

<Piece
  grid={false}
  id="dot-product"
  title="The dot product"
  data="real"
  prompt="Drag a until the dot product is exactly 0. What is the angle between the two arrows?"
  source="lessons/m00_start_here/l02_math_you_need/vectors.py"
  onreset={reset}
>
  <div class="layout">
    <div class="plane" use:box.observe>
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        role="group"
        aria-label="Two vectors, a and b, drawn as arrows from the origin"
      >
        <PlaneGrid {scale} />
        {#if hasAngle}
          <!-- the shadow of a on the line of b -->
          <line
            class="construction"
            x1={scale.x(a[0])}
            y1={scale.y(a[1])}
            x2={scale.x(shadow[0])}
            y2={scale.y(shadow[1])}
          />
          <line
            class="shadow"
            x1={scale.x(0)}
            y1={scale.y(0)}
            x2={scale.x(shadow[0])}
            y2={scale.y(shadow[1])}
          />
          <path class="arc" d={arc} />
        {/if}
        <Arrow
          x1={scale.x(0)}
          y1={scale.y(0)}
          x2={scale.x(b[0])}
          y2={scale.y(b[1])}
          color={colorB}
          label="b"
        />
        <Arrow
          x1={scale.x(0)}
          y1={scale.y(0)}
          x2={scale.x(a[0])}
          y2={scale.y(a[1])}
          color={colorA}
          label="a"
        />
        <DragHandle bind:value={b} {scale} label="Vector b" />
        <DragHandle bind:value={a} {scale} label="Vector a" />
      </svg>
    </div>

    <div class="panel">
      <p class="eq">
        <span class="lhs">
          <b class="entry" style:--mark={colorA}>a</b> ·
          <b class="entry" style:--mark={colorB}>b</b>
        </span>
        <span>= a₁b₁ + a₂b₂</span>
      </p>
      <p class="eq">
        <span class="lhs"></span>
        <span>= ({num(a[0])} × {num(b[0])}) + ({num(a[1])} × {num(b[1])})</span>
      </p>
      <p class="eq">
        <span class="lhs"></span>
        <span>
          = {num(a[0] * b[0], 3)} + {num(a[1] * b[1], 3)} = <strong>{num(product, 3)}</strong>
        </span>
      </p>

      <div
        class="meter"
        role="img"
        aria-label={`Cosine similarity ${fmt(cos)}, on a scale from -1 to 1`}
      >
        <p class="meter-name">Cosine similarity: {fmt(cos)}</p>
        <div class="track">
          <span class="zero"></span>
          <span class="needle" style:left={`${((cos + 1) / 2) * 100}%`}></span>
        </div>
        <div class="ends">
          <span>−1 opposite</span><span>0 right angle</span><span>+1 same way</span>
        </div>
      </div>

      <p class="verdict">{verdict}</p>
    </div>
  </div>

  {#snippet readout()}
    <Readout label="a · b" value={num(product, 3)} kind="vector" large />
    <Readout label="|a|" value={fmt(norm(a))} kind="vector" />
    <Readout label="|b|" value={fmt(norm(b))} kind="vector" />
    <Readout label="cosine" value={hasAngle ? fmt(cos) : '–'} hint="a·b / (|a||b|)" />
    <Readout label="angle" value={hasAngle ? `${fmt(angle, 1)}°` : '–'} />
    <Readout
      label="shadow of a on b"
      value={hasAngle ? fmt(product / norm(b)) : '–'}
      hint="a·b / |b|"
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
  .panel {
    flex: 1 1 260px;
    min-width: 0;
    max-width: 26rem;
    font-family: var(--font-mono);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .eq {
    display: flex;
    gap: var(--sp-2);
    margin: 0 0 var(--sp-1);
    white-space: nowrap;
  }
  .lhs {
    flex: 0 0 3.2rem;
  }
  .eq strong {
    font-size: var(--fs-3);
  }
  /* Letters stay in the text color; the underline carries the arrow's color. */
  .entry {
    padding-bottom: 1px;
    border-bottom: 2px solid var(--mark);
  }
  .meter-name {
    margin: 0 0 var(--sp-3);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .meter {
    margin-top: var(--sp-5);
  }
  .track {
    position: relative;
    height: 6px;
    border-radius: 3px;
    background: linear-gradient(to right, var(--c-neg), var(--surface-raised) 50%, var(--c-pos));
  }
  .zero {
    position: absolute;
    left: 50%;
    top: -4px;
    width: 1px;
    height: 14px;
    background: var(--text-3);
  }
  .needle {
    position: absolute;
    top: -6px;
    width: 4px;
    height: 18px;
    margin-left: -2px;
    border-radius: 2px;
    background: var(--text);
  }
  .ends {
    display: flex;
    justify-content: space-between;
    margin-top: var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .verdict {
    margin: var(--sp-4) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text-2);
    min-height: 2.9em;
  }
  .construction {
    stroke: var(--text-3);
    stroke-width: 1.25;
    stroke-dasharray: 3 4;
  }
  .shadow {
    stroke: color-mix(in oklab, var(--c-vector) 35%, transparent);
    stroke-width: 9;
    stroke-linecap: round;
  }
  .arc {
    fill: none;
    stroke: var(--text-2);
    stroke-width: 1.5;
  }
</style>
