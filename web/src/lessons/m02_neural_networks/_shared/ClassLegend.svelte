<!--
  ClassLegend: names the two point marks of Plane (solid dot = class 1, ring = class 0)
  and, optionally, what the colored field behind them shows.

    <ClassLegend one="target 1" zero="target 0" field="output" token="--c-prob" />
-->
<script lang="ts">
  interface Props {
    one?: string;
    zero?: string;
    /** Name of what the field color encodes. Leave out when there is no field. */
    field?: string;
    /** Design token of the field's "high" color. */
    token?: string;
    /** Labels of the two ends of the field's ramp. */
    low?: string;
    high?: string;
    /** The same `strength` the field is painted with, so the ramp ends at the same color. */
    strength?: number;
  }

  let {
    one = 'class 1',
    zero = 'class 0',
    field,
    token = '--c-prob',
    low = '0',
    high = '1',
    strength = 1,
  }: Props = $props();
</script>

<ul class="legend">
  <li><span class="mark is-one" aria-hidden="true"></span>{one}</li>
  <li><span class="mark" aria-hidden="true"></span>{zero}</li>
  {#if field}
    <li>
      {field}
      <span class="end">{low}</span>
      <span
        class="ramp"
        style:--hue={`color-mix(in srgb, var(${token}) ${Math.round(strength * 100)}%, var(--surface))`}
        aria-hidden="true"
      ></span>
      <span class="end">{high}</span>
    </li>
  {/if}
</ul>

<style>
  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2) var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .legend li {
    display: inline-flex;
    align-items: center;
    gap: 0.5em;
    margin: 0;
  }
  .mark {
    width: 0.7rem;
    height: 0.7rem;
    border-radius: 50%;
    border: 2px solid var(--text);
    background: var(--surface);
  }
  .mark.is-one {
    background: var(--text);
  }
  .ramp {
    width: 3.5rem;
    height: 0.6rem;
    border-radius: 2px;
    border: 1px solid var(--line);
    background: linear-gradient(90deg, var(--surface), var(--hue));
  }
  .end {
    color: var(--text-3);
  }
</style>
