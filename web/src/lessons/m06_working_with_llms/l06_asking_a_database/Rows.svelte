<!--
  Rows: what a query brought back, as a small table. Used by every piece of this lesson.
-->
<script lang="ts">
  import { cell, type Shown } from './answers';

  let { label, shown, quiet = false }: { label: string; shown: Shown; quiet?: boolean } = $props();

  /** A column nobody named is called by its whole expression. */
  function short(name: string): string {
    return name.length > 16 ? `${name.slice(0, 15)}…` : name;
  }
</script>

<div class="rows" class:quiet>
  <p class="label">{label}</p>
  {#if shown.n === 0}
    <p class="none">no rows</p>
  {:else}
    <table class:single={shown.n === 1 && shown.rows[0].length === 1}>
      {#if shown.columns.length > 1}
        <thead>
          <tr>
            {#each shown.columns as name, j (j)}
              <th scope="col" class:number={typeof shown.rows[0][j] === 'number'}>{short(name)}</th>
            {/each}
          </tr>
        </thead>
      {/if}
      <tbody>
        {#each shown.rows as row, i (i)}
          <tr>
            {#each row as value, j (j)}
              <td class:number={typeof value === 'number' && shown.columns.length > 1}>
                {cell(value)}
              </td>
            {/each}
          </tr>
        {/each}
      </tbody>
    </table>
    {#if shown.n > shown.rows.length}
      <p class="none">and {(shown.n - shown.rows.length).toLocaleString('en-US')} more</p>
    {/if}
  {/if}
</div>

<style>
  .rows {
    min-width: 0;
    font-family: var(--font-mono);
  }
  .label {
    margin: 0 0 var(--sp-1);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  table {
    width: auto;
    border-collapse: collapse;
    font-size: var(--fs-1);
    font-variant-numeric: tabular-nums;
  }
  th {
    padding: 0 var(--sp-3) 2px 0;
    border: 0;
    font-weight: 400;
    font-size: var(--fs-00);
    text-align: left;
    color: var(--text-2);
  }
  .number {
    text-align: right;
  }
  td {
    padding: 2px var(--sp-3) 2px 0;
    border: 0;
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .single {
    font-size: var(--fs-4);
  }
  td:last-child,
  th:last-child {
    padding-right: 0;
  }
  @media (max-width: 40rem) {
    table:not(.single) {
      font-size: var(--fs-00);
    }
  }
  .quiet td {
    color: var(--text-2);
  }
  .none {
    margin: 0;
    font-size: var(--fs-1);
    color: var(--text-2);
  }
</style>
