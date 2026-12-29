<!--
  CellLegend: names the marks of CharCells with small copies of the cells themselves.
-->
<script lang="ts">
  interface Props {
    /** Also explain the cells the learner fixed. */
    given?: boolean;
  }
  let { given = false }: Props = $props();
</script>

<ul>
  {#if given}<li><i class="given"></i>your text</li>{/if}
  <li><i class="hidden"></i>{given ? 'gap' : 'hidden'}</li>
  <li><i class="new"></i>written in this {given ? 'round' : 'call'}</li>
  <li><i class="old"></i>written before</li>
</ul>

<style>
  ul {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  ul li {
    display: inline-flex;
    align-items: center;
    gap: 0.5em;
    margin: 0;
    white-space: nowrap;
  }
  i {
    width: 0.8rem;
    height: 0.8rem;
    border-radius: 2px;
  }
  .given {
    box-shadow: inset 0 0 0 1px var(--line-strong);
  }
  .hidden {
    background: repeating-linear-gradient(
      135deg,
      var(--surface-raised) 0 2px,
      color-mix(in oklab, var(--text) 40%, var(--surface-raised)) 2px 4px
    );
  }
  .new {
    background: color-mix(in oklab, var(--c-prob) 30%, var(--surface));
    box-shadow: inset 0 0 0 2px var(--c-prob);
  }
  .old {
    background: color-mix(in oklab, var(--c-token) 36%, var(--surface));
  }
</style>
