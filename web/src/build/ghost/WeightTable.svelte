<!-- The 30 weights of a ghost: a row for each key, a column for each thing it sees. -->
<script lang="ts">
  import { fmt } from '@core/format';
  import { KEY_NAMES } from './ghost';
  import type { Weights } from './learner';

  let { weights }: { weights: Weights } = $props();
  const top = $derived(Math.max(1, ...weights.flat().map(Math.abs)));
  const COLUMNS = ['far left', 'left', 'ahead', 'right', 'far right'].map((w) => `road ${w}`);
  const names = [
    ...COLUMNS,
    ...['far left', 'left', 'right', 'far right'].map((w) => `sheep ${w}`),
    'always',
  ];
</script>

<table>
  <caption>What each key listens to. Orange speaks for the key, blue against it.</caption>
  <thead>
    <tr>
      <td></td>
      <th scope="colgroup" colspan="5">how far the road goes</th>
      <th scope="colgroup" colspan="4">sheep</th>
      <th scope="colgroup">1</th>
    </tr>
    <tr class="arrows">
      <td></td>
      {#each ['←', '↖', '↑', '↗', '→', '←', '↖', '↗', '→', ''] as arrow, i (i)}
        <th scope="col" aria-label={names[i]}>{arrow}</th>
      {/each}
    </tr>
  </thead>
  <tbody>
    {#each weights as row, k (k)}
      <tr>
        <th scope="row">{KEY_NAMES[k]}</th>
        {#each row as w, i (i)}
          <td
            class:is-group={i === 5 || i === 9}
            style:--c={w > 0 ? 'var(--c-pos)' : 'var(--c-neg)'}
            style:--much="{Math.round((60 * Math.abs(w)) / top)}%"
          >
            <span>{w === 0 ? '0' : fmt(w, 1)}</span>
          </td>
        {/each}
      </tr>
    {/each}
  </tbody>
</table>

<style>
  table {
    width: 100%;
    margin-top: var(--sp-4);
    border-collapse: separate;
    border-spacing: 2px;
    table-layout: fixed;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
  }
  caption {
    padding-bottom: var(--sp-2);
    text-align: left;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  thead th {
    font-weight: 400;
    color: var(--text-2);
  }
  thead td,
  tbody th {
    width: 4.6rem;
  }
  tbody th {
    text-align: left;
    font-weight: 400;
  }
  tbody td {
    height: 2rem;
    text-align: center;
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--c) var(--much), var(--surface-raised));
  }
  @media (max-width: 40rem) {
    thead td,
    tbody th {
      width: 3.9rem;
    }
    tbody td span {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
    }
  }
</style>
