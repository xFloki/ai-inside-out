<!--
  BackpropGraph: a computation graph the learner steps through. Values flow
  forward, one operation per step; gradients flow back, one node per step,
  each edge multiplying by its local slope; then gradient descent moves the
  parameters.

  The graph is traced live by engine.ts (a tested port of the lesson's Python
  engine) from inputs the learner can change. The examples, their starting
  values and learning rates come from graphs.json, written by
  lessons/m02_neural_networks/l03_backprop/export.py.

  The picture is a pure function of the scene's timeline: `step` picks what is
  happening, `stepT` (0..1) places the moving dots and fades.

    <BackpropGraph client:visible />                                  the hero: all three expressions
    <BackpropGraph id="backprop-one-weight" only="chain" client:visible />   one expression, compact
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Slider,
    Segmented,
    Button,
    Readout,
    Legend,
    Timeline,
    ElementSize,
    phase,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { easeInOut, lerp } from '@core/math';
  import { EXAMPLES, descend, trace, type ExampleName, type Inputs, type Update } from './engine';
  import { bezierPoint, curvePath, layoutGraph } from './layout';
  import {
    backwardSentence,
    buildSteps,
    fmtLoss,
    forwardEquation,
    forwardSentence,
    gradName,
    opGlyph,
    pushEquation,
    pushRule,
    trimLr,
    updateEquation,
    updateSentence,
  } from './story';

  interface Props {
    /** The Piece id. Give every instance on a page its own. */
    id?: string;
    /** Show only this expression: no selector, no update controls. */
    only?: ExampleName;
  }

  let { id = 'backprop-graph', only }: Props = $props();

  const LESSON = 'm02_neural_networks/l03_backprop';
  const HERO = 'backprop-graph';
  /** Seconds one step takes at normal speed. `?pace=1.1` overrides it for a media capture. */
  let stepSeconds = 1.8;
  const DEFAULT_EXAMPLE: ExampleName = only ?? 'neuron';
  const OPTIONS: { value: ExampleName; label: string }[] = [
    { value: 'chain', label: 'One weight' },
    { value: 'reuse', label: 'Used twice' },
    { value: 'neuron', label: 'One neuron' },
  ];
  const TITLES: Record<ExampleName, string> = {
    chain: 'The chain rule on one weight',
    reuse: 'Two paths into one value',
    neuron: 'Forward for values, backward for gradients',
  };
  const PROMPTS: Record<ExampleName, string> = {
    chain: 'Step through to the end. Then drag `x` to 6. What happens to the gradient of `w`?',
    reuse: 'Step through to the end and watch `x` receive 5 from the product, then 3 from the sum.',
    neuron:
      'Step through to the end. Then drag `x1` to 0. Which parameter stops receiving a gradient?',
  };
  /** Slider ranges per input: [min, max, step]. Data inputs snap to halves, so 0 is easy to hit. */
  const RANGES: Record<ExampleName, Record<string, [number, number, number]>> = {
    chain: { w: [-4, 4, 0.1], x: [-6, 6, 0.5], y: [-12, 12, 0.5] },
    reuse: { x: [-6, 6, 0.5], y: [-6, 6, 0.5] },
    neuron: {
      x1: [-4, 4, 0.5],
      w1: [-3, 3, 0.1],
      x2: [-4, 4, 0.5],
      w2: [-3, 3, 0.1],
      b: [-3, 3, 0.1],
      y: [-1, 1, 0.1],
    },
  };

  interface Exported {
    order: ExampleName[];
    graphs: Record<
      ExampleName,
      { title: string; inputs: Inputs; trainable: string[]; update: Update }
    >;
  }

  /** The steps depend only on the shape of the graph, so the timeline needs no data. */
  function makeTimeline(name: ExampleName): Timeline {
    const labels = buildSteps(trace(EXAMPLES[name]({}))).map((s) => s.label);
    return new Timeline({ duration: labels.length * stepSeconds, steps: labels });
  }

  let data = $state<Exported | null>(null);
  let example = $state<ExampleName>(DEFAULT_EXAMPLE);
  let inputs = $state<Inputs>({});
  let lr = $state(0.1);
  let tl = $state.raw(makeTimeline(DEFAULT_EXAMPLE));

  const box = new ElementSize(960, 380);

  function selectExample(name: ExampleName) {
    if (!data) return;
    tl.pause();
    inputs = { ...data.graphs[name].inputs };
    lr = data.graphs[name].update.lr;
    example = name;
    tl = makeTimeline(name);
  }

  onMount(async () => {
    data = await loadData<Exported>(LESSON, 'graphs');
    // ?example=chain opens another example first and ?pace=1.1 sets the seconds
    // per step. Both exist so that a media capture can fit its time budget, and
    // both apply to the hero only.
    let asked: ExampleName | null = null;
    if (id === HERO && !only) {
      const query = new URLSearchParams(window.location.search);
      const pace = Number(query.get('pace'));
      if (pace >= 0.5 && pace <= 4) stepSeconds = pace;
      asked = query.get('example') as ExampleName | null;
    }
    selectExample(asked && asked in data.graphs ? asked : DEFAULT_EXAMPLE);
  });

  function reset() {
    selectExample(DEFAULT_EXAMPLE);
  }

  const spec = $derived(data?.graphs[example] ?? null);
  const trainable = $derived(spec?.trainable ?? []);
  const graph = $derived(spec ? trace(EXAMPLES[example](inputs)) : null);
  const update = $derived(spec ? descend(example, inputs, trainable, lr) : null);
  const steps = $derived(graph ? buildSteps(graph) : []);
  const layout = $derived(graph ? layoutGraph(graph.nodes, graph.root, box.width) : null);

  // Stepping stops on the boundary between two steps. There the picture is the
  // finished state of the step before, so the text, the ring and the position
  // stay on that step too: an equation is on screen together with its result.
  const rawStep = $derived(Math.min(tl.step, Math.max(0, steps.length - 1)));
  const onBoundary = $derived(rawStep > 0 && tl.stepT < 1e-9);
  const s = $derived(onBoundary ? rawStep - 1 : rawStep);
  const p = $derived(onBoundary ? 1 : tl.stepT);
  const current = $derived(steps[s]);

  const forwardCount = $derived(graph?.forward_steps.length ?? 0);
  const lossStep = $derived(forwardCount + 1);
  const updateStep = $derived(steps.length - 1);
  const lossKnown = $derived(s > forwardCount || (s === forwardCount && p >= 0.7));

  /** Step at which an operation node gets its value. */
  const forwardStepOf = (id: number) => (graph ? graph.forward_steps.indexOf(id) + 1 : 0);
  const isLeaf = (id: number) => graph!.nodes[id].parents.length === 0;

  function kindOf(id: number): 'token' | 'param' | 'vector' | 'grad' {
    const node = graph!.nodes[id];
    if (id === graph!.root) return 'grad';
    if (node.parents.length > 0) return 'vector';
    return trainable.includes(node.label) ? 'param' : 'token';
  }

  function valueOpacity(id: number): number {
    if (isLeaf(id)) return 1;
    const k = forwardStepOf(id);
    return s > k ? 1 : s === k ? phase(p, 0.5, 0.7) : 0;
  }

  /** The value a node shows: during the update step the parameters slide to their new values. */
  function shownValue(id: number): number {
    const node = graph!.nodes[id];
    if (s === updateStep && update && isLeaf(id) && node.label in update.params) {
      return lerp(node.value, update.params[node.label], easeInOut(phase(p, 0.25, 0.75)));
    }
    return node.value;
  }

  /** The gradient a node has received so far, and how visible its badge is. */
  function gradState(id: number): { value: number; opacity: number; landing: number } {
    if (id === graph!.root) {
      const opacity = s > lossStep ? 1 : s === lossStep ? phase(p, 0.35, 0.6) : 0;
      return { value: 1, opacity, landing: s === lossStep ? opacity : 0 };
    }
    let value = 0;
    let opacity = 0;
    let landing = 0;
    graph!.backward_steps.forEach((step, i) => {
      const at = lossStep + 1 + i;
      for (const push of step.pushes) {
        if (push.to !== id) continue;
        if (s > at) {
          value += push.contribution;
          opacity = 1;
        } else if (s === at) {
          // The number counts up while the contribution lands.
          value += push.contribution * easeInOut(phase(p, 0.58, 0.8));
          opacity = Math.max(opacity, phase(p, 0.52, 0.62));
          landing = phase(p, 0.52, 0.62);
        }
      }
    });
    return { value, opacity, landing };
  }

  /** 0..1: how strongly a node is ringed as the subject of the current step. */
  function emphasis(id: number): number {
    if (!current || !graph) return 0;
    if (current.kind === 'inputs') {
      const leaves = graph.nodes.filter((n) => n.parents.length === 0).map((n) => n.id);
      const j = leaves.indexOf(id);
      if (j < 0) return 0;
      const start = (j / leaves.length) * 0.7;
      return phase(p, start, start + 0.08) - phase(p, start + 0.22, start + 0.3);
    }
    if (current.kind === 'update') {
      return trainable.includes(graph.nodes[id].label) ? phase(p, 0.05, 0.2) : 0;
    }
    return current.node === id ? 1 : 0;
  }

  function nodeOpacity(id: number): number {
    if (s === updateStep && !trainable.includes(graph!.nodes[id].label)) {
      return lerp(1, 0.45, phase(p, 0, 0.2));
    }
    return 1;
  }

  /** Not computed yet in the forward pass. */
  const pending = (id: number) => !isLeaf(id) && s < forwardStepOf(id);

  interface EdgeView {
    key: string;
    path: string;
    state: 'pending' | 'idle' | 'forward' | 'backward';
    dot: { x: number; y: number; opacity: number } | null;
    label: { x: number; y: number; text: string; width: number; opacity: number } | null;
    /** The backward pass has already multiplied by this slope. */
    used: boolean;
  }

  const edgeViews = $derived.by((): EdgeView[] => {
    if (!graph || !layout || !current) return [];
    const stepOfNode = new Map(
      graph.backward_steps.map((step, i) => [step.node, lossStep + 1 + i]),
    );
    return layout.edges.map((edge): EdgeView => {
      const child = graph.nodes[edge.to];
      const local = child.local_grads[edge.slot];
      const backwardAt = stepOfNode.get(edge.to)!;
      let state: EdgeView['state'] = pending(edge.to) ? 'pending' : 'idle';
      let dot: EdgeView['dot'] = null;

      if (current.kind === 'forward' && current.node === edge.to) {
        state = 'forward';
        const [x, y] = bezierPoint(edge.curve, easeInOut(phase(p, 0.06, 0.5)));
        dot = { x, y, opacity: Math.min(phase(p, 0.01, 0.06), 1 - phase(p, 0.5, 0.58)) };
      } else if (current.kind === 'backward' && current.node === edge.to) {
        state = 'backward';
        const [x, y] = bezierPoint(edge.curve, 1 - easeInOut(phase(p, 0.14, 0.58)));
        dot = { x, y, opacity: Math.min(phase(p, 0.08, 0.14), 1 - phase(p, 0.58, 0.66)) };
      }

      // The local slope stays on the edge once the backward pass has used it.
      const labelOpacity = s > backwardAt ? 1 : s === backwardAt ? phase(p, 0, 0.12) : 0;
      const text = `×${fmt(local)}`;
      // Top to bottom, sibling edges converge on their child: the plates sit
      // nearer the parents and a little outward so that they do not collide.
      const vertical = layout.orientation === 'vertical';
      let [mx, my] = bezierPoint(edge.curve, vertical ? 0.4 : 0.5);
      if (vertical) {
        const childX = layout.nodes[edge.to].x;
        if (Math.abs(mx - childX) > 1) mx += Math.sign(mx - childX) * 8;
      }
      const label =
        labelOpacity > 0
          ? { x: mx, y: my, text, width: text.length * 6.7 + 10, opacity: labelOpacity }
          : null;
      return {
        key: `${edge.from}-${edge.to}-${edge.slot}`,
        path: curvePath(edge.curve),
        state,
        dot,
        label,
        used: s > backwardAt,
      };
    });
  });

  // ---- text ----
  const headline = $derived.by((): string[] => {
    if (!graph || !current || !spec || !update) return [];
    switch (current.kind) {
      case 'inputs':
        return [spec.title];
      case 'forward':
        return [forwardEquation(graph, current.node!)];
      case 'loss':
        return [`${gradName(graph, graph.root)} = 1`];
      case 'backward':
        return graph.backward_steps[current.backward!].pushes.map((push) =>
          pushEquation(graph, current.backward!, push),
        );
      case 'update':
        return trainable.map((label) => updateEquation(graph, update, label));
    }
  });

  const list = (names: string[]) =>
    names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`;

  const sentence = $derived.by((): string => {
    if (!graph || !current || !update || !spec) return '';
    const root = graph.nodes[graph.root];
    const fixed = Object.keys(spec.inputs).filter((label) => !trainable.includes(label));
    const given = fixed.length ? `${list(fixed)} ${fixed.length > 1 ? 'are' : 'is'} data. ` : '';
    switch (current.kind) {
      case 'inputs':
        return `${given}${list(trainable)} ${trainable.length > 1 ? 'are parameters' : 'is a parameter'}, the kind of number training is allowed to change. Every other node waits for the forward pass.`;
      case 'forward':
        return forwardSentence(graph, current.node!);
      case 'loss':
        return `The forward pass is done: ${root.label} = ${fmtLoss(root.value)}. The backward pass starts at the other end with ${gradName(graph, graph.root)} = 1, because nudging ${root.label} changes ${root.label} by exactly that nudge.`;
      case 'backward':
        return backwardSentence(graph, current.backward!);
      case 'update':
        return updateSentence(graph, update);
    }
  });

  const rules = $derived.by((): string[] => {
    if (!graph || current?.kind !== 'backward') return [];
    const step = graph.backward_steps[current.backward!];
    return step.pushes.map((push) => pushRule(graph, step, push));
  });

  function applyUpdate() {
    if (!update) return;
    inputs = { ...inputs, ...update.params };
    tl.goToStep(0);
  }

  const range = (label: string) => {
    const [min, max, step] = RANGES[example][label] ?? [-3, 3, 0.1];
    return { min, max, step };
  };
  const chipWidth = (glyph: string) => (glyph.length > 2 ? 34 : 20);

  /** The gradient each parameter has received so far, for the readouts next to the sliders. */
  const paramGrads = $derived.by(() => {
    if (!graph) return [];
    return trainable.map((label) => {
      const leaf = graph.nodes.find((n) => n.parents.length === 0 && n.label === label)!;
      const state = gradState(leaf.id);
      return {
        label: gradName(graph, leaf.id),
        value: state.opacity > 0 ? fmt(state.value) : '–',
      };
    });
  });

  /** Only the kinds of mark that this expression draws. */
  const legendItems = $derived.by(() => {
    const present = new Set(graph ? graph.nodes.map((n) => kindOf(n.id)) : []);
    const all = [
      { kind: 'token' as const, label: 'data' },
      { kind: 'param' as const, label: 'parameters' },
      { kind: 'vector' as const, label: 'computed values' },
      { kind: 'grad' as const, label: 'loss and gradients (∂)' },
    ];
    return all.filter((item) => present.has(item.kind));
  });
</script>

<Piece
  {id}
  title={TITLES[only ?? 'neuron']}
  data="real"
  prompt={PROMPTS[example]}
  source="lessons/m02_neural_networks/l03_backprop/engine.py"
  onreset={reset}
>
  {#key tl}
    <Scene timeline={tl} ready={data !== null} speeds>
      {#snippet children()}
        <div class="stage" use:box.observe>
          <div class="headline">
            {#each headline as line (line)}
              <span class="eq">{line}</span>
            {/each}
          </div>

          {#if graph && layout}
            {@const w = layout.nodeW}
            {@const h = layout.nodeH}
            {@const stripTop = h - 18}
            <svg
              width={layout.width}
              height={layout.height}
              viewBox={`0 0 ${layout.width} ${layout.height}`}
              role="img"
              aria-label={`Computation graph of ${spec?.title ?? 'the example'}. Step ${s + 1} of ${steps.length}: ${current?.label ?? ''}.`}
            >
              {#each edgeViews as edge (edge.key)}
                <path class={`edge is-${edge.state}`} d={edge.path} />
              {/each}

              {#each layout.nodes as placed (placed.id)}
                {@const node = graph.nodes[placed.id]}
                {@const kind = kindOf(placed.id)}
                {@const glyph = node.op ? opGlyph(node.op) : ''}
                {@const grad = gradState(placed.id)}
                {@const ring = emphasis(placed.id)}
                <g
                  class={`node is-${kind}`}
                  class:is-pending={pending(placed.id)}
                  transform={`translate(${placed.x - w / 2}, ${placed.y - h / 2})`}
                  opacity={nodeOpacity(placed.id)}
                >
                  {#if ring > 0}
                    <rect
                      class="ring"
                      x="-4"
                      y="-4"
                      width={w + 8}
                      height={h + 8}
                      rx="11"
                      opacity={ring}
                    />
                  {/if}
                  <rect class="body" width={w} height={h} rx="8" />

                  {#if glyph}
                    <rect class="chip" x="6" y="5" width={chipWidth(glyph)} height="16" rx="4" />
                    <text class="glyph" x={6 + chipWidth(glyph) / 2} y="17" text-anchor="middle">
                      {glyph}
                    </text>
                  {/if}
                  {#if node.label}
                    <text class="name" x={glyph ? 6 + chipWidth(glyph) + 6 : 9} y="17">
                      {node.label}
                    </text>
                  {/if}

                  <text
                    class="value"
                    class:is-small={layout.orientation === 'vertical'}
                    x={w / 2}
                    y={stripTop - 5}
                    text-anchor="middle"
                    opacity={valueOpacity(placed.id)}
                  >
                    {fmt(shownValue(placed.id))}
                  </text>

                  <!-- The gradient has its own compartment under the value. -->
                  <line class="divider" x1="1" x2={w - 1} y1={stripTop} y2={stripTop} />
                  {#if grad.opacity > 0}
                    <path
                      class="strip"
                      d={`M1,${stripTop} H${w - 1} V${h - 8} a7,7 0 0 1 -7,7 H8 a7,7 0 0 1 -7,-7 Z`}
                      opacity={grad.opacity * (0.75 + 0.25 * grad.landing)}
                    />
                  {/if}
                  <text class="partial" class:is-on={grad.opacity > 0} x="9" y={h - 5}>∂</text>
                  {#if grad.opacity > 0}
                    <text class="grad" x={w - 9} y={h - 5} text-anchor="end" opacity={grad.opacity}>
                      {fmt(grad.value)}
                    </text>
                  {/if}
                </g>
              {/each}

              {#each edgeViews as edge (edge.key)}
                {#if edge.label}
                  <g class="local" class:is-used={edge.used} opacity={edge.label.opacity}>
                    <rect
                      x={edge.label.x - edge.label.width / 2}
                      y={edge.label.y - 9}
                      width={edge.label.width}
                      height="18"
                      rx="4"
                    />
                    <text x={edge.label.x} y={edge.label.y + 4} text-anchor="middle">
                      {edge.label.text}
                    </text>
                  </g>
                {/if}
              {/each}
              {#each edgeViews as edge (edge.key)}
                {#if edge.dot && edge.dot.opacity > 0}
                  <circle
                    class={`dot is-${edge.state}`}
                    cx={edge.dot.x}
                    cy={edge.dot.y}
                    r="5.5"
                    opacity={edge.dot.opacity}
                  />
                {/if}
              {/each}
            </svg>
          {:else}
            <div class="loading">Loading the graph…</div>
          {/if}
        </div>
      {/snippet}

      {#snippet caption()}
        <div class="story" class:is-compact={only !== undefined}>
          <p>{sentence}</p>
          {#each rules as rule (rule)}
            <p class="rule">{rule}</p>
          {/each}
        </div>
      {/snippet}

      {#snippet position()}
        <span class="where-n">{s + 1}/{steps.length}</span>
        <span class="where-label">{current?.label ?? ''}</span>
      {/snippet}
    </Scene>
  {/key}

  {#snippet readout()}
    <Readout
      label="loss L"
      value={graph && lossKnown ? fmtLoss(graph.nodes[graph.root].value) : '–'}
      kind="grad"
    />
    {#each paramGrads as g (g.label)}
      <Readout label={g.label} value={g.value} kind="grad" />
    {/each}
    {#if !only}
      <Readout
        label="loss after the update"
        value={update && s === updateStep ? fmtLoss(update.loss_after) : '–'}
        kind="grad"
      />
    {/if}
    <Legend items={legendItems} />
  {/snippet}

  {#snippet controls()}
    {#if !only}
      <Segmented label="Expression" value={example} options={OPTIONS} onchange={selectExample} />
      <Slider
        label="Learning rate"
        bind:value={lr}
        min={0.01}
        max={0.5}
        step={0.01}
        format={trimLr}
        width="10rem"
      />
      <Button variant="quiet" onclick={applyUpdate}>Apply the update and start over</Button>
    {/if}
    {#if spec}
      <div class="sliders">
        {#each Object.keys(spec.inputs) as label (label)}
          <Slider
            label={`\`${label}\``}
            bind:value={() => inputs[label] ?? 0, (v) => (inputs[label] = v)}
            {...range(label)}
            format={(v) => fmt(v)}
            kind={trainable.includes(label) ? 'param' : 'token'}
            width="7rem"
          />
        {/each}
      </div>
    {/if}
  {/snippet}
</Piece>

<style>
  .stage {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
  }
  .headline {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    align-content: flex-start;
    gap: var(--sp-1) var(--sp-5);
    min-height: 3.1em;
    font-family: var(--font-mono);
    font-size: var(--fs-1);
    font-weight: 600;
    line-height: 1.5;
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .eq {
    overflow-wrap: anywhere;
  }
  @media (max-width: 34rem) {
    .headline {
      min-height: 3.4em;
      font-size: var(--fs-0);
    }
  }
  svg {
    display: block;
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
  }
  .loading {
    min-height: 20rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }

  /* ---- edges ---- */
  .edge {
    fill: none;
    stroke: var(--text-3);
    stroke-width: 1.5;
  }
  .edge.is-pending {
    stroke: var(--text-3);
    stroke-dasharray: 3 4;
  }
  .edge.is-forward {
    stroke: var(--c-vector);
    stroke-width: 2;
  }
  .edge.is-backward {
    stroke: var(--c-grad);
    stroke-width: 2;
  }
  .dot {
    stroke: var(--surface);
    stroke-width: 2;
  }
  .dot.is-forward {
    fill: var(--c-vector);
  }
  .dot.is-backward {
    fill: var(--c-grad);
  }
  .local rect {
    fill: var(--surface);
    stroke: var(--c-grad);
    stroke-width: 1;
  }
  .local text {
    font-size: 11px;
    fill: var(--text);
  }
  /* Used slopes step back in ink, not in opacity: the plate must keep hiding the arrow. */
  .local.is-used rect {
    stroke: var(--line);
  }
  .local.is-used text {
    fill: var(--text-2);
  }

  /* ---- nodes ---- */
  .body {
    fill: var(--surface-sunk);
    stroke-width: 1.75;
  }
  .is-token .body {
    stroke: var(--c-token);
  }
  .is-param .body {
    stroke: var(--c-param);
  }
  .is-vector .body {
    stroke: var(--c-vector);
  }
  .is-grad .body {
    stroke: var(--c-grad);
  }
  .is-pending .body {
    stroke: var(--text-3);
    stroke-dasharray: 3 4;
  }
  .ring {
    fill: none;
    stroke: var(--text);
    stroke-width: 2;
  }
  .chip {
    fill: var(--surface-raised);
    stroke: var(--line);
    stroke-width: 1;
  }
  .glyph {
    font-size: 12.5px;
    font-weight: 600;
    fill: var(--text);
  }
  .name {
    font-size: 12px;
    fill: var(--text-2);
  }
  .value {
    font-size: 14.5px;
    font-weight: 600;
    fill: var(--text);
  }
  .value.is-small {
    font-size: 13px;
  }
  .divider {
    stroke: var(--grid-strong);
    stroke-width: 1;
    stroke-dasharray: 2 3;
  }
  .strip {
    fill: color-mix(in oklab, var(--c-grad) 30%, var(--surface));
  }
  .partial {
    font-size: 12px;
    fill: var(--text-3);
  }
  .partial.is-on {
    fill: var(--text);
  }
  .grad {
    font-size: 12px;
    font-weight: 600;
    fill: var(--text);
  }

  /* ---- controls ---- */
  .sliders {
    flex: 1 1 100%;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(8rem, 1fr));
    gap: var(--sp-3) var(--sp-5);
    min-width: 0;
  }
  .sliders :global(.slider) {
    max-width: none;
  }

  /* ---- position in the transport, as the Scene prints it ---- */
  .where-n {
    color: var(--text-2);
  }
  .where-label {
    color: var(--text);
  }
  @media (max-width: 34rem) {
    .where-label {
      display: none;
    }
  }

  /* ---- caption ---- */
  .story {
    min-height: 6.6em;
  }
  .story.is-compact {
    min-height: 5em;
  }
  .story p {
    margin: 0 0 var(--sp-1);
  }
  .story .rule {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
    overflow-wrap: anywhere;
  }
  @media (max-width: 34rem) {
    .story {
      min-height: 9em;
    }
  }
</style>
