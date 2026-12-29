<!--
  The /kit/ gallery: every file in ./demos/*.demo.svelte, grouped.
  A demo exports `meta` ({ name, group, summary, usage }) from a module script
  and its default component is the live example.
-->
<script lang="ts">
  import type { Component } from 'svelte';

  interface DemoMeta {
    name: string;
    group: string;
    summary: string;
    usage?: string;
  }
  interface DemoModule {
    default: Component;
    meta: DemoMeta;
  }

  const modules = import.meta.glob<DemoModule>('./demos/*.demo.svelte', { eager: true });
  const demos = Object.entries(modules)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([file, mod]) => ({
      file: file.replace('./demos/', ''),
      slug: mod.meta.name
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-|-$/g, ''),
      meta: mod.meta,
      Demo: mod.default,
    }));

  const GROUP_ORDER = ['Frame and time', 'Data views', 'Controls', 'Prose', 'Exercises'];
  const groups = [...new Set(demos.map((d) => d.meta.group))]
    .sort((a, b) => ((GROUP_ORDER.indexOf(a) + 99) % 99) - ((GROUP_ORDER.indexOf(b) + 99) % 99))
    .map((name) => ({ name, demos: demos.filter((d) => d.meta.group === name) }));
</script>

<nav class="index" aria-label="Kit components">
  {#each groups as group (group.name)}
    <div>
      <p class="index-group">{group.name}</p>
      <ul>
        {#each group.demos as d (d.file)}
          <li><a href={`#${d.slug}`}>{d.meta.name}</a></li>
        {/each}
      </ul>
    </div>
  {/each}
</nav>

{#each groups as group (group.name)}
  <section class="group">
    <h2>{group.name}</h2>
    {#each group.demos as d (d.file)}
      <article class="demo" id={d.slug}>
        <header>
          <h3>{d.meta.name}</h3>
          <p>{d.meta.summary}</p>
        </header>
        <d.Demo />
        {#if d.meta.usage}
          <details>
            <summary>Usage</summary>
            <pre><code>{d.meta.usage}</code></pre>
          </details>
        {/if}
      </article>
    {/each}
  </section>
{/each}

<style>
  .index {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-5) var(--sp-8);
    padding-block: var(--sp-5);
    border-block: 1px solid var(--rule);
    font-size: var(--fs-1);
  }
  .index-group {
    color: var(--ink-3);
    margin-bottom: var(--sp-2);
  }
  .index ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .group {
    margin-top: var(--sp-8);
  }
  .group > h2 {
    padding-top: var(--sp-4);
    border-top: 1px solid var(--rule-strong);
  }
  .demo {
    margin-top: var(--sp-7);
    scroll-margin-top: 5rem;
  }
  .demo header {
    max-width: var(--w-text);
  }
  .demo header p {
    margin-top: var(--sp-2);
    color: var(--ink-2);
  }
  details {
    margin-top: calc(-1 * var(--sp-3));
    font-size: var(--fs-1);
  }
  summary {
    cursor: pointer;
    color: var(--ink-2);
    width: fit-content;
  }
  pre {
    margin: var(--sp-3) 0 0;
    padding: var(--sp-4);
    background: var(--paper-raised);
    border: 1px solid var(--rule);
    border-radius: var(--r-page);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    font-size: 0.8125rem;
    line-height: 1.55;
  }
</style>
