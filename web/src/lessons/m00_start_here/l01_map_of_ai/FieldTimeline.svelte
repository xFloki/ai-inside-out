<!--
  The turning points of the field on a time axis, one lane per ring, with the two
  AI winters shaded. The scene has one step per milestone; the content comes from
  field.py through field.json.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Legend, Piece, Readout, Scene, Timeline, kindVar, phase } from '@kit';
  import { easeInOut, lerp } from '@core/math';
  import { loadData } from '@core/data';
  import { moduleHref } from '@core/paths';
  import {
    LESSON,
    RING_KIND,
    RING_SHORT,
    milestoneAt,
    moduleNumber,
    moduleOf,
    staggerOffsets,
    type Field,
    type RingId,
  } from './field';

  const YEARS: [number, number] = [1940, 2028];
  const LANES: RingId[] = ['ai', 'ml', 'dl', 'genai'];
  const SECONDS_PER_MILESTONE = 1.2;

  let field = $state<Field | null>(null);
  let tl = $state<Timeline | null>(null);

  onMount(async () => {
    const data = await loadData<Field>(LESSON, 'field');
    tl = new Timeline({
      // The first milestone is where it starts, so there is one step fewer than milestones.
      duration: (data.milestones.length - 1) * SECONDS_PER_MILESTONE,
      steps: data.milestones.length - 1,
    });
    field = data;
  });

  const box = new ElementSize(900, 190);
  const width = $derived(Math.max(280, box.width));
  const compact = $derived(width < 560);
  const H = $derived(compact ? 250 : 190);
  const P = { left: 22, right: 16, top: 18, bottom: 28 };
  const laneGap = $derived((H - P.top - P.bottom) / LANES.length);

  const sx = (year: number) =>
    P.left + ((year - YEARS[0]) / (YEARS[1] - YEARS[0])) * (width - P.left - P.right);
  const laneY = (ring: RingId) => P.top + laneGap * (LANES.indexOf(ring) + 0.5);
  const ticks = $derived(
    compact
      ? [1940, 1960, 1980, 2000, 2020]
      : [1940, 1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020],
  );

  // The card shows the milestone a step is heading to from the moment the step starts.
  // The cursor travels there during the first part of the step.
  const pos = $derived(tl ? tl.t / tl.stepDuration : 0);
  const index = $derived(milestoneAt(pos, field?.milestones.length ?? 1));
  const current = $derived(field?.milestones[index] ?? null);
  const cursorYear = $derived.by(() => {
    if (!field) return YEARS[0];
    const from = field.milestones[Math.min(Math.floor(pos + 1e-6), index)].year;
    const travel = easeInOut(phase(pos - Math.floor(pos + 1e-6), 0, 0.6));
    return index > pos ? lerp(from, field.milestones[index].year, travel) : from;
  });

  const radius = $derived(compact ? 4 : 5);
  const offsets = $derived(
    field
      ? staggerOffsets(
          field.milestones.map((m) => sx(m.year)),
          field.milestones.map((m) => m.ring),
          radius * 2 + 2,
          radius + 1.5,
          compact ? [-1, 1, -3, 3] : [-1, 1],
        )
      : [],
  );
  const sincePrevious = $derived(
    field && index > 0 ? field.milestones[index].year - field.milestones[index - 1].year : null,
  );

  function reset() {
    tl?.reset();
  }
</script>

<Piece
  id="timeline"
  title="Turning points, 1943 to 2025"
  data="real"
  prompt="Step through with the arrow buttons, or select a dot. How many of the 20 milestones fall after 2010?"
  source="lessons/m00_start_here/l01_map_of_ai/field.py"
  grid={false}
  onreset={reset}
>
  {#if tl && field}
    <Scene timeline={tl}>
      {#snippet children()}
        <div use:box.observe>
          <svg
            {width}
            height={H}
            role="img"
            aria-label="A timeline of 20 milestones from 1943 to 2025, in four lanes: AI, machine learning, deep learning and generative AI"
          >
            {#each field!.winters as winter (winter.name)}
              <rect
                class="winter"
                x={sx(winter.start)}
                y={P.top}
                width={sx(winter.end) - sx(winter.start)}
                height={H - P.top - P.bottom}
              />
              {#if !compact}
                <text
                  class="winter-label"
                  x={(sx(winter.start) + sx(winter.end)) / 2}
                  y={P.top + 10}
                  text-anchor="middle"
                >
                  winter
                </text>
              {/if}
            {/each}
            {#each LANES as ring (ring)}
              <line
                class="lane"
                x1={P.left}
                x2={width - P.right}
                y1={laneY(ring)}
                y2={laneY(ring)}
              />
            {/each}
            {#each ticks as year (year)}
              <text class="tick" x={sx(year)} y={H - 8} text-anchor="middle">{year}</text>
              <line
                class="tick-mark"
                x1={sx(year)}
                x2={sx(year)}
                y1={H - P.bottom}
                y2={H - P.bottom + 4}
              />
            {/each}
            <line
              class="cursor"
              x1={sx(cursorYear)}
              x2={sx(cursorYear)}
              y1={P.top}
              y2={H - P.bottom}
            />
            {#each LANES as ring (ring)}
              <text class="lane-label" x={P.left + 2} y={laneY(ring) - 9}>
                {RING_SHORT[ring]}
              </text>
            {/each}
            {#each field!.milestones as milestone, i (milestone.title)}
              <circle
                class="event"
                class:is-current={i === index}
                class:is-past={i < index}
                cx={sx(milestone.year)}
                cy={laneY(milestone.ring) + offsets[i]}
                r={radius}
                style:--ring={kindVar(RING_KIND[milestone.ring])}
              />
              <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
              <circle
                class="hit"
                cx={sx(milestone.year)}
                cy={laneY(milestone.ring) + offsets[i]}
                r={radius + 4}
                onclick={() => {
                  tl!.pause();
                  tl!.seek(i * tl!.stepDuration);
                }}
              >
                <title>{milestone.year}: {milestone.title}</title>
              </circle>
            {/each}
          </svg>
        </div>
      {/snippet}
    </Scene>
    <!-- Below the transport, so the play and step buttons stay next to the chart they drive. -->
    {#if current}
      <article class="card" style:--ring={kindVar(RING_KIND[current.ring])} aria-live="polite">
        <p class="when">
          <span class="year">{current.year}</span>
          <span class="tag">{RING_SHORT[current.ring]}</span>
        </p>
        <h4>{current.title}</h4>
        <p>{current.what}</p>
        <p><b>Why it mattered.</b> {current.why}</p>
        <p class="source">{current.source}</p>
        {#if current.lessons.length}
          <p class="course">
            In this course:
            {#each current.lessons as id, i (id)}
              {#if i > 0},
              {/if}
              <a href={moduleHref(moduleOf(id))}>
                {field!.lesson_titles[id]} (module {moduleNumber(moduleOf(id))})
              </a>
            {/each}
          </p>
        {/if}
      </article>
    {/if}
  {:else}
    <p class="loading">Loading the timeline…</p>
  {/if}

  {#snippet readout()}
    <Readout label="year" value={current ? String(current.year) : '–'} large />
    <Readout
      label="years since the previous one"
      value={sincePrevious === null ? '–' : String(sincePrevious)}
    />
    <Legend
      items={[
        { kind: 'neutral', label: 'AI', mark: 'dot' },
        { kind: 'param', label: 'machine learning', mark: 'dot' },
        { kind: 'vector', label: 'deep learning', mark: 'dot' },
        { kind: 'prob', label: 'generative AI', mark: 'dot' },
        { kind: 'neutral', label: 'AI winter', mark: 'box' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  svg {
    display: block;
  }
  .winter {
    fill: color-mix(in oklab, var(--c-neutral) 16%, transparent);
  }
  .winter-label,
  .tick {
    fill: var(--text-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .lane {
    stroke: var(--grid-strong);
    stroke-width: 1;
  }
  /* Drawn over the cursor, with a halo in the surface color, so the line never crosses the words. */
  .lane-label {
    fill: var(--text-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 5px;
    stroke-linejoin: round;
  }
  .tick-mark {
    stroke: var(--text-3);
  }
  .cursor {
    stroke: var(--text-2);
    stroke-width: 1;
    stroke-dasharray: 2 3;
  }
  /* Not reached yet: a ring. Reached: filled. Current: filled, with a ring in the text color. */
  .event {
    --ring: var(--c-neutral);
    fill: var(--surface);
    stroke: var(--ring);
    stroke-width: 2;
  }
  .hit {
    fill: transparent;
    cursor: pointer;
  }
  .event.is-past {
    fill: var(--ring);
    stroke: var(--ring);
    stroke-width: 1;
  }
  .event.is-current {
    fill: var(--ring);
    stroke: var(--text);
    stroke-width: 2.5;
  }
  .card {
    --ring: var(--c-neutral);
    min-height: 17rem;
    margin-top: var(--sp-3);
    padding: var(--sp-3) var(--sp-4);
    border-left: 3px solid var(--ring);
    background: var(--surface-sunk);
    border-radius: var(--r-chip);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text);
  }
  @media (max-width: 560px) {
    .card {
      min-height: 31rem;
    }
  }
  .card p {
    margin: 0 0 var(--sp-2);
  }
  .when {
    display: flex;
    align-items: baseline;
    gap: var(--sp-3);
    font-family: var(--font-mono);
  }
  .year {
    font-size: var(--fs-3);
    font-weight: 700;
  }
  .tag {
    color: var(--text-2);
    font-size: var(--fs-00);
  }
  .tag::before {
    content: '';
    display: inline-block;
    width: 9px;
    height: 9px;
    margin-right: var(--sp-1);
    border-radius: 50%;
    background: var(--ring);
  }
  .card h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-display);
    font-size: var(--fs-3);
    line-height: 1.2;
    color: var(--text);
  }
  .source {
    color: var(--text-2);
    font-size: var(--fs-0);
  }
  .course {
    color: var(--text-2);
    font-size: var(--fs-0);
  }
  .card a {
    color: var(--text);
    text-decoration: underline;
    text-decoration-color: var(--text-3);
    text-underline-offset: 3px;
  }
  .loading {
    color: var(--text-2);
  }
</style>
