import { defineConfig } from 'astro/config';
import mdx from '@astrojs/mdx';
import svelte from '@astrojs/svelte';
import { unified } from '@astrojs/markdown-remark';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import remarkSvgText from './src/lib/remark-svg-text';

// The site must work under any base path (GitHub Pages project site, a custom
// domain, a preview server). Never hard-code "/" in links: use href(), asset()
// and loadData() from src/lib/core/paths.ts.
export default defineConfig({
  site: process.env.SITE_URL ?? 'https://xfloki.github.io',
  base: process.env.BASE_PATH ?? '/ai-inside-out',
  trailingSlash: 'always',
  integrations: [svelte(), mdx()],
  markdown: {
    processor: unified({
      remarkPlugins: [remarkMath, remarkSvgText],
      rehypePlugins: [rehypeKatex],
    }),
    shikiConfig: {
      themes: { light: 'github-light', dark: 'github-dark-dimmed' },
      defaultColor: false,
    },
  },
  vite: {
    server: { fs: { allow: ['..'] } },
  },
});
