<!--
  The help desk of an invented bike shop, answered five ways by the same small model
  (Qwen3-0.6B): a prompt alone, the whole help page pasted in, three retrieved facts (RAG),
  a LoRA fine-tune, and the fine-tune with retrieval. Every reply shown is a recorded reply,
  read from helpdesk.json, written by
  lessons/m15_ai_engineering/l02_prompt_rag_or_fine_tune/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented, Select } from '@kit';
  import { loadData } from '@core/data';
  import {
    LESSON,
    findReply,
    variantOf,
    replyText,
    verdictOf,
    type HelpDesk,
    type MethodId,
    type Wording,
  } from '@lessons/m15_ai_engineering/l02_prompt_rag_or_fine_tune/helpdesk';

  let data = $state<HelpDesk | null>(null);
  let method = $state<MethodId>('prompt');
  let factId = $state('late');
  let wording = $state<Wording>('question');
  let page = $state<'before' | 'after'>('before');
  let recipe = $state<'first' | 'careful'>('first');

  onMount(async () => {
    data = await loadData<HelpDesk>(LESSON, 'helpdesk');
  });

  const METHOD_OPTIONS: { value: MethodId; label: string }[] = [
    { value: 'prompt', label: 'Prompt' },
    { value: 'whole_page', label: 'Whole page' },
    { value: 'rag', label: 'RAG' },
    { value: 'fine_tune', label: 'Fine-tune' },
    { value: 'fine_tune_rag', label: 'Fine-tune + RAG' },
  ];

  const changed = $derived(page === 'after' && method !== 'prompt');
  const facts = $derived(data ? (changed ? data.facts.filter((f) => f.changed) : data.facts) : []);
  // After the change only six facts were asked again: keep the choice on one of them.
  const fact = $derived(facts.find((f) => f.id === factId) ?? facts[0]);
  $effect(() => {
    if (facts.length && !facts.some((f) => f.id === factId)) factId = facts[0].id;
  });
  $effect(() => {
    if (method === 'prompt') page = 'before'; // the prompt alone has no help page to change
  });
  const weights = $derived(method === 'fine_tune' || method === 'fine_tune_rag');
  const variant = $derived(variantOf(method, weights && recipe === 'careful'));
  const reply = $derived(
    data && fact ? findReply(data, variant, fact.id, wording, changed) : undefined,
  );
  const summary = $derived(data?.summary.methods.find((m) => m.id === variant));
  const run = $derived(
    recipe === 'careful' ? data?.summary.careful_training : data?.summary.training,
  );
  const score = $derived(summary?.[wording]);
  const factText = (id: string) => {
    const f = data?.facts.find((x) => x.id === id);
    return f ? (changed && f.changed ? f.changed : f.text) : id;
  };
  const verdict = $derived(reply ? verdictOf(reply) : null);
  const system = $derived(data ? (weights ? data.systems.short : data.systems.long) : '');
</script>

<Piece
  id="help-desk"
  title="One small model, five ways to answer for a bike shop"
  data="real"
  prompt="Ask “What happens if I bring the bike back late?” with Prompt, then with RAG. Then switch to the new wording with Fine-tune."
  source="lessons/m15_ai_engineering/l02_prompt_rag_or_fine_tune/record.py"
  width="wide"
  onreset={() => {
    method = 'prompt';
    factId = 'late';
    wording = 'question';
    page = 'before';
    recipe = 'first';
  }}
>
  {#if data && fact}
    <div class="desk">
      <p class="ask">
        <span class="who">customer</span>
        {wording === 'question' ? fact.question : fact.paraphrase}
      </p>

      <div class="given" aria-label="What the model is given">
        <p class="label">the model gets</p>
        <p class="system">{system}</p>
        {#if method === 'whole_page'}
          <p class="facts-note">
            + all {data.facts.length} facts of the help page, {reply?.prompt_tokens ?? ''} tokens in all
          </p>
        {:else if reply && reply.retrieved.length}
          <ol class="retrieved" aria-label="The three facts retrieval found">
            {#each reply.retrieved as id (id)}
              <li class:has-answer={id === fact.id}>
                {factText(id)}
                {#if id === fact.id}<span class="tag">has the answer</span>{/if}
              </li>
            {/each}
          </ol>
          {#if !reply.retrieved.includes(fact.id)}
            <p class="miss">Retrieval missed the fact with the answer.</p>
          {/if}
        {/if}
        {#if weights}
          <p class="weights">
            + {run?.trainable.toLocaleString('en-US')} trained LoRA numbers: {recipe === 'careful'
              ? `${run?.examples} examples (the ${data.summary.facts} questions in their first wording, alone and with retrieved facts, and 30 questions about the world), ${run?.epochs} passes`
              : `the ${data.summary.facts} questions in their first wording, ${run?.epochs} passes`}{changed
              ? ', all before the shop changed anything'
              : ''}
          </p>
        {/if}
      </div>

      {#if reply}
        <div class="reply" aria-live="polite">
          <p class="label">
            the model replies
            <span
              class="chip {verdict === 'right'
                ? 'is-right'
                : verdict === 'wrong'
                  ? 'is-wrong'
                  : ''}"
            >
              {verdict}
            </span>
            <span class="chip">{reply.format ? 'house format' : 'not the house format'}</span>
          </p>
          <p class="text">{replyText(reply)}</p>
          <p class="truth">
            The help page says: {factText(fact.id)}
          </p>
        </div>
      {/if}
    </div>
  {:else}
    <p class="loading">Loading the recorded replies…</p>
  {/if}

  {#snippet readout()}
    {#if summary && score}
      <Readout
        label={changed ? 'new answer, six changed facts' : 'right, this wording'}
        value={changed && summary.changed
          ? `${summary.changed.new} of ${summary.changed.n}`
          : `${score.right} of ${score.n}`}
      />
      <Readout
        label={changed ? 'still the old answer' : 'wrong, without declining'}
        value={changed && summary.changed
          ? `${summary.changed.old} of ${summary.changed.n}`
          : `${score.wrong} of ${score.n}`}
        kind="grad"
      />
      <Readout
        label="prompt tokens"
        value={String(Math.round(summary.prompt_tokens))}
        hint="median"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented label="Method" options={METHOD_OPTIONS} bind:value={method} />
    <Select
      label="Question"
      options={facts.map((f) => ({ value: f.id, label: f.question }))}
      bind:value={factId}
      width="22rem"
    />
    <Segmented
      label="Wording"
      options={[
        { value: 'question', label: 'trained wording' },
        { value: 'paraphrase', label: 'new wording' },
      ]}
      bind:value={wording}
    />
    <Segmented
      label={weights ? 'Fine-tune recipe' : 'Fine-tune recipe (pick a fine-tune method)'}
      options={[
        { value: 'first', label: 'shop questions only', disabled: !weights },
        { value: 'careful', label: 'careful mix', disabled: !weights },
      ]}
      bind:value={recipe}
    />
    <Segmented
      label={method === 'prompt' ? 'Help page (not used by the prompt alone)' : 'Help page'}
      options={[
        { value: 'before', label: 'as written' },
        { value: 'after', label: 'after six changes', disabled: method === 'prompt' },
      ]}
      bind:value={page}
    />
  {/snippet}
</Piece>

<style>
  .desk {
    display: grid;
    gap: var(--sp-3);
  }
  .label {
    margin: 0 0 var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-3);
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
    align-items: center;
  }
  .ask {
    margin: 0;
    font-size: var(--fs-1);
  }
  .who {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--c-token);
    margin-right: var(--sp-2);
  }
  .given,
  .reply {
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    padding: var(--sp-3);
  }
  .system,
  .facts-note,
  .weights,
  .miss {
    margin: 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .weights {
    margin-top: var(--sp-2);
    color: var(--c-param);
  }
  .facts-note {
    margin-top: var(--sp-2);
    color: var(--c-attention);
  }
  .miss {
    margin-top: var(--sp-1);
    color: var(--c-grad);
  }
  .retrieved {
    margin: var(--sp-2) 0 0;
    padding-left: 1.2rem;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .retrieved li {
    border-left: 2px solid var(--c-attention);
    padding-left: var(--sp-2);
    margin-bottom: 2px;
  }
  .retrieved li.has-answer {
    color: var(--text);
  }
  .tag {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--c-attention);
    margin-left: var(--sp-1);
  }
  .text {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .truth {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .chip {
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    padding: 0 0.5rem;
    color: var(--text-2);
  }
  .chip.is-right {
    color: var(--text);
    border-color: var(--text-2);
  }
  .chip.is-wrong {
    color: var(--c-grad);
    border-color: var(--c-grad);
  }
  .loading {
    margin: 0;
    min-height: 260px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
