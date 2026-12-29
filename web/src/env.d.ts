/// <reference path="../.astro/types.d.ts" />
/// <reference types="astro/client" />

// svelte-check does not know Astro components; `astro check` resolves the real files.
declare module '*.astro' {
  const component: (props: Record<string, unknown>) => unknown;
  export default component;
}
