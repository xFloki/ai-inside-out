<!--
  NetworkDiagram: a layered neural network. Columns of nodes, edges between
  consecutive layers, and a pulse that can travel along one gap between layers.

    <NetworkDiagram label="A network with two hidden layers" layers={[2, 4, 3, 1]}
                    layerLabels={['input', 'hidden 1', 'hidden 2', 'output']}
                    weights={W} biases={b} activations={a} maxActivation={1}
                    flow={{ layer: tl.step, t: easeInOut(tl.stepT) }}
                    bind:selected />

  The picture is a function of the props: a Scene animates a forward pass by
  moving `flow.t` from 0 to 1 and handing over one more layer of `activations`,
  and a backward pass with `flow.direction: 'backward'` (kind "grad").
  Edges take the colour of the weight's sign and the width of its size. Hover a
  node for its value and bias, an edge for its weight. With focus on a node the
  arrow keys move between nodes and Enter selects.
-->
<script module lang="ts">
  import type { ColorKind } from './kinds';

  /** A node of the network: its layer and its index inside the layer. */
  export interface NetworkNodeRef {
    layer: number;
    index: number;
  }

  /** A pulse travelling along the edges between two layers. */
  export interface NetworkFlow {
    /** The gap the pulse is in: between `layer` and `layer + 1`. */
    layer: number;
    /** Progress along the edges, 0 to 1. */
    t: number;
    /** Default "vector" going forward, "grad" going backward. */
    kind?: ColorKind;
    /** "forward" runs from `layer` to `layer + 1`, "backward" the other way. */
    direction?: 'forward' | 'backward';
  }

  /** Advance of the mono face at --fs-00 (12px): 0.6em. */
  const CH = 7.2;
  /** Opacity factor of edges that are not connected to the node in focus. */
  const DIM = 0.14;
  /** Length of the pulse's tail, as a fraction of the edge. */
  const TAIL = 0.26;

  const longest = (labels: readonly (string | undefined)[] | undefined) =>
    labels?.reduce((n: number, l) => Math.max(n, l?.length ?? 0), 0) ?? 0;
</script>

<script lang="ts">
  import { tick } from 'svelte';
  import { clamp, smoothstep } from '@core/math';
  import { fmt, fmtSigned } from '@core/format';
  import { ElementSize } from './chart/size.svelte';
  import Tooltip from './chart/Tooltip.svelte';
  import { kindMix, kindVar } from './kinds';

  interface Props {
    /** Says what is shown, for screen readers. */
    label: string;
    /** Number of nodes in each layer, input first: [2, 4, 4, 1]. */
    layers: readonly number[];
    /** One name per layer, printed above its column when there is room. */
    layerLabels?: readonly string[];
    /** Names of nodes, per layer. Printed beside the first and the last layer; in the tooltip for the others. */
    nodeLabels?: readonly (readonly (string | undefined)[] | undefined)[];
    /** weights[l][j][i]: the weight from node i of layer l to node j of layer l + 1. */
    weights?: readonly (readonly (readonly number[])[])[];
    /** activations[l][i]: the value of node i of layer l. Leave a layer out to draw its nodes empty. */
    activations?: readonly (readonly number[] | undefined)[];
    /** biases[l][j]: the bias of node j of layer l + 1 (it pairs with weights[l]). Shown in the tooltip. */
    biases?: readonly (readonly number[] | undefined)[];
    /** A pulse on the edges of one gap between layers, or null. */
    flow?: NetworkFlow | null;
    /** What the node values are. Sets the hue of the fill. */
    kind?: ColorKind;
    /** The word for a node's value in the tooltip. */
    valueLabel?: string;
    /** Print the value inside each node when the nodes are large enough. */
    showValues?: boolean;
    /** The |value| drawn at full strength. Default: the largest in `activations`. */
    maxActivation?: number;
    /** The |weight| drawn at full width. Default: the largest in `weights`. */
    maxWeight?: number;
    /** Layers with more nodes show the first few, a gap, and the last one, with the real count below. */
    maxNodes?: number;
    /** The selected node (bindable). Selecting it again clears the selection. */
    selected?: NetworkNodeRef | null;
    /** Called when the pointer or the keyboard enters a node, and with null when it leaves. */
    onhover?: (node: NetworkNodeRef | null) => void;
    /** Called when a node is selected, and with null when the selection is cleared. */
    onselect?: (node: NetworkNodeRef | null) => void;
    /** Height in px. */
    height?: number;
    /** Largest distance between two layers in px. A narrow container brings them closer. */
    maxLayerGap?: number;
    /** Only left to right for now. */
    orientation?: 'horizontal';
  }

  let {
    label,
    layers,
    layerLabels,
    nodeLabels,
    weights,
    activations,
    biases,
    flow = null,
    kind = 'vector',
    valueLabel = 'activation',
    showValues = true,
    maxActivation,
    maxWeight,
    maxNodes = 8,
    selected = $bindable(null),
    onhover,
    onselect,
    height = 320,
    maxLayerGap = 240,
    orientation: _orientation = 'horizontal',
  }: Props = $props();

  interface Slot {
    layer: number;
    /** Real index in the layer, or -1 for the gap that stands for the hidden nodes. */
    index: number;
    x: number;
    y: number;
  }
  interface Edge {
    key: string;
    layer: number;
    from: number;
    to: number;
    x1: number;
    y1: number;
    x2: number;
    y2: number;
    weight: number | undefined;
    /** |weight| on a 0 to 1 scale. */
    n: number;
  }
  type Hover =
    | { type: 'node'; layer: number; index: number; x: number; y: number }
    | { type: 'edge'; edge: Edge; x: number; y: number };

  const box = new ElementSize(640, 320);
  let root: HTMLDivElement | undefined = $state();
  let hover = $state<Hover | null>(null);
  /** The node that Tab lands on. */
  let cursor = $state<NetworkNodeRef>({ layer: 0, index: 0 });

  const W = $derived(box.width);
  const count = $derived(layers.length);
  const cap = $derived(Math.max(3, Math.floor(maxNodes)));

  /** For each layer, the real indices that are drawn (-1 marks the gap). */
  const shown = $derived(
    layers.map((n) => {
      if (n <= cap) return Array.from({ length: n }, (_, i) => i);
      return [...Array.from({ length: cap - 2 }, (_, i) => i), -1, n - 1];
    }),
  );
  const truncated = $derived(layers.some((n) => n > cap));

  const maxAbsWeight = $derived.by(() => {
    if (maxWeight && maxWeight > 0) return maxWeight;
    let m = 0;
    for (const gap of weights ?? [])
      for (const row of gap) for (const w of row) m = Math.max(m, Math.abs(w));
    return m || 1;
  });
  const maxAbsActivation = $derived.by(() => {
    if (maxActivation && maxActivation > 0) return maxActivation;
    let m = 0;
    for (const layer of activations ?? [])
      for (const a of layer ?? []) if (Number.isFinite(a)) m = Math.max(m, Math.abs(a));
    return m || 1;
  });

  const geo = $derived.by(() => {
    const narrow = W < 480;
    const maxSlots = Math.max(1, ...shown.map((s) => s.length));
    const gaps = Math.max(1, count - 1);

    // Node names beside the outer layers, when the screen can spare the width.
    const leftChars = longest(nodeLabels?.[0]);
    const rightChars = count > 1 ? longest(nodeLabels?.[count - 1]) : 0;
    const sideLabels = !narrow && Math.max(leftChars, rightChars) * CH + 10 <= W * 0.2;
    const sideL = sideLabels && leftChars ? leftChars * CH + 10 : 0;
    const sideR = sideLabels && rightChars ? rightChars * CH + 10 : 0;
    const availW = Math.max(60, W - 12 - sideL - sideR);

    const wantsLayerLabels = (layerLabels?.length ?? 0) > 0;
    const padTop = wantsLayerLabels ? 30 : 10;
    const padBottom = truncated ? 26 : 10;
    const innerH = Math.max(40, height - padTop - padBottom);

    let pitchY = innerH / maxSlots;
    const r0 = clamp(pitchY * 0.36, 5, 20);
    const pitchX = count > 1 ? Math.min(maxLayerGap, (availW - 2 * r0) / gaps) : 0;
    const r = count > 1 ? clamp(Math.min(r0, pitchX * 0.24), 5, 20) : r0;
    pitchY = Math.min(pitchY, r * 4.2);

    const totalW = pitchX * (count - 1) + 2 * r;
    const x0 = 6 + sideL + (availW - totalW) / 2 + r;
    const midY = padTop + innerH / 2;

    const slots: Slot[][] = shown.map((indices, layer) =>
      indices.map((index, k) => ({
        layer,
        index,
        x: x0 + layer * pitchX,
        y: midY + (k - (indices.length - 1) / 2) * pitchY,
      })),
    );

    // Layer names: printed only when every one of them fits its column.
    const labelRoom = count > 1 ? pitchX - 8 : availW;
    const layerLabelsFit = wantsLayerLabels && longest(layerLabels) * CH <= labelRoom;
    const countRoom = labelRoom;

    return {
      r,
      pitchX,
      pitchY,
      slots,
      sideLabels,
      layerLabelsFit,
      countRoom,
      padTop,
      padBottom,
      midY,
      narrow,
    };
  });

  const d = $derived(geo.r * 2);
  const printValues = $derived(showValues && d >= 26);

  const edges = $derived.by(() => {
    const out: Edge[] = [];
    for (let l = 0; l + 1 < count; l++) {
      for (const a of geo.slots[l]) {
        if (a.index < 0) continue;
        for (const b of geo.slots[l + 1]) {
          if (b.index < 0) continue;
          const weight = weights?.[l]?.[b.index]?.[a.index];
          out.push({
            key: `${l}:${a.index}:${b.index}`,
            layer: l,
            from: a.index,
            to: b.index,
            x1: a.x,
            y1: a.y,
            x2: b.x,
            y2: b.y,
            weight,
            n: weight === undefined ? 0 : clamp(Math.abs(weight) / maxAbsWeight, 0, 1),
          });
        }
      }
    }
    // Strong edges are drawn last, on top of the weak ones.
    return out.sort((p, q) => p.n - q.n);
  });

  /** The node whose edges are brought forward: under the pointer, or holding keyboard focus. */
  const hot = $derived(hover?.type === 'node' ? hover : null);
  const hotEdge = $derived(hover?.type === 'edge' ? hover.edge : null);

  const flowGap = $derived(flow && flow.layer >= 0 && flow.layer < count - 1 ? flow.layer : -1);
  const flowBackward = $derived(flow?.direction === 'backward');
  const flowKind = $derived<ColorKind>(flow?.kind ?? (flowBackward ? 'grad' : 'vector'));
  const flowT = $derived(clamp(flow?.t ?? 0, 0, 1));
  /** Layer the pulse arrives at. */
  const flowTarget = $derived(flowGap < 0 ? -1 : flowBackward ? flowGap : flowGap + 1);
  const arrival = $derived(flowGap < 0 ? 0 : smoothstep(0.72, 0.98, flowT));

  function edgeLook(e: Edge): { stroke: string; width: number; opacity: number } {
    const known = e.weight !== undefined;
    let stroke = known ? (e.weight! < 0 ? 'var(--c-neg)' : 'var(--c-pos)') : 'var(--line)';
    let width = known ? 0.75 + 2.25 * e.n : 1;
    let opacity = known ? 0.25 + 0.65 * e.n : 1;

    if (hot) {
      const connected =
        (e.layer === hot.layer && e.from === hot.index) ||
        (e.layer + 1 === hot.layer && e.to === hot.index);
      if (connected) {
        opacity = Math.max(opacity, 0.9);
        width += 0.5;
        if (!known) stroke = 'var(--line-strong)';
      } else {
        opacity *= DIM;
      }
    } else if (hotEdge) {
      if (hotEdge.key === e.key) {
        opacity = 1;
        width += 1;
        if (!known) stroke = 'var(--line-strong)';
      } else {
        opacity *= 0.5;
      }
    } else if (flowGap >= 0 && e.layer !== flowGap) {
      opacity *= 0.5;
    }
    return { stroke, width, opacity };
  }

  const drawn = $derived(edges.map((e) => ({ e, look: edgeLook(e) })));

  /** The real size of a shortened layer: "784 nodes", or just the number when the column is narrow. */
  function countText(layer: number): string {
    const full = `${layers[layer]} nodes`;
    return full.length * CH <= geo.countRoom ? full : String(layers[layer]);
  }

  const pulses = $derived.by(() => {
    if (flowGap < 0) return [];
    const r = geo.r + 2;
    const out: {
      key: string;
      x0: number;
      y0: number;
      x1: number;
      y1: number;
      x2: number;
      y2: number;
      opacity: number;
    }[] = [];
    for (const e of edges) {
      if (e.layer !== flowGap) continue;
      const dx = e.x2 - e.x1;
      const dy = e.y2 - e.y1;
      const len = Math.hypot(dx, dy) || 1;
      // The pulse runs between the rims of the two nodes, not between their centres.
      const k0 = r / len;
      const k1 = 1 - r / len;
      const at = (t: number) => {
        const u = k0 + (k1 - k0) * (flowBackward ? 1 - t : t);
        return { x: e.x1 + dx * u, y: e.y1 + dy * u };
      };
      const head = at(flowT);
      const mid = at(Math.max(0, flowT - TAIL * 0.45));
      const tail = at(Math.max(0, flowT - TAIL));
      const strength = e.weight === undefined ? 1 : 0.55 + 0.45 * e.n;
      // Fade in while leaving the source and out while entering the target.
      const fade = Math.min(1, flowT / 0.08, (1 - flowT) / 0.06);
      out.push({
        key: e.key,
        x0: tail.x,
        y0: tail.y,
        x1: mid.x,
        y1: mid.y,
        x2: head.x,
        y2: head.y,
        opacity: strength * clamp(fade, 0, 1),
      });
    }
    return out;
  });

  function valueOf(layer: number, index: number): number | undefined {
    const a = activations?.[layer]?.[index];
    return a !== undefined && Number.isFinite(a) ? a : undefined;
  }

  function biasOf(layer: number, index: number): number | undefined {
    return layer > 0 ? biases?.[layer - 1]?.[index] : undefined;
  }

  const layerName = (layer: number) => layerLabels?.[layer] ?? `layer ${layer + 1}`;
  const nodeName = (layer: number, index: number) =>
    nodeLabels?.[layer]?.[index] ?? `node ${index + 1}`;

  /** The number inside a node, shortened to what the circle can hold. */
  function printed(a: number | undefined): string {
    if (a === undefined) return '';
    if (d >= 38) return fmt(a, 2);
    const s = fmt(a, 1);
    return d >= 31 ? s : s.replace(/^(−?)0\./, '$1.');
  }

  function nodeStyle(slot: Slot): string {
    const a = valueOf(slot.layer, slot.index);
    const strength =
      a === undefined ? 0 : 0.14 + 0.86 * clamp(Math.abs(a) / maxAbsActivation, 0, 1);
    const parts = [
      `left:${slot.x.toFixed(1)}px`,
      `top:${slot.y.toFixed(1)}px`,
      `--d:${d.toFixed(1)}px`,
      `--fill:${a === undefined ? 'var(--surface-raised)' : kindMix(kind, strength)}`,
      `--rim:${a === undefined ? 'var(--line-strong)' : kindVar(kind)}`,
      `--ink:${strength > 0.5 ? 'var(--surface)' : 'var(--text)'}`,
    ];
    if (slot.layer === flowTarget && arrival > 0) {
      parts.push(`--halo:${(arrival * 4).toFixed(2)}px`);
      parts.push(
        `--halo-ink:color-mix(in oklab, ${kindVar(flowKind)} ${Math.round(arrival * 70)}%, transparent)`,
      );
    }
    return parts.join(';');
  }

  function describe(slot: Slot): string {
    const a = valueOf(slot.layer, slot.index);
    const b = biasOf(slot.layer, slot.index);
    return [
      `${layerName(slot.layer)}, ${nodeName(slot.layer, slot.index)}`,
      a === undefined ? null : `${valueLabel} ${fmt(a, 3)}`,
      b === undefined ? null : `bias ${fmt(b, 3)}`,
    ]
      .filter(Boolean)
      .join(', ');
  }

  /* ── Pointer ─────────────────────────────────────────────────────────── */

  function enterNode(slot: Slot) {
    hover = {
      type: 'node',
      layer: slot.layer,
      index: slot.index,
      x: slot.x + geo.r * 0.7,
      y: slot.y - geo.r * 0.7,
    };
    onhover?.({ layer: slot.layer, index: slot.index });
  }

  function leaveNode(slot: Slot) {
    if (hover?.type === 'node' && hover.layer === slot.layer && hover.index === slot.index) {
      hover = null;
      onhover?.(null);
    }
  }

  /** Finds the edge nearest to the pointer, within a few pixels. */
  function onpointermove(event: PointerEvent) {
    if ((event.target as HTMLElement).closest('.node')) return;
    if (!root) return;
    const rect = root.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    let best: Edge | null = null;
    let bestDist = 7;
    for (const e of edges) {
      if (x < e.x1 || x > e.x2) continue;
      const dx = e.x2 - e.x1;
      const dy = e.y2 - e.y1;
      const dist = Math.abs(dy * (x - e.x1) - dx * (y - e.y1)) / (Math.hypot(dx, dy) || 1);
      // Among edges equally close (near a node they all meet), prefer the strongest.
      if (dist < bestDist - 0.5 || (dist < bestDist + 0.5 && best && e.n > best.n)) {
        best = e;
        bestDist = Math.min(bestDist, dist);
      }
    }
    if (best) hover = { type: 'edge', edge: best, x, y };
    else if (hover?.type === 'edge') hover = null;
  }

  function onpointerleave() {
    if (hover?.type === 'edge') hover = null;
  }

  /* ── Keyboard and selection ──────────────────────────────────────────── */

  const isSame = (a: NetworkNodeRef | null | undefined, layer: number, index: number) =>
    !!a && a.layer === layer && a.index === index;

  /** The cursor, moved onto a drawn node if the layers changed under it. */
  const tabStop = $derived.by(() => {
    const layer = clamp(cursor.layer, 0, Math.max(0, count - 1));
    const indices = (shown[layer] ?? []).filter((i) => i >= 0);
    return { layer, index: indices.includes(cursor.index) ? cursor.index : (indices[0] ?? 0) };
  });

  function select(slot: Slot) {
    cursor = { layer: slot.layer, index: slot.index };
    const next = isSame(selected, slot.layer, slot.index)
      ? null
      : { layer: slot.layer, index: slot.index };
    selected = next;
    onselect?.(next);
  }

  async function moveTo(target: Slot | undefined) {
    if (!target || target.index < 0) return;
    cursor = { layer: target.layer, index: target.index };
    await tick();
    root
      ?.querySelector<HTMLButtonElement>(`[data-node="${target.layer}-${target.index}"]`)
      ?.focus();
  }

  function onkeydown(event: KeyboardEvent, slot: Slot) {
    const column = geo.slots[slot.layer].filter((s) => s.index >= 0);
    const at = column.findIndex((s) => s.index === slot.index);
    const nearestIn = (layer: number) =>
      geo.slots[layer]
        ?.filter((s) => s.index >= 0)
        .reduce<Slot | undefined>(
          (best, s) => (!best || Math.abs(s.y - slot.y) < Math.abs(best.y - slot.y) ? s : best),
          undefined,
        );
    let target: Slot | undefined;
    switch (event.key) {
      case 'ArrowUp':
        target = column[at - 1];
        break;
      case 'ArrowDown':
        target = column[at + 1];
        break;
      case 'ArrowLeft':
        target = nearestIn(slot.layer - 1);
        break;
      case 'ArrowRight':
        target = nearestIn(slot.layer + 1);
        break;
      default:
        return;
    }
    // The arrow keys belong to the diagram here, not to an enclosing Scene.
    event.preventDefault();
    event.stopPropagation();
    void moveTo(target);
  }

  const tooltip = $derived.by(() => {
    if (!hover) return null;
    if (hover.type === 'edge') {
      const e = hover.edge;
      return {
        x: hover.x,
        y: hover.y,
        title: `${nodeName(e.layer, e.from)} → ${nodeName(e.layer + 1, e.to)}`,
        context: `${layerName(e.layer)} → ${layerName(e.layer + 1)}`,
        rows:
          e.weight === undefined
            ? []
            : [
                {
                  name: 'weight',
                  value: fmtSigned(e.weight, 3),
                  swatch: e.weight < 0 ? 'neg' : 'pos',
                },
              ],
      };
    }
    const a = valueOf(hover.layer, hover.index);
    const b = biasOf(hover.layer, hover.index);
    const rows: { name: string; value: string; swatch?: string }[] = [];
    if (a !== undefined) rows.push({ name: valueLabel, value: fmt(a, 3), swatch: kind });
    if (b !== undefined) rows.push({ name: 'bias', value: fmtSigned(b, 3) });
    return {
      x: hover.x,
      y: hover.y,
      title: nodeName(hover.layer, hover.index),
      context: layerName(hover.layer),
      rows,
    };
  });

  /** Keeps a centred label inside the drawing. */
  const clampLabel = (x: number, chars: number) =>
    clamp(x, (chars * CH) / 2 + 2, Math.max((chars * CH) / 2 + 2, W - (chars * CH) / 2 - 2));
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div
  class="network"
  bind:this={root}
  use:box.observe
  style:height={`${height}px`}
  {onpointermove}
  {onpointerleave}
>
  <svg width={W} {height} role="img" aria-label={label}>
    <g class="edges" fill="none" stroke-linecap="round">
      {#each drawn as { e, look } (e.key)}
        <line
          x1={e.x1}
          y1={e.y1}
          x2={e.x2}
          y2={e.y2}
          stroke={look.stroke}
          stroke-width={look.width}
          stroke-opacity={look.opacity}
        />
      {/each}
    </g>

    {#if pulses.length}
      <g class="pulses" stroke={kindVar(flowKind)} fill={kindVar(flowKind)} stroke-linecap="round">
        {#each pulses as p (p.key)}
          <g opacity={p.opacity}>
            <!-- A casing in the surface colour lifts the pulse off the edge it rides on. -->
            <line
              x1={p.x1}
              y1={p.y1}
              x2={p.x2}
              y2={p.y2}
              stroke="var(--surface)"
              stroke-width="6"
            />
            <line x1={p.x0} y1={p.y0} x2={p.x1} y2={p.y1} stroke-width="2" stroke-opacity="0.4" />
            <line x1={p.x1} y1={p.y1} x2={p.x2} y2={p.y2} stroke-width="2.5" />
            <circle cx={p.x2} cy={p.y2} r="3.5" stroke="var(--surface)" stroke-width="1.5" />
          </g>
        {/each}
      </g>
    {/if}

    <g class="notes" aria-hidden="true">
      {#each geo.slots as column, layer (layer)}
        {#each column as slot (slot.index)}
          {#if slot.index < 0}
            {#each [-1, 0, 1] as k (k)}
              <circle
                cx={slot.x}
                cy={slot.y + k * Math.min(6, geo.pitchY * 0.2)}
                r="1.5"
                fill="var(--text-3)"
              />
            {/each}
          {:else if geo.sideLabels && nodeLabels?.[layer]?.[slot.index] && (layer === 0 || layer === count - 1)}
            <text
              class="node-label"
              x={layer === 0 ? slot.x - geo.r - 8 : slot.x + geo.r + 8}
              y={slot.y}
              text-anchor={layer === 0 ? 'end' : 'start'}
              dominant-baseline="central"
            >
              {nodeLabels[layer]![slot.index]}
            </text>
          {/if}
        {/each}

        {#if geo.layerLabelsFit && layerLabels?.[layer] && column.length}
          <text
            class="layer-label"
            x={clampLabel(column[0].x, layerLabels[layer].length)}
            y="14"
            text-anchor="middle"
          >
            {layerLabels[layer]}
          </text>
        {/if}
        {#if layers[layer] > cap && column.length}
          <text
            class="count-label"
            x={clampLabel(column[0].x, countText(layer).length)}
            y={height - 8}
            text-anchor="middle"
          >
            {countText(layer)}
          </text>
        {/if}
      {/each}
    </g>
  </svg>

  <div class="nodes" role="group" aria-label="Nodes. Arrow keys move between them, Enter selects.">
    {#each geo.slots as column, layer (layer)}
      {#each column as slot (slot.index)}
        {#if slot.index >= 0}
          <button
            type="button"
            class={[
              'node',
              {
                'is-hot': isSame(hot, layer, slot.index),
                'is-selected': isSame(selected, layer, slot.index),
                'is-dim':
                  hot !== null &&
                  !isSame(hot, layer, slot.index) &&
                  Math.abs(hot.layer - layer) !== 1,
              },
            ]}
            style={nodeStyle(slot)}
            data-node={`${layer}-${slot.index}`}
            tabindex={isSame(tabStop, layer, slot.index) ? 0 : -1}
            aria-label={describe(slot)}
            aria-pressed={isSame(selected, layer, slot.index)}
            onpointerenter={() => enterNode(slot)}
            onpointerleave={() => leaveNode(slot)}
            onfocus={() => enterNode(slot)}
            onblur={() => leaveNode(slot)}
            onclick={() => select(slot)}
            onkeydown={(event) => onkeydown(event, slot)}
          >
            {printValues ? printed(valueOf(layer, slot.index)) : ''}
          </button>
        {/if}
      {/each}
    {/each}
  </div>

  <Tooltip x={tooltip?.x ?? 0} y={tooltip?.y ?? 0} visible={tooltip !== null} bound={W}>
    {#if tooltip}
      <span class="tip-title">{tooltip.title}</span>
      <span class="tip-context">{tooltip.context}</span>
      {#each tooltip.rows as row (row.name)}
        <span class="tip-row">
          <span class="tip-name">
            {#if row.swatch}<span class="tip-swatch" style:background={`var(--c-${row.swatch})`}
              ></span>{/if}
            {row.name}
          </span>
          <span class="tip-value">{row.value}</span>
        </span>
      {/each}
    {/if}
  </Tooltip>
</div>

<style>
  .network {
    position: relative;
    width: 100%;
    min-width: 0;
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
  }
  svg {
    display: block;
    overflow: visible;
  }
  text {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .layer-label {
    fill: var(--text-2);
  }
  .node-label {
    fill: var(--text-2);
  }
  .count-label {
    fill: var(--text-3);
  }

  .nodes {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }
  .node {
    position: absolute;
    width: var(--d);
    height: var(--d);
    margin: 0;
    padding: 0;
    transform: translate(-50%, -50%);
    display: grid;
    place-items: center;
    border: 1.5px solid var(--rim);
    border-radius: 50%;
    background: var(--fill);
    /* The ring that separates a node from the edges underneath, then the arrival halo. */
    box-shadow:
      0 0 0 2px var(--surface),
      0 0 0 calc(2px + var(--halo, 0px)) var(--halo-ink, transparent);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    line-height: 1;
    white-space: nowrap;
    cursor: pointer;
    pointer-events: auto;
    transition: opacity var(--t-fast) var(--ease);
  }
  /* A hit target larger than the mark. */
  .node::after {
    content: '';
    position: absolute;
    inset: -6px;
    border-radius: 50%;
  }
  .node:hover,
  .node.is-hot {
    border-color: var(--text);
  }
  .node.is-dim {
    opacity: 0.45;
  }
  .node.is-selected {
    box-shadow:
      0 0 0 2px var(--surface),
      0 0 0 4px var(--text);
  }
  .node:focus-visible {
    outline: var(--focus);
    outline-offset: 3px;
  }
  .node.is-selected:focus-visible {
    outline-offset: 5px;
  }

  .tip-title {
    display: block;
    font-weight: 600;
  }
  .tip-context {
    display: block;
    color: var(--text-3);
  }
  .tip-row {
    display: flex;
    justify-content: space-between;
    gap: 1.2em;
  }
  .tip-name {
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
    color: var(--text-2);
  }
  .tip-swatch {
    width: 0.55rem;
    height: 0.55rem;
    border-radius: 2px;
  }
  .tip-value {
    font-weight: 600;
  }

  @media (prefers-reduced-motion: reduce) {
    .node {
      transition: none;
    }
  }
  :global(html.is-capture) .node {
    transition: none;
  }
</style>
