<!--
  MaskFamilies: the same block gives three families of model, depending on who may read whom.
  Rows are the token that reads, columns the token that is read. Hand-made example.
-->
<script lang="ts">
  import { Piece, Segmented, Readout, kindMix } from '@kit';
  import { visibility, type Family } from './stream';

  const SOURCE = ['the', 'cat', 'sat'];
  const TARGET = ['le', 'chat', 'est', 'assis'];
  const FAMILIES: { value: Family; label: string }[] = [
    { value: 'encoder', label: 'Encoder' },
    { value: 'decoder', label: 'Decoder' },
    { value: 'encoder-decoder', label: 'Encoder-decoder' },
  ];
  const ABOUT: Record<Family, { examples: string; text: string }> = {
    encoder: {
      examples: 'BERT',
      text: 'No mask. Every token reads the whole sentence, left and right. Good for understanding a text you already have: classifying it, searching it, turning it into an embedding. It cannot write text token by token.',
    },
    decoder: {
      examples: 'GPT, Llama',
      text: 'Causal mask. Each token reads only itself and what came before, so every position can be trained to predict its next token, and the model can write by repeating that step. Most large language models are of this family (as of December 2026).',
    },
    'encoder-decoder': {
      examples: 'the original Transformer, T5, Whisper',
      text: 'Two stacks. The encoder reads the input with no mask. The decoder writes the output with a causal mask, and each of its blocks has one extra attention sublayer, cross-attention, that reads the encoder’s final vectors.',
    },
  };

  let family = $state<Family>('decoder');
  // The row being read: the one under the pointer, otherwise the one last tapped or focused.
  let hover = $state<number | null>(null);
  let pinned = $state<number | null>(null);
  const row = $derived(hover ?? pinned);

  const tokens = $derived(
    family === 'encoder-decoder' ? [...SOURCE, ...TARGET] : [...SOURCE, 'down'],
  );
  const nSource = $derived(family === 'encoder-decoder' ? SOURCE.length : tokens.length);
  const cells = $derived(visibility(family, nSource, tokens.length - nSource));
  const open = $derived(cells.flat().filter((c) => c.open).length);
  const reads = $derived(row === null ? [] : tokens.filter((_, col) => cells[row!][col].open));

  // In the encoder-decoder view a narrow empty track separates the two sentences, in both
  // directions. `track` is the grid line of token i, counted after the label track.
  const split = $derived(family === 'encoder-decoder');
  const track = (i: number) => i + 2 + (split && i >= nSource ? 1 : 0);
  const tracks = $derived(
    tokens.flatMap((_, i) =>
      split && i === nSource ? ['0.5rem', 'var(--cell)'] : ['var(--cell)'],
    ),
  );
</script>

<Piece
  id="mask-families"
  title="Three families, one block"
  data="illustrative"
  width="text"
  prompt="Switch between the three families. Point at or tap a row to see what that token is allowed to read."
  source="lessons/m04_transformer/l04_transformer_block/transformer_block.py"
  onreset={() => {
    family = 'decoder';
    hover = null;
    pinned = null;
  }}
>
  <div class="layout">
    <div
      class="grid"
      style:grid-template-columns={`auto ${tracks.join(' ')}`}
      style:grid-template-rows={`3.2rem ${tracks.join(' ')}`}
      role="group"
      aria-label={`Visibility for the ${family} family: ${open} of ${tokens.length * tokens.length} cells are open.`}
      onpointerleave={() => (hover = null)}
    >
      {#each tokens as t, col (col)}
        <span class="col-label" class:is-target={col >= nSource} style:grid-column={track(col)}>
          {t}
        </span>
      {/each}
      {#each cells as line, r (r)}
        <button
          type="button"
          class="row-label"
          class:is-target={r >= nSource}
          class:is-on={row === r}
          style:grid-row={track(r)}
          aria-label={`${tokens[r]} may read: ${tokens.filter((_, col) => line[col].open).join(', ')}`}
          onpointerenter={(event) => {
            if (event.pointerType === 'mouse') hover = r;
          }}
          onfocus={() => (pinned = r)}
          onclick={() => (pinned = r)}
        >
          {tokens[r]}
        </button>
        {#each line as cell, col (col)}
          <span
            class={`cell ${cell.via}`}
            class:is-dim={row !== null && row !== r}
            style:grid-row={track(r)}
            style:grid-column={track(col)}
            role="presentation"
            onpointerdown={() => (pinned = r)}
            style:background={cell.via === 'self'
              ? kindMix('attention', 0.75)
              : cell.via === 'cross'
                ? kindMix('attention', 0.22)
                : undefined}
            onpointerenter={(event) => {
              if (event.pointerType === 'mouse') hover = r;
            }}
          ></span>
        {/each}
      {/each}
    </div>

    <div class="about" aria-live="polite">
      <p class="examples">{ABOUT[family].examples}</p>
      <p>{ABOUT[family].text}</p>
      <ul class="keys">
        <li><span class="key self"></span>may read (self-attention)</li>
        {#if family === 'encoder-decoder'}
          <li><span class="key cross"></span>may read (cross-attention)</li>
        {/if}
        {#if family !== 'encoder'}
          <li>
            <span class="key none"></span>{split ? 'cannot read' : 'masked'}
          </li>
        {/if}
      </ul>
    </div>
  </div>

  {#snippet readout()}
    <Readout
      label="open cells"
      value={`${open} of ${tokens.length * tokens.length}`}
      kind="attention"
    />
    <Readout
      label={row === null ? 'reads from' : `“${tokens[row]}” reads`}
      value={row === null ? '–' : reads.join(' ')}
      hint={row === null ? 'point at or tap a row' : undefined}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Family"
      value={family}
      options={FAMILIES}
      onchange={(v) => {
        family = v;
        hover = null;
        pinned = null;
      }}
    />
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .grid {
    --cell: 1.9rem;
    display: grid;
    gap: 3px;
    align-items: center;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .col-label {
    grid-row: 1;
    align-self: end;
    justify-self: center;
    writing-mode: vertical-rl;
    transform: rotate(180deg);
    padding-top: 2px;
    color: var(--text-2);
    white-space: nowrap;
  }
  .row-label {
    grid-column: 1;
    justify-self: end;
    padding: 0 var(--sp-1) 0 0;
    border: 0;
    background: none;
    font: inherit;
    color: var(--text-2);
    white-space: nowrap;
    cursor: pointer;
  }
  .row-label:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .row-label.is-on {
    color: var(--text);
  }
  .is-target {
    color: var(--c-token);
  }
  .cell {
    width: var(--cell);
    height: var(--cell);
    border-radius: 3px;
    transition: opacity var(--t-fast) var(--ease);
  }
  .cell.cross {
    box-shadow: inset 0 0 0 1.5px var(--c-attention);
  }
  .cell.none {
    background: repeating-linear-gradient(
      45deg,
      transparent 0 4px,
      color-mix(in oklab, var(--text-3) 30%, transparent) 4px 5px
    );
    box-shadow: inset 0 0 0 1px var(--line);
  }
  .cell.is-dim {
    opacity: 0.35;
  }
  .about p {
    margin: 0 0 var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.55;
    color: var(--text-2);
  }
  .about .examples {
    margin-bottom: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text);
  }
  .keys {
    display: grid;
    gap: var(--sp-1);
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .keys li {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    margin: 0;
  }
  .key {
    width: 0.8rem;
    height: 0.8rem;
    border-radius: 2px;
  }
  .key.self {
    background: var(--c-attention);
  }
  .key.cross {
    background: color-mix(in oklab, var(--c-attention) 22%, transparent);
    box-shadow: inset 0 0 0 1.5px var(--c-attention);
  }
  .key.none {
    background: repeating-linear-gradient(
      45deg,
      transparent 0 3px,
      color-mix(in oklab, var(--text-3) 40%, transparent) 3px 4px
    );
    box-shadow: inset 0 0 0 1px var(--line);
  }
  @media (max-width: 34rem) {
    .layout {
      grid-template-columns: 1fr;
    }
    .grid {
      --cell: 1.6rem;
      justify-content: start;
    }
  }
</style>
