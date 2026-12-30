<!--
  The star piece: constrained decoding, one step per token.

  Each step shows the same three moves. The model scores the tokens it likes; the
  grammar strikes out those that would break the format; what is left is scaled up
  to 100% and the best one joins the output. Recorded from Qwen3-1.7B by record.py.

  The picture is a function of the timeline: at a step boundary it shows the token
  that was just written, and inside a step the next one being chosen.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Readout, Scene, Segmented, Timeline, phase } from '@kit';
  import { loadData } from '@core/data';
  import { easeInOut } from '@core/math';
  import { recordedPct as pct, roomLeft, SCENE_STEPS, show, type Decoding } from './decode';

  const SECONDS_PER_TOKEN = 1.6;
  const MASK_FROM = 0.3;
  const MASK_TO = 0.5;
  const SCALE_TO = 0.75;
  const ROWS = 6;
  const OPTIONS = [
    { value: 'country', label: 'Stranger signed in' },
    { value: 'charged', label: 'Charged twice' },
    { value: 'untold', label: 'JSON never mentioned' },
  ];
  const timelines: Record<string, Timeline> = Object.fromEntries(
    Object.entries(SCENE_STEPS).map(([id, steps]) => [
      id,
      new Timeline({ duration: steps * SECONDS_PER_TOKEN, steps }),
    ]),
  );

  let data = $state<Decoding | null>(null);
  let sceneId = $state('country');

  onMount(async () => {
    data = await loadData<Decoding>('m06_working_with_llms/l02_structured_output', 'decoding');
  });

  const tl = $derived(timelines[sceneId]);
  const scene = $derived(data?.scenes.find((s) => s.id === sceneId) ?? null);
  const steps = $derived(scene?.steps ?? []);

  const moving = $derived(!tl.atEnd && tl.stepT > 0.001);
  /** Tokens already written. */
  const written = $derived(tl.atEnd ? steps.length : tl.step);
  /** The step on show: the one being chosen, or the one just finished. */
  const index = $derived(moving ? written : Math.max(0, written - 1));
  const t = $derived(moving ? tl.stepT : written === 0 ? 0 : 1);
  const step = $derived(steps[index] ?? null);

  const strike = $derived(easeInOut(phase(t, MASK_FROM, MASK_TO)));
  const scale = $derived(easeInOut(phase(t, MASK_TO, SCALE_TO)));
  const chosen = $derived(t >= SCALE_TO);

  const before = $derived(
    steps
      .slice(0, index)
      .map((s) => s.picked)
      .join(''),
  );
  const room = $derived(roomLeft(before));
  const overruled = $derived(
    steps.slice(0, chosen ? index + 1 : index).filter((s) => s.rank > 1).length,
  );
  const nextOverruled = $derived(steps.findIndex((s, i) => i >= written && s.rank > 1));
  const favorite = $derived(step?.rows[0] ?? null);
  const place = $derived(
    step?.place === 'punctuation' ? 'fixed text of the schema' : (step?.place ?? ''),
  );
  const count = (n: number) => n.toLocaleString('en-US');

  const words = $derived.by(() => {
    if (!step || !favorite) return '';
    const wanted = `${show(favorite.token)} (${pct(favorite.p)})`;
    if (t < MASK_FROM) return `The model scores every token. Its favorite is ${wanted}.`;
    if (step.rank === 1)
      return `The favorite, ${wanted}, fits the format. The grammar changes nothing here.`;
    const why =
      room !== null && favorite.token.length > room
        ? `needs ${favorite.token.length} characters and the summary has room for ${room}`
        : 'would break the format';
    if (!chosen) return `${wanted} ${why}, so it is struck out.`;
    const rank = step.rank > ROWS ? `, number ${count(step.rank)} on the model's list,` : '';
    return `${wanted} ${why}. The best token left${rank} is written instead.`;
  });

  function jump() {
    if (nextOverruled < 0) return;
    tl.goToStep(nextOverruled);
    tl.next();
  }
  function choose() {
    for (const timeline of Object.values(timelines)) timeline.reset();
  }
  function reset() {
    sceneId = 'country';
    choose();
  }
</script>

<Piece
  id="grammar-mask"
  title="The grammar strikes tokens out"
  data="real"
  prompt="Step once to see the model's first wish refused. Then jump to the next overruled token and find out why it is a strange one."
  source="lessons/m06_working_with_llms/l02_structured_output/constrain.py"
  grid={false}
  onreset={reset}
>
  {#key sceneId}
    <Scene timeline={tl} ready={data !== null} speeds>
      {#snippet children()}
        <div class="stage">
          <p class="message">
            <span class="who">message</span><span>{scene?.message ?? ''}</span>
          </p>
          <div class="output">
            <span class="who">output</span>
            <p class="text" role="group" aria-label="The output so far">
              {#each steps.slice(0, index) as s, i (i)}<span
                  class="tok"
                  class:is-overruled={s.rank > 1}
                >
                  {s.picked}
                </span>{/each}{#if step && chosen}<span
                  class="tok is-new"
                  class:is-overruled={step.rank > 1}
                >
                  {step.picked}
                </span>{:else}<span class="cursor" aria-hidden="true"></span>{/if}
            </p>
          </div>

          <div class="choice">
            <section aria-label="The model's favorite tokens">
              <h4>
                <span>next token</span><span>model</span><span></span><span>after the mask</span>
              </h4>
              <ul>
                {#each step?.rows ?? [] as row (row.token)}
                  {@const width = row.ok
                    ? row.p + (row.after - row.p) * scale
                    : row.p * (1 - strike)}
                  <li
                    class:is-out={!row.ok && t >= MASK_FROM}
                    class:is-picked={chosen && row.token === step!.picked}
                  >
                    <span class="name">
                      <code>{show(row.token)}</code>
                      {#if !row.ok}
                        <i class="line" style:transform={`scaleX(${strike})`}></i>
                      {/if}
                    </span>
                    <span class="num">{pct(row.p)}</span>
                    <span class="track">
                      <i class="fill" style:width={`${width * 100}%`}></i>
                      {#if !row.ok}
                        <i class="was" style:width={`${row.p * 100}%`} style:opacity={strike}></i>
                      {/if}
                    </span>
                    <span class="num" style:opacity={row.ok ? scale : strike}>
                      {!row.ok ? 'out' : step!.allowed === 1 ? '100%' : pct(row.after)}
                    </span>
                  </li>
                {/each}
              </ul>
            </section>

            <section class="grammar" aria-label="What the grammar allows here">
              <h4><span>grammar</span></h4>
              <dl>
                <dt>now writing</dt>
                <dd>{place}</dd>
                <dt>next character</dt>
                <dd>
                  {step?.next_chars
                    ? step.next_chars.replace(/^ /, '·').replaceAll('0123456789', '0–9 ')
                    : ''}
                </dd>
                <dt>room in the summary</dt>
                <dd>
                  {room === null ? '-' : `${room} ${room === 1 ? 'character' : 'characters'}`}
                </dd>
              </dl>
            </section>
          </div>
        </div>
      {/snippet}
      {#snippet position()}
        {chosen ? index + 1 : index}/{steps.length} tokens
      {/snippet}
      {#snippet caption()}
        <p class="caption">{words}</p>
      {/snippet}
    </Scene>
  {/key}

  {#snippet readout()}
    <Readout
      label="tokens allowed"
      hint={data ? `of ${count(data.text_tokens)}` : ''}
      value={step && t >= MASK_FROM ? count(step.allowed) : '-'}
    />
    <Readout
      label="probability kept"
      value={step && t >= MASK_FROM ? pct(step.kept) : '-'}
      kind="prob"
    />
    <Readout
      label="model overruled"
      hint="so far"
      value={`${overruled} of ${chosen ? index + 1 : index}`}
    />
    <ul class="key">
      <li><i class="struck"></i>struck out by the grammar</li>
      <li><i class="under"></i>not the model's favorite</li>
    </ul>
  {/snippet}

  {#snippet controls()}
    <Segmented label="Recording" bind:value={sceneId} options={OPTIONS} onchange={choose} />
    <Button onclick={jump} disabled={nextOverruled < 0}>Next overruled token</Button>
  {/snippet}
</Piece>

<style>
  .stage {
    display: grid;
    gap: var(--sp-3);
  }
  .message,
  .output {
    margin: 0;
    display: grid;
    grid-template-columns: 5rem minmax(0, 1fr);
    gap: var(--sp-3);
    align-items: baseline;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.45;
    color: var(--text);
  }
  .who,
  dt {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .text {
    margin: 0;
    min-height: 4.8em;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.6;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .tok {
    color: var(--text);
  }
  .tok.is-new {
    background: var(--c-token);
    color: var(--surface);
    border-radius: 2px;
  }
  .tok.is-overruled {
    text-decoration: underline 2px var(--c-grad);
    text-underline-offset: 4px;
  }
  .cursor {
    display: inline-block;
    width: 0.55em;
    height: 1.05em;
    vertical-align: text-bottom;
    background: var(--text-3);
  }
  .choice {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 15rem;
    gap: var(--sp-5);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  h4,
  li {
    display: grid;
    grid-template-columns: 9rem 3.6rem minmax(0, 1fr) 4rem;
    gap: var(--sp-3);
    align-items: center;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-weight: 400;
    letter-spacing: 0;
    color: var(--text-2);
  }
  h4 span:nth-child(2),
  h4 span:nth-child(4) {
    text-align: right;
  }
  h4 span:nth-child(4) {
    white-space: nowrap;
    justify-self: end;
  }
  ul {
    margin: 0;
    padding: 0;
    list-style: none;
    height: 12.6rem;
  }
  li {
    height: 2.1rem;
    margin: 0 !important;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text);
  }
  .name {
    position: relative;
    justify-self: start;
    max-width: 100%;
    padding: 0 0.35em;
    border-radius: 3px;
  }
  .name code {
    display: block;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    padding: 0;
    border: 0;
    background: none;
    font-size: inherit;
    color: inherit;
  }
  .line {
    position: absolute;
    left: 0;
    right: 0;
    top: 50%;
    height: 1.5px;
    background: var(--c-grad);
    opacity: 0.8;
    transform-origin: left;
  }
  .is-out .name {
    color: var(--text-2);
  }
  .is-out .num {
    color: var(--text-3);
  }
  .is-picked .name {
    background: var(--c-token);
    color: var(--surface);
  }
  .num {
    text-align: right;
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  .track {
    position: relative;
    height: 0.8rem;
    border-left: 1px solid var(--text-3);
  }
  .fill,
  .was {
    position: absolute;
    inset: 0 auto 0 0;
    border-radius: 0 3px 3px 0;
  }
  .fill {
    background: var(--c-prob);
  }
  .was {
    border: 1px dashed var(--c-grad);
    border-left: 0;
  }
  .grammar {
    border-left: 1px solid var(--line);
    padding-left: var(--sp-4);
  }
  .grammar h4 {
    display: block;
  }
  dl {
    margin: 0;
    display: grid;
    gap: 0.15rem;
  }
  dd {
    margin: 0 0 var(--sp-3);
    min-height: 1.5em;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    overflow-wrap: anywhere;
    color: var(--text);
  }
  .caption {
    margin: 0;
    min-height: 3em;
  }
  .key {
    display: grid;
    gap: 0.2rem;
    height: auto;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key li {
    display: flex;
    gap: 0.6em;
    height: auto;
    font-size: inherit;
    color: inherit;
  }
  .key i {
    width: 1.4rem;
    height: 0.7rem;
  }
  .struck {
    border: 1px dashed var(--c-grad);
  }
  .under {
    border-bottom: 2px solid var(--c-grad);
  }

  @media (max-width: 760px) {
    .message,
    .output {
      grid-template-columns: minmax(0, 1fr);
      gap: 0.1rem;
    }
    .message {
      min-height: 5.6em;
      align-content: start;
    }
    .text {
      min-height: 8em;
    }
    .choice {
      grid-template-columns: minmax(0, 1fr);
      gap: var(--sp-3);
    }
    h4,
    li {
      grid-template-columns: 7rem 3.2rem minmax(0, 1fr) 3.4rem;
      gap: var(--sp-2);
    }
    .grammar {
      padding: var(--sp-3) 0 0;
      border-left: 0;
      border-top: 1px solid var(--line);
    }
    dl {
      grid-template-columns: auto minmax(0, 1fr);
      gap: 0.2rem var(--sp-3);
    }
    dd {
      margin: 0;
    }
    .caption {
      min-height: 6em;
    }
  }
</style>
