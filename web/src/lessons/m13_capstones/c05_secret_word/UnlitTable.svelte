<!--
  The star piece: recorded matches of Unlit, replayed on a small 3D island.

  Four language-model agents say a clue each, twice, then vote, then the lanterns open.
  With "See inside" off you are a fifth person at the fire and are asked to name the
  unlit before the vote. With it on, every agent's private context can be read.

  The picture is a function of the timeline, so the scene can be played, stepped,
  scrubbed and captured (Island.svelte draws it).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Scene, Timeline, Toggle, isCapturing, prefersReducedMotion } from '@kit';
  import { loadData } from '@core/data';
  import { clamp } from '@core/math';
  import Inspector from './Inspector.svelte';
  import Island from './Island.svelte';
  import {
    CLUE_AT,
    ENDING,
    ENDINGS,
    REVEAL,
    STEP_LABELS,
    STEPS,
    VOTE,
    frameAt,
    guessTurn,
    mostVoted,
    roleOf,
    type Match,
    type MatchesFile,
  } from './replay';

  const LESSON = 'm13_capstones/c05_secret_word';
  const SECONDS_PER_STEP = 3;

  let file = $state.raw<MatchesFile | null>(null);
  let matchIndex = $state(0);
  let xray = $state(false);
  let chosen = $state('');
  let guesses = $state<Record<string, string>>({});
  let asking = $state(false);
  let drawn = $state(false);

  const tl = new Timeline({ duration: STEPS * SECONDS_PER_STEP, steps: STEP_LABELS });

  onMount(async () => {
    xray = isCapturing();
    file = await loadData<MatchesFile>(LESSON, 'matches');
  });

  const match = $derived<Match | null>(file?.matches[matchIndex] ?? null);
  const players = $derived(match?.setup.players ?? file?.players ?? []);
  // With reduced motion the scene jumps from step to step, so a step is drawn finished.
  const settled = $derived(
    prefersReducedMotion() && !isCapturing() && !tl.playing && tl.step > 0 && tl.stepT < 1e-6,
  );
  const stepT = $derived(tl.atEnd || settled ? 1 : tl.stepT);
  const frame = $derived(match ? frameAt(match, tl.step, stepT) : null);
  const opened = $derived(xray || (frame?.revealed ?? false));
  // Follow whoever is speaking until the viewer picks someone.
  const person = $derived(chosen || (frame?.speaking?.player ?? match?.setup.unlit ?? ''));
  const myGuess = $derived(match ? (guesses[match.id] ?? null) : null);

  const said = $derived(
    Object.fromEntries((frame?.clues ?? []).map((clue) => [clue.player, clue.word])),
  );
  const roles = $derived(
    match && opened
      ? Object.fromEntries(players.map((name) => [name, roleOf(match, name)] as const))
      : null,
  );
  // With the switch on the lanterns are open from the start; otherwise they open at the reveal.
  const open = $derived(xray ? 1 : tl.step === REVEAL ? clamp(stepT * 2.5, 0, 1) : 1);
  const thoughts = $derived.by(() => {
    const out: Record<string, string> = {};
    if (!match || !frame || !xray || tl.step >= VOTE) return out;
    for (const [name, index] of Object.entries(frame.latest)) {
      const turn = match.turns[index];
      if (turn.belief) out[name] = `thinks: ${turn.belief}`;
      else if (turn.suspect) out[name] = `suspects ${turn.suspect}`;
    }
    return out;
  });

  // ── The guess: pause before the vote and ask the viewer ──
  $effect(() => {
    if (!match || xray || myGuess || isCapturing()) return;
    // Reached by playing, or by stepping, which lands on the first instant of the vote.
    if (tl.step === VOTE && (tl.playing || tl.stepT < 1e-6)) {
      tl.pause();
      tl.seek(VOTE * SECONDS_PER_STEP - 0.001);
      asking = true;
    }
  });
  $effect(() => {
    // Leaving the moment before the vote any other way closes the question.
    if (asking && (tl.step !== VOTE - 1 || xray)) asking = false;
  });

  function answer(name: string | null) {
    if (match) guesses[match.id] = name ?? '-';
    asking = false;
    tl.seek(VOTE * SECONDS_PER_STEP);
    if (!prefersReducedMotion()) tl.play();
  }

  function pickMatch(index: number) {
    matchIndex = index;
    chosen = '';
    asking = false;
    tl.reset();
  }

  function reset() {
    guesses = {};
    xray = false;
    pickMatch(0);
  }

  /** The first turn, when the unlit has it: it then knows neither the word nor a clue. */
  const blind = $derived(
    match && match.turns[0]?.player === match.setup.unlit ? match.turns[0] : null,
  );
  /** Said with the first clue. With the lanterns shut it must not tell who is unlit. */
  const opening = $derived.by(() => {
    if (!match || tl.step !== 1) return '';
    if (!xray) return 'Whoever opens has heard no clue. An unlit here has to guess.';
    return blind?.belief
      ? `It is unlit and has heard no clue: it guessed “${blind.belief}” from the eight words alone.`
      : '';
  });

  const lastGuess = $derived(match ? guessTurn(match) : null);
  const guessed = $derived(myGuess && myGuess !== '-' ? myGuess : null);
  const verdict = $derived.by(() => {
    if (!match || !guessed) return '';
    const right = guessed === match.setup.unlit;
    const tableRight = mostVoted(match.tally) === match.setup.unlit;
    if (right)
      return tableRight
        ? 'You found the unlit, and so did they.'
        : 'You found the unlit. They did not.';
    return tableRight
      ? `You said ${guessed}. The agents got this one.`
      : `You said ${guessed}. The agents missed it too.`;
  });
  const score = $derived.by(() => {
    const played = (file?.matches ?? []).filter(
      (m) => (guesses[m.id] ?? '-') !== '-' && (m.id !== match?.id || frame?.revealed),
    );
    if (played.length === 0) return null;
    return {
      you: played.filter((m) => guesses[m.id] === m.setup.unlit).length,
      they: played.filter((m) => mostVoted(m.tally) === m.setup.unlit).length,
      of: played.length,
    };
  });
  const label = $derived.by(() => {
    if (!match || !frame) return 'Four players around a fire. Loading a recorded match.';
    const clues = frame.clues.map((clue) => `${clue.player} said ${clue.word}`).join(', ');
    const votes = Object.entries(frame.votes)
      .map(([voter, target]) => `${voter} votes ${target}`)
      .join(', ');
    return [
      `Four players around a fire: ${players.join(', ')}. Topic: ${match.setup.topic}.`,
      clues ? `Clues so far: ${clues}.` : 'No clues yet.',
      votes ? `Votes: ${votes}.` : '',
      opened ? `The unlit is ${match.setup.unlit}.` : '',
    ].join(' ');
  });
</script>

<Piece
  id="unlit-table"
  title="Unlit: four agents, one secret word"
  data="real"
  prompt="Press play, read the clues, and name the unlit before the agents vote."
  source="lessons/m13_capstones/c05_secret_word/record.py"
  grid={false}
  onreset={reset}
>
  <div class="layout">
    <Scene timeline={tl} ready={match !== null && drawn} speeds>
      {#snippet children()}
        <p class="words">
          <span class="topic">{match?.setup.topic ?? 'Loading…'}</span>
          {#each match?.setup.candidates ?? [] as word (word)}
            <span class="word" class:is-secret={opened && word === match?.setup.secret}>
              {word}{#if opened && word === match?.setup.secret}<span class="hidden">
                  , the secret word
                </span>{/if}
            </span>
          {/each}
        </p>
        <Island
          {players}
          t={tl.t}
          {said}
          {thoughts}
          {roles}
          {open}
          votes={frame?.votes ?? {}}
          speaker={frame?.speaking?.player ?? null}
          speakT={stepT}
          selected={xray ? person : null}
          onselect={(name) => {
            chosen = name;
            xray = true;
          }}
          {label}
          bind:ready={drawn}
        >
          {#if asking}
            <div class="ask" role="group" aria-label="Your guess">
              <p>Eight clues are in. Who never knew the word?</p>
              <div class="buttons">
                {#each players as name (name)}
                  <Button onclick={() => answer(name)}>{name}</Button>
                {/each}
                <Button variant="quiet" onclick={() => answer(null)}>Skip</Button>
              </div>
            </div>
          {/if}
        </Island>
      {/snippet}

      {#snippet caption()}
        {#if match && frame}
          {#if tl.step === 0}
            The Keeper deals: three players are told which of the eight words is the secret, one is
            told nothing. They speak in this order: {match.setup.order.join(', ')}.
          {:else if frame.speaking}
            Round {frame.speaking.round}: {frame.speaking.player}
            {#if stepT < CLUE_AT}thinks of a clue.{:else}says “{frame.speaking.clue}”. {opening}{/if}
          {:else if tl.step === VOTE}
            Each player names who it thinks is unlit. No one sees another vote first.
          {:else if tl.step === REVEAL}
            The lanterns open. {match.setup.unlit} was the unlit{match.caught
              ? ' and is caught.'
              : ', and the vote missed.'}
            {verdict}
          {:else if tl.step === ENDING}
            {#if lastGuess}{match.setup.unlit} guesses “{lastGuess.guess}”; the word was “{match
                .setup.secret}”.{/if}
            {ENDINGS[match.outcome]}
          {/if}
        {/if}
      {/snippet}
    </Scene>

    <section class="side" aria-label={xray ? `Inside ${person}` : 'What everyone heard'}>
      {#if !match || !frame}
        <p class="muted">Loading the recorded matches…</p>
      {:else if xray}
        <Inspector
          {match}
          {person}
          turnIndex={frame.latest[person] ?? -1}
          onselect={(name) => (chosen = name)}
        />
      {:else}
        <h4>What everyone heard</h4>
        <table>
          <thead>
            <tr>
              <th scope="col">player</th><th scope="col">round 1</th><th scope="col">round 2</th><th
                scope="col"
              >
                vote
              </th>
            </tr>
          </thead>
          <tbody>
            {#each match.setup.order as name (name)}
              {@const own = frame.clues.filter((clue) => clue.player === name)}
              <tr>
                <th scope="row">{name}</th>
                <td class:is-said={own[0]}>{own[0]?.word ?? '–'}</td>
                <td class:is-said={own[1]}>{own[1]?.word ?? '–'}</td>
                <td class="ballot" class:is-said={frame.votes[name]}>{frame.votes[name] ?? '–'}</td>
              </tr>
            {/each}
          </tbody>
        </table>
        {#if frame.revealed}
          <p class="result">
            The secret word was “{match.setup.secret}”. {match.setup.unlit} never knew it.
          </p>
          {#if blind?.belief}
            <p class="result">
              {blind.player} spoke first, before any clue. It guessed “{blind.belief}” from the
              eight words and said “{blind.clue}”. {#if blind.belief === match.setup.secret}The
                guess was right, but nobody told it: read “A right guess is not always a leak”
                below.{/if}
            </p>
          {/if}
          {#if frame.ended}<p class="result">{ENDINGS[match.outcome]}</p>{/if}
          {#if verdict}<p class="result">{verdict}</p>{/if}
          <Button onclick={() => ((xray = true), tl.goToStep(1))}>See what each agent knew</Button>
        {:else}
          <p class="muted">
            This table is all they hear from each other. Each agent also has a private context,
            which the others never see. “See inside” opens it.
          </p>
        {/if}
      {/if}
    </section>
  </div>

  {#snippet controls()}
    <label class="pick">
      <span>Match</span>
      <select value={matchIndex} onchange={(event) => pickMatch(Number(event.currentTarget.value))}>
        {#each file?.matches ?? [] as m, i (m.id)}
          <option value={i}>{i + 1}. {m.setup.topic}</option>
        {/each}
      </select>
    </label>
    <Toggle label="See inside the agents" bind:checked={xray} />
    <span class="note">
      {#if score}
        Unlit found: you {score.you} of {score.of}, the agents {score.they} of {score.of}
      {:else}
        Recorded: every line was written by {file?.model.replace('-Q4_K_M', '') ?? 'the model'}
      {/if}
    </span>
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .words {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-1);
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--text);
  }
  .topic {
    margin-right: var(--sp-2);
    color: var(--text-2);
  }
  .word {
    padding: 0 0.45em;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  .word.is-secret {
    border-color: var(--c-token);
    box-shadow: inset 0 -2px 0 var(--c-token);
    font-weight: 600;
  }

  .ask {
    position: absolute;
    left: 50%;
    bottom: var(--sp-3);
    transform: translateX(-50%);
    width: min(94%, 27rem);
    padding: var(--sp-3);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--inst-panel);
    text-align: center;
    cursor: default;
  }
  .ask p {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.4;
    color: var(--text);
  }
  .buttons {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: var(--sp-2);
  }

  .side {
    min-width: 0;
    display: flex;
    flex-direction: column;
    align-items: stretch;
    gap: var(--sp-2);
    font-size: var(--fs-0);
  }
  h4 {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 400;
    color: var(--text-2);
  }
  table {
    width: 100%;
    margin: 0;
    border-collapse: collapse;
    font-size: var(--fs-0);
  }
  th,
  td {
    height: 2.1rem;
    vertical-align: middle;
    padding: 0 var(--sp-2) 0 0;
    border: 0;
    border-bottom: 1px solid var(--line);
    text-align: left;
    font-weight: 400;
    color: var(--text-2);
    background: none;
  }
  thead th {
    font-size: var(--fs-00);
  }
  td {
    color: var(--text);
    font-weight: 600;
  }
  .is-said::before {
    content: '';
    display: inline-block;
    width: 0.5rem;
    height: 0.5rem;
    margin-right: 0.4em;
    border-radius: 2px;
    background: var(--c-token);
  }
  .ballot.is-said::before {
    border-radius: 50%;
    background: var(--c-prob);
  }
  .muted,
  .result {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text-2);
  }
  .result {
    color: var(--text);
  }

  .pick {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
    color: var(--text-2);
  }
  select {
    min-height: 2rem;
    max-width: 15rem;
    padding: 0 var(--sp-2);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font: inherit;
  }
  select:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .note {
    align-self: center;
    color: var(--text-2);
    font-size: var(--fs-00);
  }
  .hidden {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }

  @media (max-width: 760px) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-4);
    }
  }
</style>
