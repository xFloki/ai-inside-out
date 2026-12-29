<!--
  Predict: commit a prediction, then see the result. The learner has to lock in a guess
  before anything is shown; locking in is what counts as done, right or wrong, because
  the learning is in the comparison.

  In lesson MDX (it is an island, so it needs a client directive):

    import { Predict } from '@kit';

    A number, typed:

    <Predict client:visible
      id="one-step"
      question="With a learning rate of 0.1 and a gradient of -4, how much does `w` change in one step?"
      answer={0.4}
      explain="The update is `w = w - lr * grad`, here `w - 0.1 * (-4)`: `w` goes up by 0.4."
    />

    A number with a slider (give `min` and `max`), printed as a percentage, with a reveal:

    <Predict client:visible
      id="softmax-first"
      question="Softmax turns the logits `[2, 1, 0]` into probabilities. How much goes to the first token?"
      answer={0.665} min={0} max={1} step={0.01} format="pct"
      explain="`e^2` is 7.39 and the three exponentials add up to 11.1, so the first token gets about 67%."
    >
      This paragraph (or a figure) is the reveal: it only appears after the learner has locked in.
    </Predict>

    A choice:

    <Predict client:visible
      id="lower-temperature"
      question="You lower the temperature from 1.0 to 0.2. What happens to the most likely token?"
      options={['Its probability goes up', 'Its probability goes down', 'Nothing changes']}
      answer={0}
      explain="Dividing the logits by a number below 1 stretches the gaps between them."
    />

  With `options` the exercise is a choice and `answer` is an index; without, it is a number.
  All numbers (`answer`, `tolerance`, `min`, `max`, `step`) are in the units of `answer`.
  With `format="pct"` they are fractions (0.665) and the learner reads and types percent (66.5).

  The verdict for a number: "Spot on" within `tolerance`, "Close" within three times that,
  otherwise "Off by …". The state survives a reload of the tab (sessionStorage); the "done"
  mark is saved for the lesson (localStorage, through Shell).

  Text formatting in `question`, `options` and `explain`: `backticks` become inline code.
  Nothing else is interpreted.
-->
<script lang="ts">
  import { onMount, tick, type Snippet } from 'svelte';
  import { scaleLinear } from 'd3-scale';
  import { fmt } from '@core/format';
  import Button from '../Button.svelte';
  import Slider from '../Slider.svelte';
  import Marks from './Marks.svelte';
  import Shell from './Shell.svelte';
  import { numberMatches, parseNumber } from './questions';
  import { richParts } from './rich';

  interface Props {
    /** Unique on the page; the key under which the state and the completion are saved. Lowercase, digits, dashes. */
    id: string;
    /** What the learner is asked to predict. */
    question: string;
    /** Number mode: the true value. Choice mode (with `options`): the index of the right option, from 0. */
    answer: number;
    /** Why the answer is what it is. Shown after the learner has locked in. */
    explain: string;
    /** Choice mode: the options, in the order shown. Leave out for a number. */
    options?: string[];
    /** Number mode: the distance from `answer` that counts as "Spot on". Default: 5% of |answer|, or 0.05 when the answer is 0. */
    tolerance?: number;
    /** Number mode: printed after the value, e.g. "tokens". */
    unit?: string;
    /** Number mode: smallest accepted value. With `max`, a slider is shown next to the number field. */
    min?: number;
    /** Number mode: largest accepted value. */
    max?: number;
    /** Number mode: step of the slider. Default: a hundredth of the range. */
    step?: number;
    /** Number mode: how values are printed. "auto" picks the decimals from the answer, "int" prints whole numbers, "pct" prints a fraction as a percentage. */
    format?: 'auto' | 'int' | 'pct';
    /** Number mode: decimals of the printed answer (of the percentage with `format="pct"`). Overrides what `format` would pick. */
    digits?: number;
    /** The reveal: content shown only after the learner has locked in. In MDX, whatever is between the tags. */
    children?: Snippet;
    /** For wrappers: called when the learner locks in, with the guess (a value, or an option index). `restored` is true when a locked-in state comes back after a reload. */
    onreveal?: (guess: number, restored: boolean) => void;
    /** For wrappers: called when the learner presses "Try again". */
    onreset?: () => void;
  }

  let {
    id,
    question,
    answer,
    explain,
    options,
    tolerance,
    unit,
    min,
    max,
    step,
    format = 'auto',
    digits,
    children,
    onreveal,
    onreset,
  }: Props = $props();

  // These decide the shape of the exercise; they are read once, as written in the lesson.
  /* svelte-ignore state_referenced_locally */
  const choices = options ?? null;
  /* svelte-ignore state_referenced_locally */
  const range = min !== undefined && max !== undefined ? { min, max } : null;

  /* svelte-ignore state_referenced_locally */
  {
    const where = `Predict "${id}"`;
    if (choices) {
      if (choices.length < 2) throw new Error(`${where}: give at least two options.`);
      if (!Number.isInteger(answer) || answer < 0 || answer >= choices.length) {
        throw new Error(
          `${where}: answer={${answer}} is not an index of options (0 to ${choices.length - 1}).`,
        );
      }
    } else {
      if (!Number.isFinite(answer)) throw new Error(`${where}: answer must be a number.`);
      if ((min === undefined) !== (max === undefined)) {
        throw new Error(`${where}: give both min and max, or neither.`);
      }
      if (range && !(range.min < range.max)) throw new Error(`${where}: min must be below max.`);
      if (range && (answer < range.min || answer > range.max)) {
        throw new Error(`${where}: answer={${answer}} is outside min and max.`);
      }
      if (tolerance !== undefined && !(tolerance >= 0)) {
        throw new Error(`${where}: tolerance must be zero or more.`);
      }
    }
  }

  const uid = $props.id();
  const formId = `${uid}-form`;
  const fieldId = `${uid}-field`;
  const hintId = `${uid}-hint`;
  const LETTERS = 'ABCDEFGHIJ';
  const letter = (i: number) => LETTERS[i] ?? String(i + 1);

  // ── Printing numbers ─────────────────────────────────────
  // Values are shown in "display units": percent with format="pct", the raw value otherwise.
  const pct = $derived(format === 'pct');
  const toShown = (x: number) => Number((pct ? x * 100 : x).toFixed(10));
  const fromShown = (x: number) => Number((pct ? x / 100 : x).toFixed(12));

  function autoDigits(x: number): number {
    const abs = Math.abs(x);
    if (Number.isInteger(x) || abs >= 100) return 0;
    if (abs >= 10) return 1;
    if (abs >= 0.1) return 2;
    if (abs >= 0.001) return 4;
    return 6;
  }
  /** A percentage gets whole percent, unless it is small: "67%", "4.2%", "0.35%". */
  function pctDigits(shown: number): number {
    const abs = Math.abs(shown);
    return abs >= 10 || abs === 0 ? 0 : abs >= 1 ? 1 : 2;
  }
  /** Decimals the answer is printed with. */
  const baseDigits = $derived(
    digits ??
      (format === 'int' ? 0 : pct ? pctDigits(toShown(answer)) : autoDigits(toShown(answer))),
  );
  /** Decimals needed to print `shown` without hiding part of it (at least those of the answer). */
  function digitsFor(shown: number): number {
    for (let d = baseDigits; d < 6; d++) {
      if (Math.abs(Number(shown.toFixed(d)) - shown) < 1e-9) return d;
    }
    return 6;
  }
  function fixed(shown: number, d: number): string {
    if (Math.abs(shown) < 1000) return fmt(shown, d);
    return shown
      .toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d })
      .replace('-', '−');
  }
  const suffix = $derived((pct ? '%' : '') + (unit ? ` ${unit}` : ''));
  /** The answer, as the lesson wants it printed. */
  const printTruth = (x: number) => fixed(toShown(x), baseDigits) + suffix;
  /** Any other value: never rounded so far that it looks like a different number. */
  const print = (x: number) => fixed(toShown(x), digitsFor(toShown(x)));
  const printFull = (x: number) => print(x) + suffix;
  /** On the comparison line: the percent sign stays, the unit does not fit. */
  const printShort = (x: number) => print(x) + (pct ? '%' : '');

  // ── State ────────────────────────────────────────────────
  /** Number mode: what is in the number field, in display units. */
  let text = $state('');
  /** Number mode: where the slider stands. Only a guess once the learner has moved it. */
  /* svelte-ignore state_referenced_locally */
  let slid = $state(range ? snap((range.min + range.max) / 2) : 0);
  /** Choice mode: the option picked. */
  let picked = $state<number | null>(null);
  /** The learner has locked in. */
  let committed = $state(false);
  let focused = $state(false);
  /** The learner tried to lock in something that is not a number: say what is wrong. */
  let nagged = $state(false);

  let bodyEl = $state<HTMLElement | null>(null);
  let actionsEl = $state<HTMLElement | null>(null);

  function snap(value: number): number {
    if (!range) return value;
    const size = step ?? (range.max - range.min) / 100;
    const snapped = range.min + Math.round((value - range.min) / size) * size;
    return Math.min(range.max, Math.max(range.min, Number(snapped.toFixed(10))));
  }

  /** Reads the field: "0,5", "66.5%" and "12 tokens" are all fine. */
  function read(raw: string): number {
    let cleaned = raw.trim();
    if (unit && cleaned.toLowerCase().endsWith(unit.toLowerCase())) {
      cleaned = cleaned.slice(0, -unit.length).trim();
    }
    if (pct && cleaned.endsWith('%')) cleaned = cleaned.slice(0, -1);
    const shown = parseNumber(cleaned);
    return Number.isFinite(shown) ? fromShown(shown) : Number.NaN;
  }

  const typed = $derived(read(text));
  const problem = $derived.by<'empty' | 'not-a-number' | 'out-of-range' | null>(() => {
    if (text.trim() === '') return 'empty';
    if (!Number.isFinite(typed)) return 'not-a-number';
    if (range && (typed < range.min - 1e-9 || typed > range.max + 1e-9)) return 'out-of-range';
    return null;
  });
  /** What the learner would lock in now: a value, an option index, or nothing yet. */
  const guess = $derived(choices ? picked : problem === null ? typed : null);
  const showProblem = $derived(
    !committed &&
      (problem === 'not-a-number' || problem === 'out-of-range') &&
      (!focused || nagged),
  );

  // ── Verdict ──────────────────────────────────────────────
  const close = $derived(tolerance ?? (answer === 0 ? 0.05 : Math.abs(answer) * 0.05));
  const verdict = $derived.by<'spot' | 'close' | 'off' | null>(() => {
    if (!committed || guess === null) return null;
    if (choices) return guess === answer ? 'spot' : 'off';
    if (numberMatches({ answer, tolerance: close }, guess)) return 'spot';
    if (numberMatches({ answer, tolerance: close * 3 }, guess)) return 'close';
    return 'off';
  });

  /** "0.30", "12 points", "3 tokens": how far the guess is from the answer. */
  const offBy = $derived.by(() => {
    if (choices || guess === null) return '';
    const distance = Math.abs(toShown(guess) - toShown(answer));
    let d = Math.max(baseDigits, digitsFor(toShown(guess)));
    while (d < 6 && Number(distance.toFixed(d)) === 0) d += 1;
    return fixed(distance, d) + (pct ? ' points' : unit ? ` ${unit}` : '');
  });

  /** The line both marks sit on: from `min` to `max`, or wide enough to hold both and zero. */
  const track = $derived.by(() => {
    if (choices || !committed || guess === null) return null;
    let lo: number;
    let hi: number;
    if (range) {
      ({ min: lo, max: hi } = range);
    } else {
      // From zero, with some room past the farther mark: how big the miss is next to the value.
      lo = Math.min(0, guess, answer) * 1.2;
      hi = Math.max(0, guess, answer) * 1.2;
      const gap = Math.abs(guess - answer);
      // A miss whose two marks would sit on top of each other gets a closer view.
      if (verdict === 'off' && gap < 0.06 * (hi - lo)) {
        lo = Math.min(guess, answer) - gap;
        hi = Math.max(guess, answer) + gap;
      }
      if (lo === hi) [lo, hi] = [lo - 1, hi + 1];
      [lo, hi] = scaleLinear().domain([lo, hi]).nice(4).domain();
    }
    const at = (value: number) => Math.min(1, Math.max(0, (value - lo) / (hi - lo))) * 100;
    const side = (x: number) => (x < 22 ? 'start' : x > 78 ? 'end' : 'middle');
    const you = at(guess);
    const actual = at(answer);
    return { lo, hi, you, actual, youSide: side(you), actualSide: side(actual) };
  });

  // ── Saved state (this tab only) ──────────────────────────
  const storageKey = $derived(`aio-predict:${id}`);

  function save() {
    try {
      sessionStorage.setItem(storageKey, JSON.stringify({ text, picked, committed }));
    } catch {
      // Storage may be unavailable (private mode): the exercise still works.
    }
  }

  onMount(() => {
    try {
      const raw = sessionStorage.getItem(storageKey);
      if (!raw) return;
      const saved = JSON.parse(raw) as Record<string, unknown>;
      if (choices) {
        const p = saved.picked;
        picked =
          typeof p === 'number' && Number.isInteger(p) && p >= 0 && p < choices.length ? p : null;
      } else if (typeof saved.text === 'string') {
        text = saved.text;
        if (range && problem === null) slid = snap(typed);
      }
      if (saved.committed === true && guess !== null) {
        committed = true;
        onreveal?.(guess, true);
      }
    } catch {
      // A broken entry is ignored.
    }
  });

  // ── Actions ──────────────────────────────────────────────
  function pick(i: number) {
    if (committed) return;
    picked = i;
    save();
  }

  function type(event: Event) {
    text = (event.currentTarget as HTMLInputElement).value;
    nagged = false;
    if (range && problem === null) slid = snap(typed);
    save();
  }

  /** Enter on something that cannot be locked in: say why (the button is disabled, so no submit happens). */
  function nag(event: KeyboardEvent) {
    if (event.key === 'Enter' && guess === null && text.trim() !== '') nagged = true;
  }

  function slide(value: number) {
    slid = value;
    text = String(toShown(value));
    nagged = false;
    save();
  }

  async function commit(event?: Event) {
    event?.preventDefault();
    if (committed) return;
    if (guess === null) return;
    committed = true;
    save();
    onreveal?.(guess, false);
    // The button that was pressed is gone: hand the focus to the one that replaced it.
    await tick();
    actionsEl?.querySelector('button')?.focus();
  }

  async function retry() {
    committed = false;
    picked = null;
    text = '';
    nagged = false;
    if (range) slid = snap((range.min + range.max) / 2);
    save();
    onreset?.();
    await tick();
    bodyEl?.querySelector('input')?.focus();
  }
</script>

{#snippet rich(value: string)}
  {#each richParts(value) as part, i (i)}{#if part.code}<code>
        {part.text}
      </code>{:else}{part.text}{/if}{/each}
{/snippet}

{#snippet nearly()}
  <svg class="nearly" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
    <circle cx="8" cy="8" r="6.25" fill="none" stroke="currentColor" stroke-width="1.5" />
    <path d="M8 1.75a6.25 6.25 0 0 0 0 12.5z" fill="currentColor" />
  </svg>
{/snippet}

<Shell
  {id}
  kind="Predict"
  {question}
  solved={committed}
  status={verdict === null ? 'open' : verdict === 'spot' ? 'correct' : 'incorrect'}
>
  <form
    id={formId}
    class="predict"
    bind:this={bodyEl}
    data-mode={choices ? 'choice' : 'number'}
    data-verdict={verdict ?? undefined}
    novalidate
    onsubmit={commit}
  >
    {#if choices}
      <fieldset disabled={committed}>
        <legend class="visually-hidden">Your prediction</legend>
        <div class="options">
          {#each choices as option, i (i)}
            <label
              class={[
                'option',
                picked === i && 'is-picked',
                committed && i === answer && 'is-actual',
              ]}
            >
              <input
                type="radio"
                name={uid}
                value={i}
                checked={picked === i}
                onchange={() => pick(i)}
              />
              <span class="letter" aria-hidden="true">{letter(i)}</span>
              <span class="text">{@render rich(option)}</span>
              {#if committed && picked === i && i === answer}
                <span class="tag"><Marks kind="right" /><span>your pick, correct</span></span>
              {:else if committed && picked === i}
                <span class="tag"><Marks kind="wrong" /><span>your pick</span></span>
              {:else if committed && i === answer}
                <span class="tag"><Marks kind="right" /><span>the answer</span></span>
              {/if}
            </label>
          {/each}
        </div>
      </fieldset>
    {:else}
      <div class={['entry', range && 'has-slider']}>
        {#if range}
          <div class="slide">
            <Slider
              label="Your prediction"
              value={slid}
              min={range.min}
              max={range.max}
              step={step ?? (range.max - range.min) / 100}
              format={(v) => (problem === null ? printFull(v) : 'not set')}
              disabled={committed}
              oninput={slide}
            />
            <p class="ends" aria-hidden="true">
              <span>{printFull(range.min)}</span><span>{printFull(range.max)}</span>
            </p>
          </div>
        {:else}
          <label class="label" for={fieldId}>Your prediction</label>
        {/if}
        <div class="typed">
          <input
            id={fieldId}
            class="field"
            type="text"
            inputmode="decimal"
            autocomplete="off"
            autocapitalize="off"
            spellcheck="false"
            enterkeyhint="done"
            aria-label={range ? 'Your prediction, as a number' : undefined}
            aria-invalid={showProblem ? 'true' : undefined}
            aria-describedby={showProblem ? hintId : undefined}
            value={text}
            disabled={committed}
            oninput={type}
            onkeydown={nag}
            onfocus={() => (focused = true)}
            onblur={() => (focused = false)}
          />
          {#if suffix}<span class="unit">{suffix.trim()}</span>{/if}
        </div>
        {#if showProblem}
          <p class="hint" id={hintId}>
            {#if problem === 'out-of-range' && range}
              Pick a value from {print(range.min)} to {printFull(range.max)}.
            {:else}
              Type a number, such as {pct ? '40' : baseDigits === 0 ? '12' : '0.5'}.
            {/if}
          </p>
        {/if}
      </div>
    {/if}
  </form>

  {#snippet actions()}
    <span class="swap" bind:this={actionsEl}>
      {#if committed}
        <Button variant="quiet" onclick={retry}>Try again</Button>
      {:else}
        <Button type="submit" form={formId} disabled={guess === null}>Lock in my prediction</Button>
      {/if}
    </span>
  {/snippet}

  {#snippet feedback()}
    {#if committed && guess !== null && verdict}
      {#if choices}
        <p class="line">
          <Marks kind={verdict === 'spot' ? 'right' : 'wrong'} />
          <span>
            {#if verdict === 'spot'}
              <strong>Spot on.</strong> You picked {letter(guess)}.
            {:else}
              <strong>Not this time.</strong> You picked {letter(guess)}. It is {letter(answer)}.
            {/if}
          </span>
        </p>
      {:else}
        <p class="line">
          {#if verdict === 'spot'}
            <Marks kind="right" />
          {:else if verdict === 'close'}
            {@render nearly()}
          {:else}
            <Marks kind="wrong" />
          {/if}
          <span>
            <strong>
              {verdict === 'spot'
                ? 'Spot on.'
                : verdict === 'close'
                  ? 'Close.'
                  : `Off by ${offBy}.`}
            </strong>
            You said {printFull(guess)}. It is {printTruth(answer)}.
          </span>
        </p>
        {#if track}
          <div
            class="compare"
            role="img"
            aria-label="A line from {printFull(track.lo)} to {printFull(
              track.hi,
            )}. Your prediction is at {printFull(guess)}, the actual value at {printTruth(answer)}."
          >
            <span class="end">{printShort(track.lo)}</span>
            <div class="track">
              <span
                class="gap"
                style:left="{Math.min(track.you, track.actual)}%"
                style:width="{Math.abs(track.you - track.actual)}%"
              ></span>
              <span class="pin is-you" data-side={track.youSide} style:left="{track.you}%">
                <span class="dot"></span>
                <span class="who">you <b>{printShort(guess)}</b></span>
              </span>
              <span class="pin is-actual" data-side={track.actualSide} style:left="{track.actual}%">
                <span class="dot"></span>
                <span class="who">
                  actual <b>{fixed(toShown(answer), baseDigits)}{pct ? '%' : ''}</b>
                </span>
              </span>
            </div>
            <span class="end">{printShort(track.hi)}</span>
          </div>
        {/if}
      {/if}
      <p>{@render rich(explain)}</p>
    {/if}
    {#if children}
      <!-- In the page from the start (it is the island's static content), but not shown and
           not read out until the learner has locked in. -->
      <div class="predict-reveal" hidden={!committed}>{@render children()}</div>
    {/if}
  {/snippet}
</Shell>

<style>
  .predict {
    margin: 0;
  }
  fieldset {
    margin: 0;
    padding: 0;
    border: 0;
    min-width: 0;
  }

  /* ── A number ─────────────────────────────────────────── */
  .entry {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-4);
  }
  .entry.has-slider {
    align-items: flex-start;
    gap: var(--sp-3) var(--sp-5);
  }
  .label {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .slide {
    flex: 1 1 14rem;
    min-width: 0;
    max-width: 24rem;
  }
  .ends {
    display: flex;
    justify-content: space-between;
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    line-height: 1.2;
    color: var(--text-3);
  }
  .typed {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
  }
  /* Next to the slider the field lines up with the slider's track, not with its label. */
  .has-slider .typed {
    padding-top: 0.5rem;
  }
  .field {
    width: 7.5rem;
    min-height: 2.75rem;
    padding: 0 var(--sp-3);
    border: 1px solid var(--text-2);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 1rem;
    font-variant-numeric: tabular-nums;
    font-weight: 600;
  }
  .field:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
    border-radius: var(--r-ctl);
  }
  .field[aria-invalid='true'] {
    border-style: dashed;
    border-color: var(--text);
  }
  .field:disabled {
    border-color: var(--line);
    background: transparent;
    opacity: 1;
    -webkit-text-fill-color: var(--text);
  }
  .unit {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .hint {
    flex: 1 0 100%;
    margin: 0;
    font-size: var(--fs-1);
    color: var(--text-2);
  }

  /* ── A choice: the same rows as Quiz ──────────────────── */
  .options {
    border-bottom: 1px solid var(--line);
  }
  .option {
    position: relative;
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    min-height: 3.25rem;
    padding: var(--sp-2) var(--sp-2);
    border-top: 1px solid var(--line);
    cursor: pointer;
    transition: background var(--t-fast) var(--ease);
  }
  fieldset:not(:disabled) .option:hover {
    background: color-mix(in oklab, var(--text) 6%, transparent);
  }
  fieldset:disabled .option {
    cursor: default;
  }
  /* The real radio stays in place (keyboard, screen readers) but is not drawn. */
  .option input {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    margin: 0;
    opacity: 0;
    cursor: inherit;
  }
  .option:has(input:focus-visible) {
    outline: var(--focus);
    outline-offset: -2px;
    border-radius: var(--r-page);
  }
  .letter {
    flex: none;
    display: grid;
    place-items: center;
    width: 1.75rem;
    height: 1.75rem;
    border: 1.5px solid var(--text-2);
    border-radius: 50%;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    line-height: 1;
    color: var(--text-2);
    transition:
      background var(--t-fast) var(--ease),
      color var(--t-fast) var(--ease);
  }
  .is-picked .letter {
    background: var(--text);
    border-color: var(--text);
    color: var(--surface);
  }
  .text {
    flex: 1 1 auto;
    min-width: 0;
    padding-block: var(--sp-1);
  }
  .is-actual .text {
    font-weight: 600;
  }
  .tag {
    flex: none;
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
    white-space: nowrap;
  }

  /* ── After locking in ─────────────────────────────────── */
  .line {
    display: flex;
    align-items: flex-start;
    gap: 0.5em;
  }
  .line > :global(svg) {
    margin-top: 0.25rem;
  }
  .nearly {
    flex: none;
    color: var(--text-2);
  }

  /* Guess and truth on one line. Both are ink: the shape and the side tell them apart. */
  .compare {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto;
    align-items: center;
    gap: var(--sp-3);
    max-width: 30rem;
    margin-top: var(--sp-2);
    padding-block: 1.9rem;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    line-height: 1.2;
  }
  .end {
    color: var(--text-3);
  }
  .track {
    position: relative;
    height: 2px;
    border-radius: 1px;
    background: var(--line);
  }
  /* Ticks at both ends of the line. */
  .track::before,
  .track::after {
    content: '';
    position: absolute;
    top: -4px;
    width: 1px;
    height: 10px;
    background: var(--text-3);
  }
  .track::before {
    left: 0;
  }
  .track::after {
    right: 0;
  }
  .gap {
    position: absolute;
    top: 0;
    height: 2px;
    background: var(--text);
  }
  .pin {
    position: absolute;
    top: 1px;
    width: 0;
    height: 0;
  }
  .dot {
    position: absolute;
    left: -7px;
    top: -7px;
    width: 14px;
    height: 14px;
    border-radius: 50%;
    border: 2px solid var(--text);
    background: var(--surface);
  }
  .is-actual .dot {
    left: -6px;
    top: -6px;
    width: 12px;
    height: 12px;
    border-radius: 1px;
    border: 0;
    background: var(--text);
    outline: 2px solid var(--surface);
    transform: rotate(45deg);
  }
  .who {
    position: absolute;
    left: 0;
    white-space: nowrap;
    color: var(--text-2);
    transform: translateX(-50%);
  }
  .who b {
    color: var(--text);
    font-weight: 600;
  }
  .is-you .who {
    bottom: 13px;
  }
  .is-actual .who {
    top: 14px;
  }
  .pin[data-side='start'] .who {
    left: -8px;
    transform: none;
  }
  .pin[data-side='end'] .who {
    left: auto;
    right: -8px;
    transform: none;
  }

  /* The lesson's own content, shown after the explanation. */
  .predict-reveal {
    margin-top: var(--sp-4);
    padding-top: var(--sp-4);
    border-top: 1px solid var(--line);
  }
  .predict-reveal.predict-reveal :global(p + p) {
    margin-top: var(--sp-3);
  }
  /* Shell gives a feedback block with anything in it a top margin. Until the learner
     locks in, ours holds only the hidden reveal, which must not take up room. */
  :global(.exercise-shell .feedback:not(:has(> :not([hidden])))) {
    margin-top: 0;
  }

  .swap {
    display: contents;
  }

  @media (max-width: 26rem) {
    .tag span {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }
  }
</style>
