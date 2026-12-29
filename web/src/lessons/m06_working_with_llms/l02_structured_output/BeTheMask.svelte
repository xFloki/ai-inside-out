<!--
  Hands on: the learner does the grammar's job. A toy model with 12 tokens is about
  to write the next one; every token that would break {"urgent": true|false} has to be
  struck out. The bars are the softmax over what is left, recomputed on every click.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { checkMask, hintFor, maskedSoftmax, pct, show, type Toy } from './decode';

  /** The positions worth doing by hand, with the text written so far. */
  const PLACES = [
    { value: '0', label: 'Start' },
    { value: '3', label: 'After the key' },
    { value: '4', label: 'After the colon' },
    { value: '5', label: 'The value' },
  ];

  let toy = $state<Toy | null>(null);
  let place = $state('0');
  let mine = $state<boolean[]>(Array(12).fill(true));
  let verdict = $state<{ right: boolean; text: string } | null>(null);
  let solved = $state<string[]>([]);

  onMount(async () => {
    toy = await loadData<Toy>('m06_working_with_llms/l02_structured_output', 'toy');
  });

  const step = $derived(toy?.steps[Number(place)] ?? null);
  const output = $derived(
    toy
      ? toy.steps
          .slice(0, Number(place))
          .map((s) => toy!.vocab[s.picked])
          .join('')
      : '',
  );
  const raw = $derived(step ? maskedSoftmax(step.logits, Array(12).fill(true)) : []);
  const left = $derived(step ? maskedSoftmax(step.logits, mine) : []);
  const kept = $derived(raw.reduce((total, p, i) => total + (mine[i] ? p : 0), 0));
  const best = $derived(mine.some(Boolean) ? left.indexOf(Math.max(...left)) : -1);

  function toggle(i: number) {
    mine[i] = !mine[i];
    verdict = null;
  }
  function check() {
    if (!toy || !step) return;
    const hint = hintFor(checkMask(mine, step.allowed), toy.vocab, step.next_chars);
    if (hint === null && !solved.includes(place)) solved = [...solved, place];
    const n = step.allowed.length;
    const praise =
      n === 1
        ? `Right. Only ${show(toy.vocab[best])} is left, whatever the model wanted.`
        : `Right. ${n} tokens fit, and the model decides between them.`;
    verdict = { right: hint === null, text: hint ?? praise };
  }
  function clear() {
    mine = Array(12).fill(true);
    verdict = null;
  }
  function reset() {
    place = '0';
    solved = [];
    clear();
  }
</script>

<Piece
  id="be-the-mask"
  title="Now you are the grammar"
  data="illustrative"
  prompt={'Strike every token that can\'t come next in {"urgent": true} or {"urgent": false}. Then check.'}
  source="lessons/m06_working_with_llms/l02_structured_output/constrain.py"
  width="text"
  grid={false}
  onreset={reset}
>
  <p class="so-far">
    <span>written so far</span>
    <code>{output ? show(output) : 'nothing'}</code>
  </p>
  <ul>
    {#each toy?.vocab ?? [] as token, i (token)}
      <li>
        <button
          type="button"
          class:is-out={!mine[i]}
          aria-pressed={!mine[i]}
          aria-label={`Strike out ${show(token)}`}
          onclick={() => toggle(i)}
        >
          {show(token)}
        </button>
        <span class="track"><i style:width={`${(left[i] ?? 0) * 100}%`}></i></span>
        <span class="num">{pct(left[i] ?? 0)}</span>
      </li>
    {/each}
  </ul>
  <p class="verdict" class:is-right={verdict?.right} aria-live="polite">
    {verdict?.text ?? 'Click a token to strike it out. Click again to put it back.'}
  </p>

  {#snippet readout()}
    <Readout label="probability kept" value={pct(Math.min(1, kept))} kind="prob" />
    <Readout label="next token" value={best >= 0 && toy ? show(toy.vocab[best]) : '-'} />
    <Readout label="solved" value={`${solved.length} of ${PLACES.length}`} />
  {/snippet}
  {#snippet controls()}
    <Segmented label="Position" bind:value={place} options={PLACES} onchange={clear} />
    <Button onclick={check}>Check</Button>
  {/snippet}
</Piece>

<style>
  .so-far {
    display: flex;
    gap: var(--sp-3);
    align-items: baseline;
    margin: 0 0 var(--sp-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .so-far code {
    padding: 0;
    border: 0;
    background: none;
    font-size: var(--fs-0);
    color: var(--text);
  }
  ul {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    grid-template-rows: repeat(6, auto);
    grid-auto-flow: column;
    gap: 0.35rem var(--sp-5);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  ul > li {
    display: grid;
    grid-template-columns: 5.2rem minmax(0, 1fr) 3.2rem;
    gap: var(--sp-2);
    align-items: center;
    margin: 0 !important;
  }
  button {
    min-height: 2rem;
    padding: 0.1rem 0.5rem;
    border: 1px solid var(--text-3);
    border-radius: 4px;
    background: none;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    text-align: left;
    color: var(--text);
    cursor: pointer;
  }
  button:hover {
    border-color: var(--text);
  }
  button.is-out {
    border-style: dashed;
    color: var(--text-3);
    text-decoration: line-through 2px var(--c-grad);
  }
  button:focus-visible {
    outline: 2px solid var(--text);
    outline-offset: 2px;
  }
  .track {
    height: 0.75rem;
    border-left: 1px solid var(--text-3);
  }
  .track i {
    display: block;
    height: 100%;
    border-radius: 0 3px 3px 0;
    background: var(--c-prob);
    transition: width 200ms ease;
  }
  .num {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    text-align: right;
    color: var(--text-2);
  }
  .verdict {
    margin: var(--sp-4) 0 0;
    min-height: 3em;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.45;
    color: var(--text-2);
  }
  .verdict.is-right {
    color: var(--text);
  }
  @media (max-width: 480px) {
    ul {
      grid-template-columns: minmax(0, 1fr);
      grid-template-rows: none;
      grid-auto-flow: row;
    }
  }
</style>
