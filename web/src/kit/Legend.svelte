<!--
  Legend: names the colors used in a piece. Needed whenever two or more kinds
  appear together, so identity never rests on color alone.

    <Legend items={[{ kind: 'prob', label: 'prediction' }, { kind: 'grad', label: 'error' }]} />
-->
<script lang="ts">
  import type { ColorKind } from './kinds';

  interface Item {
    kind: ColorKind;
    label: string;
    /** "line", "dash" and "dots" draw a stroke, "dot" a round mark, "box" (default) a filled square. */
    mark?: 'box' | 'line' | 'dot' | 'dash' | 'dots';
  }

  interface Props {
    items: readonly Item[];
  }

  let { items }: Props = $props();
</script>

<ul class="legend">
  {#each items as item (item.label)}
    <li>
      <span
        class={`mark is-${item.mark ?? 'box'}`}
        style:--c={`var(--c-${item.kind})`}
        aria-hidden="true"
      ></span>
      {item.label}
    </li>
  {/each}
</ul>

<style>
  .legend {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  /* `.legend li` and not `li`: it has to outweigh `.prose li + li` on a lesson page. */
  .legend li {
    display: inline-flex;
    align-items: center;
    gap: 0.5em;
    margin: 0;
    white-space: nowrap;
  }
  .mark {
    flex: none;
    width: 0.7rem;
    height: 0.7rem;
    border-radius: 2px;
    background: var(--c);
  }
  .mark.is-dot {
    border-radius: 50%;
  }
  .mark.is-line {
    width: 1.1rem;
    height: 2px;
    border-radius: 1px;
  }
  .mark.is-dash {
    width: 1.1rem;
    height: 2px;
    background: repeating-linear-gradient(90deg, var(--c) 0 4px, transparent 4px 7px);
  }
  .mark.is-dots {
    width: 1.1rem;
    height: 2px;
    background: repeating-linear-gradient(90deg, var(--c) 0 2px, transparent 2px 5px);
  }
</style>
