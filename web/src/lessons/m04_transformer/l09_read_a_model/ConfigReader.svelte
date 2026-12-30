<!--
  Config reader: the configuration file of a published model next to the network it describes.
  Pick a line and the parts it decides light up.

  Data: models.json from lessons/m04_transformer/l09_read_a_model/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Readout, Goal } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { explain, LESSON, modernName, partsOf, type ModelFile, type Part } from './lines';

  const NAMES: Record<string, string> = {
    gpt2: 'GPT-2',
    smollm3: 'SmolLM3 3B',
    qwen3: 'Qwen3 0.6B',
    qwen3_moe: 'Qwen3 30B',
  };
  const START = 'smollm3';

  let models = $state.raw<ModelFile[] | null>(null);
  let failed = $state('');
  let id = $state(START);
  let line = $state('num_hidden_layers');

  onMount(() => {
    loadData<ModelFile[]>(LESSON, 'models')
      .then((data) => (models = data))
      .catch((error: Error) => (failed = error.message));
  });

  const model = $derived(models?.find((m) => m.id === id));
  const keys = $derived(model ? Object.keys(model.config) : []);
  /** The same line in this model, whatever it is called here. */
  const selected = $derived(
    keys.find((k) => k === line || modernName(k) === modernName(line)) ?? keys[1] ?? '',
  );
  const lit = $derived(model ? partsOf(selected, model.config) : []);
  const layers = $derived(Number(model?.config.num_hidden_layers ?? model?.config.n_layer ?? 0));

  interface Box {
    part: Part;
    title: string;
    note: string;
    inBlock: boolean;
  }
  const boxes = $derived.by((): Box[] => {
    if (!model) return [];
    const c = model.config;
    const gpt2 = c.model_type === 'gpt2';
    const experts = 'num_experts' in c;
    return [
      { part: 'token table', title: 'Token table', note: 'a vector per token', inBlock: false },
      ...(gpt2
        ? [
            {
              part: 'positions' as const,
              title: 'Position table',
              note: 'a vector per place',
              inBlock: false,
            },
          ]
        : []),
      {
        part: 'norms',
        title: gpt2 ? 'LayerNorm' : 'RMSNorm',
        note: 'before each part',
        inBlock: true,
      },
      {
        part: 'attention',
        title: 'Attention',
        note: gpt2 ? 'one key head per query head' : 'shared keys, rotary positions',
        inBlock: true,
      },
      {
        part: 'mlp',
        title: experts ? 'Experts' : 'MLP',
        note: gpt2 ? 'two matrices' : experts ? 'many small SwiGLUs' : 'SwiGLU, three matrices',
        inBlock: true,
      },
      {
        part: 'output table',
        title: 'Output table',
        note: model.parts['output table'] ? 'its own' : 'the token table again',
        inBlock: false,
      },
    ];
  });
  const share = (part: Part) => (model ? (model.parts[part] ?? 0) / model.total : 0);

  const short = (v: number) =>
    v >= 1e9
      ? `${(v / 1e9).toFixed(2)} B`
      : v >= 1e6
        ? `${(v / 1e6).toFixed(1)} M`
        : v > 0
          ? `${Math.round(v / 1e3)} K`
          : '0';
  const show = (v: unknown) => (typeof v === 'string' ? `"${v}"` : String(v));
</script>

{#snippet box(b: Box)}
  <div class="box" class:is-lit={lit.includes(b.part)}>
    <span class="title">{b.title}</span>
    <span class="count">{short(model?.parts[b.part] ?? 0)}</span>
    <span class="note">{b.note}</span>
    <span class="bar" aria-hidden="true"><i style:width={`${share(b.part) * 100}%`}></i></span>
  </div>
{/snippet}

<Piece
  id="config-reader"
  title="A model, line by line"
  data="real"
  prompt="Click the lines of the file and see which parts they decide. Then switch to GPT-2 and look for what is missing."
  source="lessons/m04_transformer/l09_read_a_model/count.py"
  grid={false}
  onreset={() => {
    id = START;
    line = 'num_hidden_layers';
  }}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !model}
    <p class="status">Loading the files…</p>
  {:else}
    <div class="reader">
      <div class="models">
        <Segmented
          label="Model"
          bind:value={id}
          options={Object.entries(NAMES).map(([value, label]) => ({ value, label }))}
        />
      </div>
      <div class="panels">
        <section class="config" aria-label="The configuration file">
          <h4>config.json <span>{model.repo}, {model.released}</span></h4>
          <div class="file">
            {#each keys as key (key)}
              <button
                type="button"
                class:is-on={key === selected}
                aria-pressed={key === selected}
                onclick={() => (line = key)}
              >
                <span class="key">{key}</span><span class="val">{show(model.config[key])}</span>
              </button>
            {/each}
          </div>
        </section>
        <p class="explain" aria-live="polite">
          <strong>{selected}</strong>
          {explain(selected, model.config)}
        </p>
        <section class="net" aria-label="The network it describes">
          <h4>The network <span>and its parameters</span></h4>
          <div class="network">
            {#each boxes.filter((b) => !b.inBlock && b.part !== 'output table') as b (b.part)}
              {@render box(b)}
            {/each}
            <div class="block" class:is-lit={modernName(selected) === 'num_hidden_layers'}>
              <p>× {layers} blocks</p>
              {#each boxes.filter((b) => b.inBlock) as b (b.part)}
                {@render box(b)}
              {/each}
            </div>
            {#each boxes.filter((b) => b.part === 'output table') as b (b.part)}
              {@render box(b)}
            {/each}
          </div>
        </section>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    <Readout label="parameters" value={model ? short(model.total) : '–'} kind="param" large />
    <Readout
      label="used per token"
      value={model ? short(model.used_per_token) : '–'}
      hint={model ? fmtPct(model.used_per_token / model.total, 0) : undefined}
      kind="param"
    />
    <Readout
      label="cache per token"
      value={model ? `${(model.cache_bytes_per_token / 1000).toFixed(1)} kB` : '–'}
      kind="attention"
    />
    <Goal
      id="m04-l09-cache-line"
      label="In Qwen3 30B, find the line that makes the KV cache 8 times smaller."
      met={id === 'qwen3_moe' && selected === 'num_key_value_heads'}
      success="32 query heads share 4 key heads. GPT-2 has no such line: each head had its own."
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .reader {
    container-type: inline-size;
  }
  .models {
    margin-bottom: var(--sp-4);
  }
  .panels {
    display: grid;
    grid-template-areas: 'config' 'explain' 'net';
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-4) var(--sp-5);
  }
  .config {
    grid-area: config;
  }
  .net {
    grid-area: net;
  }
  @container (min-width: 44rem) {
    .panels {
      grid-template-areas: 'config net' 'explain explain';
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
  section {
    min-width: 0;
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text);
  }
  h4 span {
    font-weight: 400;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .file {
    display: grid;
    padding: var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
  }
  .file button {
    display: flex;
    justify-content: space-between;
    gap: var(--sp-3);
    padding: 0.28rem var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    text-align: left;
    color: var(--text-2);
    background: transparent;
    border: 1px solid transparent;
    border-radius: var(--r-chip);
    cursor: pointer;
  }
  .file button:hover {
    border-color: var(--line-strong);
  }
  .file button:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .file button.is-on {
    color: var(--text);
    background: var(--surface-raised);
    border-color: var(--line-strong);
  }
  .val {
    color: var(--text);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .network {
    display: grid;
    gap: var(--sp-2);
  }
  .block {
    display: grid;
    gap: var(--sp-2);
    padding: var(--sp-2);
    border: 1px dashed var(--line-strong);
    border-radius: var(--r-ctl);
  }
  .block p {
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .block.is-lit {
    border-color: var(--c-param);
    border-style: solid;
  }
  .block.is-lit p {
    color: var(--text);
    font-weight: 600;
  }
  .box {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 0.1rem var(--sp-3);
    padding: 0.4rem var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .box.is-lit {
    border-color: var(--c-param);
    background: color-mix(in oklab, var(--c-param) 16%, var(--surface));
  }
  .title {
    font-weight: 600;
    color: var(--text);
  }
  .count {
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .note {
    grid-column: 1 / -1;
  }
  .bar {
    grid-column: 1 / -1;
    height: 4px;
    background: var(--grid-strong);
    border-radius: 2px;
  }
  .bar i {
    display: block;
    height: 100%;
    min-width: 1px;
    background: var(--c-param);
    border-radius: 2px;
  }
  .explain {
    grid-area: explain;
    min-height: 4.6em;
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--text);
  }
  .explain strong {
    margin-right: 0.4em;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
</style>
