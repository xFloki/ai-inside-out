# 0001. Astro, MDX and Svelte 5 islands; plain CSS tokens

Status: accepted · Date: 2026-12-29 · Decided by: planning thread

## Context

The course is mostly prose with a few heavy interactive pieces per page. It must deploy as static
files, work under a base path (GitHub Pages), and be written by many agents without their styles
drifting apart.

## Decision

- **Astro 7** with static output; lessons are **MDX** in a content collection; interactive pieces
  are **Svelte 5** islands (runes, `svelte/motion`).
- Math through `remark-math` and `rehype-katex` on the `unified` processor from
  `@astrojs/markdown-remark` (Astro 7's default processor does not render KaTeX by itself).
- **Plain CSS** with custom properties and Svelte scoped styles. No Tailwind, no UI library.
- SVG rendered by Svelte, Canvas 2D above about 2,000 marks. D3 only as math helpers, never for
  DOM manipulation. Fonts self-hosted through Fontsource.
- TypeScript pinned to `^6` (`@astrojs/check` rejects TypeScript 7).
- Optional in-browser models through `@huggingface/transformers`, always loaded after a click
  that states the download size, always with a precomputed fallback.

## Consequences

Pages ship almost no JavaScript outside the pieces. Svelte needs less code per animated SVG than
React and has tweening built in. Without utility classes, the only way to style is the token set,
which is what keeps twenty authors looking like one. The cost: no ready-made components, so the
kit (`web/src/kit/`) has to exist before lessons can be built.

## Revisit when

`@astrojs/check` supports TypeScript 7, or a piece needs a framework feature Svelte lacks.
