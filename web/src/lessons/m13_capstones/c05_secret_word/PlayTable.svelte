<!--
  Take a seat: one live game of Unlit against three association bots.

  The bots and the rules run in the browser (live.ts, checked against the Python ones).
  The side panel shows the trade-off the game is about, in numbers: how well a clue fits
  the secret word, and how much it would tell a listener who does not know it.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    BarList,
    Button,
    Goal,
    Piece,
    Scene,
    Segmented,
    Timeline,
    Toggle,
    prefersReducedMotion,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { clamp } from '@core/math';
  import { createRng, randInt } from '@core/rng';
  import Island from './Island.svelte';
  import {
    advance,
    asMatch,
    beliefFrom,
    legalRows,
    needOf,
    newGame,
    weigh,
    type Game,
    type LiveFile,
  } from './live';
  import { ENDING, ENDINGS, REVEAL, STEP_LABELS, STEPS, VOTE, frameAt, roleOf } from './replay';

  const LESSON = 'm13_capstones/c05_secret_word';
  const SECONDS = 1.5; // per step
  const ME = 'You';

  let live = $state.raw<LiveFile | null>(null);
  let game = $state.raw<Game | null>(null);
  let seed = $state(1);
  let lantern = $state<'random' | 'lit' | 'unlit'>('lit');
  let pick = $state<number | null>(null);
  let showBelief = $state(true);
  let drawn = $state(false);
  let record = $state<Record<number, boolean>>({});

  const tl = new Timeline({ duration: STEPS * SECONDS, steps: STEP_LABELS });

  onMount(async () => {
    live = await loadData<LiveFile>(LESSON, 'live');
    deal();
  });

  function deal() {
    if (!live) return;
    const rng = createRng(4000 + seed);
    const pack = live.packs[randInt(rng, 0, live.packs.length)];
    const players = [ME, ...live.players.slice(1)];
    const secret = pack.candidates[randInt(rng, 0, pack.candidates.length)];
    const other = players[randInt(rng, 1, players.length)];
    const unlit =
      lantern === 'unlit' ? ME : lantern === 'lit' ? other : players[randInt(rng, 0, 4)];
    const first = randInt(rng, 0, 4);
    const order = players.map((_, i) => players[(first + i) % 4]);
    game = advance(newGame({ pack, secret, players, unlit, order }), live, ME);
    pick = null;
    tl.reset();
  }

  const match = $derived(game ? asMatch(game) : null);
  const need = $derived(game ? needOf(game, ME) : null);
  // The scene may run up to the first step whose content does not exist yet.
  const stopStep = $derived(
    !game
      ? 0
      : need === 'clue'
        ? 1 + game.clues.length
        : need === 'vote'
          ? VOTE
          : need === 'guess'
            ? ENDING
            : STEPS,
  );
  const stopT = $derived(stopStep >= STEPS ? tl.duration : stopStep * SECONDS - 0.001);
  $effect(() => {
    if (tl.t > stopT) {
      tl.pause();
      tl.seek(stopT);
    }
  });
  /** True when the scene has caught up with the game and it is your move. */
  const asking = $derived(need !== null && tl.t >= stopT - 0.01);

  function go(next: Game) {
    if (!live) return;
    const from = stopStep;
    game = advance(next, live, ME);
    pick = null;
    tl.seek(from * SECONDS);
    if (needOf(game, ME) === null) record[seed] = iWon(game);
    if (prefersReducedMotion()) tl.seek(stopT);
    else tl.play();
  }
  function say() {
    if (!game || pick === null) return;
    go({
      ...game,
      clues: [...game.clues, { player: ME, word: game.setup.pack.clues[pick], note: '' }],
    });
  }
  const vote = (target: string) => game && go({ ...game, votes: { [ME]: target } });
  const guess = (word: string) => game && go({ ...game, guess: word });

  function iWon(g: Game): boolean {
    const litWon = asMatch(g).outcome === 'lit_win';
    return g.setup.unlit === ME ? !litWon : litWon;
  }

  function start() {
    if (prefersReducedMotion()) tl.seek(stopT);
    else tl.play();
  }
  /** Always a new seed: the same deal with another lantern would show the unlit the word. */
  function dealAgain() {
    seed += 1;
    deal();
    start();
  }
  function reset() {
    seed = 1;
    lantern = 'lit';
    showBelief = true;
    record = {};
    deal();
  }

  // ── What is on show ──
  const stepT = $derived(tl.atEnd ? 1 : tl.stepT);
  const frame = $derived(match ? frameAt(match, tl.step, stepT) : null);
  const players = $derived(match?.setup.players ?? [ME, 'Bramble', 'Sorrel', 'Tock']);
  const iAmLit = $derived(game ? game.setup.unlit !== ME : true);
  // While you are choosing your last guess the table must not show the answer.
  const known = $derived(
    game !== null && (iAmLit || (Boolean(frame?.revealed) && need !== 'guess')),
  );
  const said = $derived(Object.fromEntries((frame?.clues ?? []).map((c) => [c.player, c.word])));
  const roles = $derived(
    match && frame?.revealed
      ? Object.fromEntries(players.map((name) => [name, roleOf(match, name)] as const))
      : null,
  );
  const tau = $derived(live?.belief_temperature ?? 0.1);
  const heard = $derived((frame?.clues ?? []).map(({ player, word }) => ({ player, word })));
  const now = $derived(game ? beliefFrom(game.setup.pack, heard, tau) : []);
  const after = $derived(
    game && pick !== null && asking && need === 'clue'
      ? beliefFrom(
          game.setup.pack,
          [...heard, { player: ME, word: game.setup.pack.clues[pick] }],
          tau,
        )
      : null,
  );
  const bars = $derived(
    (game?.setup.pack.candidates ?? []).map((label, i) => ({
      label,
      value: (after ?? now)[i] ?? 0,
    })),
  );
  const choices = $derived(
    game && need === 'clue'
      ? legalRows(game.setup.pack, game.clues).map((row) => ({
          row,
          word: game!.setup.pack.clues[row],
        }))
      : [],
  );
  const picked = $derived(
    game && pick !== null ? weigh(game.setup.pack, game.clues, pick, game.setup.secret, tau) : null,
  );
  // The match on screen counts once its ending has been shown, not before.
  const results = $derived(
    Object.entries(record).filter(([id]) => Number(id) !== seed || tl.step >= ENDING),
  );
  /** You were the unlit, and the ending on screen is yours. */
  const bluffed = $derived(
    game !== null && !iAmLit && tl.step >= ENDING && need === null && iWon(game),
  );
  const wins = $derived(results.filter(([, won]) => won).length);
  const played = $derived(results.length);
  const label = $derived(
    `You and three bots around a fire. ${heard.map((c) => `${c.player} said ${c.word}`).join(', ') || 'No clues yet'}.`,
  );
</script>

<Piece
  id="unlit-play"
  title="Take a seat at the fire"
  data="real"
  prompt="Press play. On your turn, pick a word and watch how much it would give away before you say it."
  source="lessons/m13_capstones/c05_secret_word/bots.py"
  grid={false}
  onreset={reset}
>
  <div class="layout">
    <Scene timeline={tl} ready={game !== null && drawn}>
      {#snippet children()}
        <p class="words">
          <span class="topic">{match?.setup.topic ?? 'Loading…'}</span>
          {#each match?.setup.candidates ?? [] as word (word)}
            <span class="word" class:is-secret={known && word === match?.setup.secret}>{word}</span>
          {/each}
        </p>
        <Island
          {players}
          t={tl.t}
          {said}
          {roles}
          open={tl.step === REVEAL ? clamp(stepT * 2.5, 0, 1) : 1}
          votes={frame?.votes ?? {}}
          speaker={frame?.speaking?.player ?? null}
          speakT={stepT}
          selected={asking && need === 'clue' ? ME : null}
          {label}
          bind:ready={drawn}
        />
      {/snippet}
      {#snippet caption()}
        {#if asking}
          {need === 'clue'
            ? 'Your turn to say one word.'
            : need === 'vote'
              ? 'Your vote. Who never knew the word?'
              : 'You are caught. One guess can still win it.'}
        {:else if frame && match}
          {#if tl.step === 0}
            The Keeper deals. {iAmLit
              ? `You are lit: the secret word is “${match.setup.secret}”.`
              : 'You are unlit: you were not told the word.'}
          {:else if frame.speaking}
            {frame.speaking.player === ME ? 'You say' : `${frame.speaking.player} says`} “{frame
              .speaking.clue}”.
          {:else if tl.step === VOTE}
            Everyone votes at the same time.
          {:else if tl.step === REVEAL}
            {match.setup.unlit === ME ? 'You were' : `${match.setup.unlit} was`} the unlit{match.caught
              ? ' and got caught.'
              : ', and got away.'}
          {:else}
            {ENDINGS[match.outcome]}
          {/if}
        {/if}
      {/snippet}
    </Scene>

    <section class="side" aria-label="Your hand">
      {#if game && match}
        <p class="card" class:is-lit={iAmLit}>
          {#if iAmLit}
            You are <b>lit</b>. The secret word is <b>{match.setup.secret}</b>. Prove you know it
            without handing it to the unlit.
          {:else}
            You are <b>unlit</b>. Work out the word from the others’ clues, and sound as if you
            knew.
          {/if}
        </p>

        {#if asking && need === 'clue'}
          <div class="choices" role="group" aria-label="Words you can say">
            {#each choices as choice (choice.row)}
              <button
                type="button"
                aria-pressed={pick === choice.row}
                onclick={() => (pick = choice.row)}
              >
                {choice.word}
              </button>
            {/each}
          </div>
          <div class="say">
            <Button onclick={say} disabled={pick === null}>
              {pick === null ? 'Pick a word' : `Say “${game.setup.pack.clues[pick]}”`}
            </Button>
            {#if picked && iAmLit}
              <span>fits {fmt(picked.fit)}, tells a listener {fmtPct(picked.leak, 0)}</span>
            {/if}
          </div>
        {:else if asking && need === 'vote'}
          <div class="say">
            {#each players.filter((name) => name !== ME) as name (name)}
              <Button onclick={() => vote(name)}>{name}</Button>
            {/each}
          </div>
        {:else if asking && need === 'guess'}
          <div class="say">
            {#each match.setup.candidates as word (word)}
              <Button variant="quiet" onclick={() => guess(word)}>{word}</Button>
            {/each}
          </div>
        {:else if frame?.ended}
          <p class="result">
            <b>{iWon(game) ? 'You win.' : 'You lose.'}</b>
            {ENDINGS[match.outcome]}
          </p>
          <ul class="notes">
            {#each players.filter((name) => name !== ME) as name (name)}
              <li><b>{name}</b> {game.notes[name]?.replace('You’s', 'your')}</li>
            {/each}
          </ul>
          <Button onclick={dealAgain}>Deal again</Button>
        {/if}

        {#if showBelief}
          <h4>
            What a listener would believe{after ? ` after “${game.setup.pack.clues[pick!]}”` : ''}
          </h4>
          <BarList
            label="Probability of each word being the secret, from the clues alone"
            items={bars}
            kind="prob"
            max={1}
            compare={after ? now : undefined}
            compareLabel="now"
          />
        {/if}
      {/if}
    </section>
  </div>

  {#snippet readout()}
    <Goal
      id="win-as-the-unlit"
      label="Switch your lantern to Unlit and win a match."
      met={bluffed}
      success="You bluffed three players with nothing but their own clues."
    />
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="Your lantern"
      options={[
        { value: 'lit', label: 'Lit' },
        { value: 'unlit', label: 'Unlit' },
        { value: 'random', label: 'Random' },
      ]}
      bind:value={lantern}
      onchange={dealAgain}
    />
    <Toggle label="Show what a listener believes" bind:checked={showBelief} />
    <Button variant="quiet" onclick={dealAgain}>New deal</Button>
    {#if played > 0}<span class="score">Won {wins} of {played}</span>{/if}
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr);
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
  .side {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    font-size: var(--fs-0);
  }
  .card,
  .result {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text);
  }
  .card {
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-left: 3px solid var(--text-3);
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
  }
  .card.is-lit {
    border-left-color: var(--c-token);
  }
  .choices {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1);
    max-height: 12.5rem;
    overflow-y: auto;
    padding: 2px;
  }
  .choices button {
    min-height: 1.75rem;
    padding: 0 0.55em;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    color: var(--text);
    font: inherit;
    cursor: pointer;
  }
  .choices button[aria-pressed='true'] {
    background: var(--text);
    color: var(--surface);
    font-weight: 600;
  }
  .choices button:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .say {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2);
    color: var(--text-2);
  }
  h4 {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 400;
    color: var(--text-2);
  }
  .notes {
    margin: 0;
    padding: 0;
    list-style: none;
    color: var(--text-2);
    line-height: 1.5;
  }
  .notes b {
    color: var(--text);
  }
  .score {
    align-self: center;
    color: var(--text);
  }
  @media (max-width: 760px) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-4);
    }
  }
</style>
