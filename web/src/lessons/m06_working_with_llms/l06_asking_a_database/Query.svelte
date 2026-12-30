<!--
  Query: SQL as a model wrote it. Long lines wrap; code never scrolls.
-->
<script lang="ts">
  let { sql, label, struck = false }: { sql: string; label: string; struck?: boolean } = $props();
</script>

<div class="query" class:struck>
  <p class="label">{label}</p>
  <p class="sql">{sql}</p>
</div>

<style>
  .query {
    min-width: 0;
    padding-left: var(--sp-3);
    border-left: 2px solid var(--c-prob);
  }
  .struck {
    border-left-color: var(--c-grad);
  }
  .label {
    margin: 0 0 var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .sql {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-ligatures: none;
    line-height: 1.55;
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
</style>
