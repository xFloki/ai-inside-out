<!--
  The star piece: recorded matches of Unlit, replayed on a small 3D island.

  Four language-model agents sit around a fire. Step by step they say a clue, then
  vote, then the lanterns open. With "See inside" off you watch as a fifth person at
  the fire and are asked to name the unlit before the vote. With it on, every agent
  can be opened: the paragraph only it was given, the last thing it read, and its
  answer split into what stayed private and what was said out loud.

  The picture is a function of the timeline, so the scene can be played, stepped,
  scrubbed and captured. Three.js is loaded only when this component mounts.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Toggle,
    Button,
    Timeline,
    ElementSize,
    readToken,
    kindColor,
    onThemeChange,
    isCapturing,
    prefersReducedMotion,
  } from '@kit';
  import { loadData } from '@core/data';
  import { clamp, easeInOut } from '@core/math';
  import {
    CLUE_AT,
    ENDING,
    ENDINGS,
    FIRST_CLUE,
    REVEAL,
    STEP_LABELS,
    STEPS,
    VOTE,
    contextOf,
    frameAt,
    guessTurn,
    isPublicLine,
    mostVoted,
    replyLines,
    roleOf,
    splitSystemPrompt,
    type Match,
    type MatchesFile,
  } from './replay';
  import type { Palette, Projection, World } from './world';

  const LESSON = 'm13_capstones/c05_secret_word';
  const SECONDS_PER_STEP = 3;

  let file = $state<MatchesFile | null>(null);
  let matchIndex = $state(0);
  let xray = $state(false);
  let selected = $state('');
  let guesses = $state<Record<string, string>>({});
  let asking = $state(false);
  let azimuth = $state(0);
  let showAll = $state(false);

  const tl = new Timeline({ duration: STEPS * SECONDS_PER_STEP, steps: STEP_LABELS });
  const box = new ElementSize(640, 420);

  let canvas: HTMLCanvasElement | undefined = $state();
  let world: World | null = $state(null);
  let flat = $state(false); // no WebGL: show the table as a flat plan instead
  let theme = $state(0);
  let projection = $state<Projection | null>(null);

  const match = $derived<Match | null>(file?.matches[matchIndex] ?? null);
  const ready = $derived(match !== null && (world !== null || flat));
  const players = $derived(match?.setup.players ?? []);
  const frame = $derived(match ? frameAt(match, tl.step, tl.atEnd ? 1 : tl.stepT) : null);
  const opened = $derived(xray || (frame?.revealed ?? false));
  const myGuess = $derived(match ? (guesses[match.id] ?? null) : null);
  const person = $derived(selected || match?.setup.order[0] || '');

  onMount(() => {
    let disposed = false;
    const stopTheme = onThemeChange(() => (theme += 1));
    xray = isCapturing();
    (async () => {
      const [loaded, three] = await Promise.all([
        loadData<MatchesFile>(LESSON, 'matches'),
        import('./world'),
      ]);
      if (disposed) return;
      file = loaded;
      if (canvas && three.hasWebGL()) {
        try {
          world = new three.World(canvas, palette(canvas));
        } catch {
          flat = true;
        }
      } else {
        flat = true;
      }
    })();
    return () => {
      disposed = true;
      stopTheme();
      world?.dispose();
    };
  });

  function palette(element: Element): Palette {
    return {
      ground: readToken(element, '--inst-raised'),
      rock: readToken(element, '--inst-edge'),
      body: readToken(element, '--inst-ink-2'),
      dark: readToken(element, '--inst-bg'),
      light: readToken(element, '--inst-ink'),
      dim: readToken(element, '--inst-ink-3'),
      token: kindColor(element, 'token'),
    };
  }

  // ── The picture: one draw per change of anything it depends on ──
  const stageHeight = $derived(clamp(Math.round(box.width * 0.68), 250, 440));

  $effect(() => {
    void theme;
    if (world && canvas) world.setPalette(palette(canvas));
  });

  $effect(() => {
    if (!match || !frame) return;
    const speaker = frame.speaking?.player;
    const rise = frame.speaking ? clamp(tl.stepT / CLUE_AT, 0, 1) : 0;
    const keepers = players.map((name) => ({
      hop: name === speaker ? rise : 0,
      lean: name === speaker ? easeInOut(clamp(tl.stepT * 2.5, 0, 1)) : 0,
      lantern: !opened ? ('shut' as const) : roleOf(match, name) === 'lit' ? ('lit' as const) : ('dark' as const),
      selected: xray && name === person,
    }));
    void theme;
    if (world) {
      world.resize(box.width, stageHeight, window.devicePixelRatio || 1);
      projection = world.draw({ t: tl.t, keepers, azimuth });
    } else if (flat) {
      projection = flatProjection(box.width, stageHeight);
    }
  });

  /** Positions for the flat plan shown when WebGL is not available. */
  function flatProjection(width: number, height: number): Projection {
    const xs = [0.2, 0.36, 0.64, 0.8];
    const ys = [0.74, 0.4, 0.4, 0.74];
    const at = (i: number, dy: number) => ({ x: xs[i] * width, y: ys[i] * height + dy });
    return {
      heads: xs.map((_, i) => at(i, -34)),
      feet: xs.map((_, i) => at(i, 26)),
      lanterns: xs.map((_, i) => at(i, 0)),
      fire: { x: width / 2, y: height * 0.62 },
    };
  }

  // ── The guess: pause before the vote and ask the viewer ──
  $effect(() => {
    if (!match || !tl.playing || xray || myGuess || isCapturing()) return;
    if (tl.step >= VOTE && tl.step < REVEAL) {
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
    if (match && name) guesses[match.id] = name;
    asking = false;
    tl.seek(VOTE * SECONDS_PER_STEP);
    if (!prefersReducedMotion()) tl.play();
  }

  function pickMatch(index: number) {
    matchIndex = index;
    selected = '';
    asking = false;
    showAll = false;
    tl.reset();
  }

  function reset() {
    guesses = {};
    xray = false;
    azimuth = 0;
    pickMatch(0);
  }

  // ── Dragging turns the island ──
  let dragFrom: { x: number; azimuth: number } | null = null;
  function onDragStart(event: PointerEvent) {
    if ((event.target as Element).closest('button')) return;
    dragFrom = { x: event.clientX, azimuth };
    (event.currentTarget as Element).setPointerCapture(event.pointerId);
  }
  function onDragMove(event: PointerEvent) {
    if (dragFrom) azimuth = clamp(dragFrom.azimuth - (event.clientX - dragFrom.x) * 0.006, -0.9, 0.9);
  }

  // ── What the inspector shows for the selected player ──
  const turnIndex = $derived(frame && person in frame.latest ? frame.latest[person] : -1);
  const turn = $derived(match && turnIndex >= 0 ? match.turns[turnIndex] : null);
  const context = $derived(match && turnIndex >= 0 ? contextOf(match, turnIndex) : null);
  const system = $derived(
    match ? splitSystemPrompt(match.contexts[person]?.[0]?.content ?? '') : null,
  );
  const lastRead = $derived(context ? context.read[context.read.length - 1] : null);
  const answerLines = $derived(context?.answer ? replyLines(context.answer.content) : []);

  const latestClue = $derived.by(() => {
    const out: Record<string, string> = {};
    for (const clue of frame?.clues ?? []) out[clue.player] = clue.word;
    return out;
  });
  const privateThought = (name: string): string => {
    if (!match || !frame || !(name in frame.latest)) return '';
    const last = match.turns[frame.latest[name]];
    if (last.phase !== 'clue') return '';
    if (last.belief) return `thinks: ${last.belief}`;
    if (last.suspect) return `suspects ${last.suspect}`;
    return '';
  };
  const tally = $derived.by(() => {
    const counts: Record<string, number> = {};
    for (const target of Object.values(frame?.votes ?? {})) counts[target] = (counts[target] ?? 0) + 1;
    return counts;
  });
  const seat = (name: string) => players.indexOf(name);
  const lastGuess = $derived(match ? guessTurn(match) : null);
  const verdict = $derived.by(() => {
    if (!match || !myGuess || !frame?.revealed) return '';
    const right = myGuess === match.setup.unlit;
    const table = mostVoted(match.tally);
    const tableRight = table === match.setup.unlit;
    return `You said ${myGuess}: ${right ? 'right' : 'wrong'}. The table ${
      table ? `voted out ${table}` : 'tied'
    }${tableRight ? ', also right' : right ? ', so you beat it' : ''}.`;
  });
  const score = $derived.by(() => {
    if (!file) return null;
    const played = file.matches.filter((m) => guesses[m.id]);
    if (played.length === 0) return null;
    return {
      you: played.filter((m) => guesses[m.id] === m.setup.unlit).length,
      table: played.filter((m) => mostVoted(m.tally) === m.setup.unlit).length,
      of: played.length,
    };
  });
  const describe = $derived.by(() => {
    if (!match || !frame) return 'Loading the recorded matches.';
    const said = frame.clues.map((clue) => `${clue.player} said ${clue.word}`).join(', ');
    return `Four lantern keepers around a fire: ${players.join(', ')}. Topic: ${match.setup.topic}. ${
      said ? `Clues so far: ${said}.` : 'No clues yet.'
    }${frame.revealed ? ` The unlit was ${match.setup.unlit}.` : ''}`;
  });
</script>

<Piece
  id="unlit-table"
  title="Unlit: four agents, one secret word"
  data="real"
  prompt="Press play and name the unlit before the vote. Then switch on “See inside” and step through the same match again."
  source="lessons/m13_capstones/c05_secret_word/record.py"
  grid={false}
  onreset={reset}
>
  <Scene timeline={tl} {ready} speeds>
    {#snippet children()}
      <div class="layout">
        <section class="stage" aria-label="The table">
          <p class="words">
            <span class="topic">{match?.setup.topic ?? 'Loading…'}</span>
            {#each match?.setup.candidates ?? [] as word (word)}
              <span class="word" class:is-secret={opened && word === match?.setup.secret}>
                {word}{#if opened && word === match?.setup.secret}<span class="visually-hidden">
                    (the secret word)</span
                  >{/if}
              </span>
            {/each}
          </p>

          <!-- svelte-ignore a11y_no_static_element_interactions -->
          <div
            class="world"
            class:is-flat={flat}
            style:height={`${stageHeight}px`}
            use:box.observe
            onpointerdown={onDragStart}
            onpointermove={onDragMove}
            onpointerup={() => (dragFrom = null)}
            onpointercancel={() => (dragFrom = null)}
          >
            <canvas bind:this={canvas} role="img" aria-label={describe}></canvas>
            {#if flat}<div class="flat-fire" aria-hidden="true"></div>{/if}

            {#if projection && match && frame}
              <svg class="arrows" width={box.width} height={stageHeight} aria-hidden="true">
                <defs>
                  <marker id="unlit-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                    <path d="M1 1 9 5 1 9z" />
                  </marker>
                </defs>
                {#each Object.entries(frame.votes) as [voter, target] (voter)}
                  {@const a = projection.heads[seat(voter)]}
                  {@const b = projection.heads[seat(target)]}
                  {@const mx = (a.x + b.x) / 2}
                  {@const my = Math.min(a.y, b.y) - 26 - Math.abs(a.x - b.x) * 0.08}
                  <path class="vote" d={`M${a.x},${a.y + 14} Q${mx},${my} ${b.x},${b.y + 8}`} marker-end="url(#unlit-arrow)" />
                {/each}
              </svg>

              {#each players as name, i (name)}
                {@const head = projection.heads[i]}
                {@const feet = projection.feet[i]}
                {@const role = roleOf(match, name)}
                {@const speaking = frame.speaking?.player === name}
                {#if latestClue[name] || speaking}
                  <div class="bubble" class:is-new={speaking} style:left={`${head.x}px`} style:top={`${head.y}px`}>
                    <span class="swatch" aria-hidden="true"></span>{speaking && tl.stepT < CLUE_AT
                      ? '…'
                      : latestClue[name]}
                    {#if xray && privateThought(name)}
                      <span class="thought">{privateThought(name)}</span>
                    {/if}
                  </div>
                {/if}
                <button
                  type="button"
                  class="tag"
                  class:is-selected={xray && name === person}
                  style:left={`${feet.x}px`}
                  style:top={`${feet.y}px`}
                  aria-pressed={xray && name === person}
                  onclick={() => {
                    selected = name;
                    xray = true;
                  }}
                >
                  <span class="tag-name">{name}</span>
                  {#if opened}
                    <span class="tag-role" class:is-lit={role === 'lit'}>{role}</span>
                  {/if}
                  {#if tally[name]}
                    <span class="tag-votes">{tally[name]} {tally[name] === 1 ? 'vote' : 'votes'}</span>
                  {/if}
                </button>
              {/each}
            {/if}

            {#if asking && match}
              <div class="ask" role="group" aria-label="Your guess">
                <p>Eight clues are in. Who is the unlit?</p>
                <div class="ask-buttons">
                  {#each players as name (name)}
                    <Button onclick={() => answer(name)}>{name}</Button>
                  {/each}
                  <Button variant="quiet" onclick={() => answer(null)}>Skip</Button>
                </div>
              </div>
            {/if}
          </div>
        </section>

        <aside class="inspector" aria-label={xray ? `Inside ${person}` : 'What was said out loud'}>
          {#if !match || !frame}
            <p class="muted">Loading the recorded matches…</p>
          {:else if !xray}
            <h4>Said out loud</h4>
            {#if frame.clues.length === 0}
              <p class="muted">
                The Keeper has dealt. Three lanterns hold the secret word, one holds nothing, and
                all four are shut.
              </p>
            {/if}
            <ol class="log">
              {#each frame.clues as clue, i (i)}
                <li>
                  <span class="who">{clue.player}</span>
                  <span class="said"><span class="swatch" aria-hidden="true"></span>{clue.word}</span>
                  <span class="round">round {clue.round}</span>
                </li>
              {/each}
              {#each Object.entries(frame.votes) as [voter, target] (voter)}
                <li>
                  <span class="who">{voter}</span>
                  <span class="voted"><span class="swatch is-vote" aria-hidden="true"></span>votes {target}</span>
                </li>
              {/each}
            </ol>
            {#if frame.revealed}
              <p class="result">
                The unlit was <b>{match.setup.unlit}</b>. The secret word was
                <b>{match.setup.secret}</b>.
              </p>
            {/if}
            {#if frame.ended}
              {#if lastGuess}
                <p class="result">{match.setup.unlit} guesses “{lastGuess.guess}”.</p>
              {/if}
              <p class="result">{ENDINGS[match.outcome]}</p>
            {/if}
            {#if verdict}<p class="verdict">{verdict}</p>{/if}
            {#if frame.revealed}
              <p class="muted">Now switch on “See inside” and step back through it.</p>
            {/if}
          {:else}
            <div class="tabs" role="tablist" aria-label="Whose context to show">
              {#each players as name (name)}
                <button
                  type="button"
                  role="tab"
                  aria-selected={name === person}
                  class:is-on={name === person}
                  onclick={() => (selected = name)}>{name}</button
                >
              {/each}
            </div>

            <h4>Only {person} was told</h4>
            <p class="msg is-role" class:is-lit={roleOf(match, person) === 'lit'}>
              {system?.role}
            </p>

            {#if turn && context}
              <h4>The last thing {person} read</h4>
              <p class="msg">{lastRead?.content}</p>

              <h4>{person} answered</h4>
              {#each turn.rejected as refused, i (i)}
                <p class="refused">
                  <span class="swatch is-error" aria-hidden="true"></span>Refused by the Keeper:
                  “{refused.clue ?? refused.vote ?? refused.guess ?? 'nothing'}”. {refused.why}
                </p>
              {/each}
              <dl class="answer">
                {#each answerLines as line, i (i)}
                  {@const out = isPublicLine(line.label, turn.phase)}
                  <div class:is-public={out}>
                    <dt>{line.label.toLowerCase() || 'text'}</dt>
                    <dd>{line.text}</dd>
                    <span class="scope">{out ? 'said out loud' : 'private'}</span>
                  </div>
                {/each}
              </dl>
              <p class="meta">
                {turn.context} messages, {turn.input_tokens} tokens read · answered in
                {turn.seconds.toFixed(1)} s
              </p>
            {:else}
              <p class="muted">{person} has not had a turn yet. Its context is the rules and the paragraph above.</p>
            {/if}

            <button type="button" class="more" aria-expanded={showAll} onclick={() => (showAll = !showAll)}>
              {showAll ? 'Hide' : 'Show'} {person}’s whole context
            </button>
            {#if showAll}
              <ol class="context">
                {#each (context ? [...context.read, ...(context.answer ? [context.answer] : [])] : (match.contexts[person] ?? []).slice(0, 1)) as message, i (i)}
                  <li>
                    <span class="role">{message.role === 'system' ? 'system prompt' : message.role === 'user' ? 'the Keeper' : person}</span>
                    <p class="msg">{message.content}</p>
                  </li>
                {/each}
              </ol>
            {/if}
          {/if}
        </aside>
      </div>
    {/snippet}

    {#snippet caption()}
      {#if match && frame}
        {#if tl.step === 0}
          The Keeper deals. Topic: {match.setup.topic}. One of the eight words is the secret, and
          {opened ? `${match.setup.unlit} is the one who was not told` : 'one keeper was not told which'}.
        {:else if frame.speaking}
          Round {frame.speaking.round}: {frame.speaking.player} gives a clue{#if tl.stepT >= CLUE_AT}:
            “{frame.speaking.clue}”{/if}.
          {#if xray && frame.speaking.note && tl.stepT >= CLUE_AT}
            Privately: {frame.speaking.note}
          {/if}
        {:else if tl.step === VOTE}
          Secret ballot. Nobody sees another vote before casting their own.
        {:else if tl.step === REVEAL}
          The lanterns open. {match.setup.unlit} was the unlit{match.caught
            ? ' and is caught'
            : ', and the vote missed'}. {verdict}
        {:else if tl.step === ENDING}
          {#if lastGuess}{match.setup.unlit} guesses “{lastGuess.guess}”.{/if}
          {ENDINGS[match.outcome]}
        {/if}
      {/if}
    {/snippet}
  </Scene>

  {#snippet controls()}
    <label class="pick">
      <span>Recorded match</span>
      <select value={matchIndex} onchange={(event) => pickMatch(Number(event.currentTarget.value))}>
        {#each file?.matches ?? [] as m, i (m.id)}
          <option value={i}>{i + 1}. {m.setup.topic}</option>
        {/each}
      </select>
    </label>
    <Toggle label="See inside the agents" bind:checked={xray} />
    {#if score}
      <span class="score">
        Spotting the unlit: you {score.you}/{score.of}, the agents {score.table}/{score.of}
      </span>
    {/if}
    <span class="model">Recorded with {file?.model ?? '…'}, {FIRST_CLUE + 11} model calls or more per match</span>
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr);
    gap: var(--sp-4);
    align-items: start;
  }
  .stage {
    min-width: 0;
  }
  .words {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: var(--sp-1) var(--sp-2);
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .topic {
    color: var(--text);
    font-weight: 600;
    margin-right: var(--sp-2);
  }
  .word {
    padding: 0 var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  .word.is-secret {
    border-color: var(--c-token);
    color: var(--text);
    box-shadow: inset 0 -2px 0 var(--c-token);
  }

  .world {
    position: relative;
    overflow: hidden;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: radial-gradient(ellipse at 50% 62%, var(--inst-panel), var(--inst-bg) 70%);
    touch-action: pan-y;
    cursor: grab;
    user-select: none;
  }
  canvas {
    display: block;
    width: 100%;
    height: 100%;
  }
  .is-flat canvas {
    display: none;
  }
  .flat-fire {
    position: absolute;
    left: 50%;
    top: 62%;
    width: 3rem;
    height: 3rem;
    margin: -1.5rem;
    border-radius: 50%;
    border: 2px solid var(--c-token);
    background: color-mix(in oklab, var(--c-token) 30%, transparent);
  }
  .arrows {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }
  .vote {
    fill: none;
    stroke: var(--c-prob);
    stroke-width: 2;
    color: var(--c-prob);
  }
  .arrows marker path {
    fill: var(--c-prob);
  }

  .bubble {
    position: absolute;
    transform: translate(-50%, -100%);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 2px;
    padding: 2px var(--sp-2);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--inst-panel);
    color: var(--text);
    font-size: var(--fs-0);
    font-weight: 600;
    white-space: nowrap;
    pointer-events: none;
  }
  .bubble.is-new {
    border-color: var(--c-token);
  }
  .bubble .swatch,
  .said .swatch,
  .voted .swatch,
  .refused .swatch {
    display: inline-block;
    width: 0.5rem;
    height: 0.5rem;
    margin-right: 0.4em;
    border-radius: 2px;
    background: var(--c-token);
  }
  .bubble > .swatch {
    display: none;
  }
  .swatch.is-vote {
    background: var(--c-prob);
    border-radius: 50%;
  }
  .swatch.is-error {
    background: var(--c-grad);
  }
  .thought {
    font-weight: 400;
    font-size: var(--fs-00);
    color: var(--text-2);
    border-top: 1px dashed var(--line-strong);
    padding-top: 1px;
  }

  .tag {
    position: absolute;
    transform: translate(-50%, 0);
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 1px var(--sp-2);
    border: 1px solid transparent;
    border-radius: var(--r-ctl);
    background: color-mix(in oklab, var(--inst-bg) 78%, transparent);
    color: var(--text);
    font: inherit;
    font-size: var(--fs-00);
    line-height: 1.35;
    cursor: pointer;
    white-space: nowrap;
  }
  .tag:hover,
  .tag.is-selected {
    border-color: var(--line-strong);
  }
  .tag:focus-visible,
  .tabs button:focus-visible,
  .more:focus-visible,
  select:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .tag-name {
    font-weight: 600;
  }
  .tag-role {
    color: var(--text-2);
  }
  .tag-role.is-lit {
    box-shadow: inset 0 -2px 0 var(--c-token);
  }
  .tag-votes {
    box-shadow: inset 0 -2px 0 var(--c-prob);
  }

  .ask {
    position: absolute;
    left: 50%;
    top: var(--sp-3);
    transform: translateX(-50%);
    width: min(92%, 26rem);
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
    color: var(--text);
  }
  .ask-buttons {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: var(--sp-2);
  }

  .inspector {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    font-size: var(--fs-0);
  }
  .inspector h4 {
    margin: var(--sp-2) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 400;
    color: var(--text-3);
  }
  .inspector h4:first-child {
    margin-top: 0;
  }
  .muted {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text-2);
  }
  .log {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .log li {
    display: grid;
    grid-template-columns: 5rem 1fr auto;
    gap: var(--sp-2);
    padding: 2px 0;
    border-bottom: 1px solid var(--line);
  }
  .who {
    color: var(--text-2);
  }
  .said,
  .voted {
    color: var(--text);
    font-weight: 600;
  }
  .round {
    color: var(--text-3);
    font-size: var(--fs-00);
  }
  .result,
  .verdict {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text);
  }
  .verdict {
    padding: var(--sp-2);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
  }

  .tabs {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 2px;
  }
  .tabs button {
    padding: var(--sp-1) 0;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text-2);
    font: inherit;
    cursor: pointer;
  }
  .tabs button.is-on {
    background: var(--text);
    border-color: var(--text);
    color: var(--surface);
    font-weight: 600;
  }
  .msg {
    margin: 0;
    padding: var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: var(--surface-sunk);
    color: var(--text);
    font-size: var(--fs-00);
    line-height: 1.5;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .msg.is-role {
    border-left: 3px solid var(--text-3);
  }
  .msg.is-role.is-lit {
    border-left-color: var(--c-token);
  }
  .refused {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .answer {
    margin: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .answer > div {
    display: grid;
    grid-template-columns: 4.2rem minmax(0, 1fr);
    gap: 0 var(--sp-2);
    padding: var(--sp-1) var(--sp-2);
    border: 1px dashed var(--line-strong);
    border-radius: var(--r-chip);
    font-size: var(--fs-00);
  }
  .answer > div.is-public {
    border: 1px solid var(--c-token);
    background: color-mix(in oklab, var(--c-token) 12%, transparent);
  }
  .answer dt {
    color: var(--text-3);
  }
  .answer dd {
    margin: 0;
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .scope {
    grid-column: 2;
    color: var(--text-3);
  }
  .is-public .scope {
    color: var(--text);
  }
  .meta {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .more {
    align-self: start;
    padding: 0;
    border: 0;
    background: none;
    color: var(--text-2);
    font: inherit;
    font-size: var(--fs-00);
    text-decoration: underline;
    cursor: pointer;
  }
  .context {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
  }
  .role {
    font-size: var(--fs-00);
    color: var(--text-3);
  }

  .pick {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
    color: var(--text-2);
  }
  select {
    min-height: 2rem;
    max-width: 16rem;
    padding: 0 var(--sp-2);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font: inherit;
  }
  .score,
  .model {
    color: var(--text-3);
    font-size: var(--fs-00);
  }
  .score {
    color: var(--text);
  }

  .visually-hidden {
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
    }
  }
</style>
