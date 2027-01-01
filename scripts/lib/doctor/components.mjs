// Rules for a lesson's components and helpers, web/src/lessons/<lessonId>/.

import path from 'node:path';
import { checkScaffoldTodos } from './prose.mjs';
import { read, walk } from './repo.mjs';
import { error, scan, warn } from './report.mjs';
import { checkWebImports } from './web-imports.mjs';

let tokenCache = null;
/** Custom properties defined by the design system (web/src/styles/*.css). Null if there are none yet. */
function designTokens() {
  if (tokenCache !== null) return tokenCache || null;
  const defined = new Set();
  for (const file of walk('web/src/styles').filter((f) => f.endsWith('.css'))) {
    for (const match of read(file).matchAll(/(--[A-Za-z0-9_-]+)\s*:/g)) defined.add(match[1]);
  }
  tokenCache = defined.size ? defined : false;
  return tokenCache || null;
}

const COLOR_PROPERTY =
  '(?:color|fill|stroke|background|background-color|border|border-[a-z-]+|outline|outline-color|stop-color|flood-color|caret-color|accent-color|text-decoration-color|box-shadow|text-shadow)';
const COLOR_NAMES =
  '(?:white|black|red|green|blue|yellow|orange|purple|pink|gr[ae]y|cyan|magenta|teal|navy|lime|maroon|olive|silver|gold|crimson|tomato|coral|salmon|violet|indigo|turquoise|steelblue|dodgerblue|hotpink|limegreen|orangered|royalblue|skyblue|slategr[ae]y|lightgr[ae]y|darkgr[ae]y|dimgr[ae]y|whitesmoke)';

export function checkComponents(id, files, { shared = false } = {}) {
  const tokens = designTokens();
  for (const file of files) {
    if (!/\.(svelte|ts|js|mjs|astro|css)$/.test(file)) continue;
    const isTest = /\.(test|spec)\.[a-z]+$/.test(file);
    const text = read(file);

    // raw colors
    const colorFix =
      'Lesson components use design tokens only: var(--c-token | --c-vector | --c-attention | --c-param | --c-grad | --c-prob | --c-tool) for data, and the surface tokens for everything else. For a tint, use color-mix(in oklab, var(--c-vector) 30%, transparent). In SVG or inline styles use kindVar(kind), kindMix(kind, strength) or signMix(value) from @kit. For canvas, read the color with readToken(element, "--grid") or kindColor(element, kind) from @kit and redraw with onThemeChange. See docs/DESIGN.md.';
    if (!isTest) {
      scan(
        text,
        /(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b(?![\w-])/g,
        'raw-color',
        (match, line) => {
          const lineText = text.split('\n')[line - 1];
          // "#abc" inside a URL fragment or an id selector is not a color.
          if (
            new RegExp(
              `(?:href|xlink:href|url\\(|getElementById|querySelector(?:All)?)[^\\n]*${match[0]}`,
            ).test(lineText)
          )
            return;
          error('raw-color', id, file, line, `Raw color ${match[0]}.`, colorFix);
        },
      );
      scan(
        text,
        /\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(\s*[-\d.]/g,
        'raw-color',
        (match, line) => {
          error('raw-color', id, file, line, `Raw color function ${match[0].trim()}…).`, colorFix);
        },
      );
      scan(
        text,
        new RegExp(
          `(?<![\\w-])${COLOR_PROPERTY}\\s*[:=]\\s*["'\`]?\\s*${COLOR_NAMES}\\b(?!\\s*[-(\\w])`,
          'gi',
        ),
        'raw-color',
        (match, line) => {
          error('raw-color', id, file, line, `Named color in "${match[0].trim()}".`, colorFix);
        },
      );
    }

    // unknown tokens
    if (tokens) {
      const local = new Set([...text.matchAll(/(--[A-Za-z0-9_-]+)\s*[:=]/g)].map((m) => m[1]));
      for (const match of text.matchAll(/style:(--[A-Za-z0-9_-]+)/g)) local.add(match[1]);
      for (const match of text.matchAll(/setProperty\(\s*['"`](--[A-Za-z0-9_-]+)/g))
        local.add(match[1]);
      scan(text, /var\(\s*(--[A-Za-z0-9_-]+)/g, 'unknown-token', (match, line) => {
        if (tokens.has(match[1]) || local.has(match[1])) return;
        const family = match[1].split('-').slice(0, 3).join('-');
        const close = [...tokens].filter((t) => t.startsWith(family)).slice(0, 8);
        error(
          'unknown-token',
          id,
          file,
          line,
          `var(${match[1]}) is not a design token.`,
          `It is not defined in web/src/styles/ and not set in this file, so it would resolve to nothing. ${close.length ? `Tokens that start alike: ${close.join(', ')}.` : 'See docs/DESIGN.md for the token list.'}`,
        );
      });
    }

    // base-path safety
    scan(text, /\bfetch\(\s*(["'`])(\/[^"'`]*)/g, 'base-path', (match, line) => {
      error(
        'base-path',
        id,
        file,
        line,
        `fetch("${match[2]}…") uses a hard-coded absolute path.`,
        'Load exported data with loadData(lessonId, file) from @core/data, or build the URL with dataUrl() / asset() from @core/paths. The site is served under a base path.',
      );
    });
    scan(
      text,
      /\b(?:href|src|poster|action)\s*=\s*(["'])(\/[^"'/][^"']*|\/)\1/g,
      'base-path',
      (match, line) => {
        error(
          'base-path',
          id,
          file,
          line,
          `${match[0]} is a hard-coded absolute path.`,
          'Use href(), lessonHref(), asset(), dataUrl() or mediaUrl() from @core/paths so the base path is added.',
        );
      },
    );
    scan(text, /import\.meta\.env\.BASE_URL/g, 'base-path', (match, line) => {
      error(
        'base-path',
        id,
        file,
        line,
        'Uses import.meta.env.BASE_URL directly.',
        'BASE_URL has no trailing slash with our config, which is easy to get wrong. Go through the helpers in @core/paths.',
      );
    });

    // nothing from other hosts at runtime
    scan(
      text,
      /(?:\bfetch\(\s*|\bimport\(\s*|\bsrc\s*=\s*|\bnew\s+Worker\(\s*)(["'`])(https?:\/\/[^"'`\s]+)/g,
      'remote-url',
      (match, line) => {
        error(
          'remote-url',
          id,
          file,
          line,
          `Loads ${match[2]} at runtime.`,
          'The site is static and self-contained: no CDNs, no third-party requests. Add the file to the repo through export.py, or use an npm package. The only allowed downloads are optional models through @huggingface/transformers, started by a click that states the size.',
        );
      },
    );

    checkWebImports(id, file, text);

    if (file.endsWith('.svelte')) {
      const runesFix =
        'This project uses Svelte 5 runes: `let { value } = $props()`, `$state`, `$derived`, `$effect`, `onclick={…}`, and snippets ({#snippet} / {@render}) instead of slots.';
      const checks = [
        [/^\s*export\s+let\s+\w+/gm, '`export let` (Svelte 4 props)'],
        [/^\s*\$:\s/gm, '`$:` reactive statement (Svelte 4)'],
        [/\son:[a-z]+(?:\|[a-z|]+)?\s*=/g, '`on:event` directive (Svelte 4)'],
        [/\bcreateEventDispatcher\b/g, '`createEventDispatcher` (Svelte 4)'],
        [/<slot[\s/>]/g, '`<slot>` (Svelte 4)'],
      ];
      for (const [pattern, what] of checks) {
        scan(text, pattern, 'svelte-runes', (match, line) =>
          error('svelte-runes', id, file, line, `Uses ${what}.`, runesFix),
        );
      }
      const name = path.basename(file, '.svelte');
      if (!/^[A-Z][A-Za-z0-9]*$/.test(name))
        error(
          'svelte-runes',
          id,
          file,
          null,
          `Component file "${name}.svelte" is not PascalCase.`,
          'Name component files like the component: AttentionHeatmap.svelte.',
        );
    }

    if (!isTest && !shared) {
      scan(text, /\b(setInterval|setTimeout)\s*\(/g, 'wall-clock', (match, line) => {
        warn(
          'wall-clock',
          id,
          file,
          line,
          `Uses ${match[1]}().`,
          'A scene must be a function of time or step so it can be paused, scrubbed and captured frame by frame. Drive animation with the kit\'s Scene (or a Tween), not with timers. Add "doctor-allow wall-clock: reason" if this timer is not animation (for example a debounce).',
        );
      });
    }

    checkScaffoldTodos(id, file, text);
  }
}
