<!--
  Scores: step 5. How often each of the two ghosts presses what you pressed, next to what happened
  when it drove.

    <Scores scores={{ plain: 0.8, last: 0.9 }} ends={{ plain: '', last: '' }} />
-->
<script lang="ts">
  import { fmtPct } from '@core/format';

  interface Props {
    scores: { plain: number; last: number } | null;
    /** How each one ended. Empty: it has not driven yet. */
    ends: { plain: string; last: string };
  }
  let { scores, ends }: Props = $props();
</script>

<table>
  <thead><tr><th>Ghost</th><th>Score</th><th>On the road</th></tr></thead>
  <tbody>
    <tr>
      <th scope="row"><i class="dot is-ghost"></i>sees the road and the sheep</th>
      <td>{scores ? fmtPct(scores.plain) : ''}</td>
      <td>{ends.plain || '?'}</td>
    </tr>
    <tr>
      <th scope="row"><i class="dot is-rival"></i>also knows the last key</th>
      <td>{scores ? fmtPct(scores.last) : ''}</td>
      <td>{ends.last || '?'}</td>
    </tr>
  </tbody>
</table>

<style>
  table {
    width: 100%;
    margin-top: var(--sp-4);
    border-collapse: collapse;
    font-size: var(--fs-1);
  }
  th,
  td {
    padding: var(--sp-2) var(--sp-3) var(--sp-2) 0;
    border-top: 1px solid var(--line);
    text-align: left;
    vertical-align: top;
    font-weight: 400;
  }
  thead th {
    border: 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  td {
    font-variant-numeric: tabular-nums;
  }
  .dot {
    display: inline-block;
    width: 0.65em;
    height: 0.65em;
    margin-right: 0.5em;
    border-radius: 50%;
  }
  .is-ghost {
    background: var(--c-prob);
  }
  .is-rival {
    background: var(--c-attention);
  }
</style>
