/**
 * Turns the built site (web/dist) into a folder that works from any address, for a
 * private preview while GitHub Pages is not available:
 *
 *   pnpm run build && node scripts/artifact.mjs /tmp/aio-site
 *
 * - Every link and asset becomes relative, and page links name their index.html.
 * - The base path in the scripts is worked out in the browser.
 * - The lesson data (many small files) is packed into one file per lesson module.
 * - Python for the exercises you program (dist/py) is packed the same way, compressed.
 * - Old font formats and media no page uses are left out.
 */
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { gzipSync } from 'node:zlib';
import { DIST } from './lib/server.mjs';

const out = path.resolve(process.argv[2] ?? '/tmp/aio-site');
const SITE = '/ai-inside-out';
const ABOUT =
  'AI Inside Out, an interactive course that explains how AI works by opening it up. Pick a lesson from the course map, play with its live diagrams, answer the exercises and take the module test. Topics go from linear regression and neural networks to transformers, RAG and agents. A preview of the course website.';
const LEFT_OUT_FONTS =
  /(vietnamese|KaTeX_Fraktur|KaTeX_Script|KaTeX_Typewriter|KaTeX_SansSerif).*\.woff2$/;
const walk = (dir) =>
  fs
    .readdirSync(dir, { withFileTypes: true })
    .flatMap((e) => (e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));

fs.rmSync(out, { recursive: true, force: true });
const files = walk(DIST).map((f) => path.relative(DIST, f));
const sources = files.filter((f) => /\.(html|js)$/.test(f) && !f.startsWith('pagefind/'));
const allText = sources.map((f) => fs.readFileSync(path.join(DIST, f), 'utf8')).join('\n');

/** Runs before anything else on every page. */
function bootstrap(up) {
  return `<script>(() => {
  const root = new URL(${JSON.stringify(up)}, document.baseURI);
  globalThis.__AIO_BASE = root.href.replace(/[?#].*$/, '').replace(/\\/+$/, '');
  const packs = {};
  const plainFetch = globalThis.fetch.bind(globalThis);
  globalThis.fetch = async (input, init) => {
    const url = new URL(typeof input === 'string' ? input : (input.url ?? String(input)), document.baseURI).href;
    const file0 = url.startsWith(__AIO_BASE + '/') ? url.slice(__AIO_BASE.length + 1).split(/[?#]/)[0] : '';
    if (!/^(data|pagefind)\\//.test(file0)) return plainFetch(input, init);
    const hit = file0.replace(/^data\\//, '');
    const module = hit.split('/')[0];
    packs[module] ??= plainFetch(__AIO_BASE + '/data/' + module + '.json').then((r) => r.json());
    const file = (await packs[module])[hit.slice(module.length + 1)];
    if (file === undefined) return new Response('Not found', { status: 404 });
    if (typeof file === 'string') {
      const bytes = Uint8Array.from(atob(file), (c) => c.charCodeAt(0));
      return new Response(bytes);
    }
    return new Response(JSON.stringify(file), { headers: { 'content-type': 'application/json' } });
  };
  // Pictures among the lesson data are in the packs too, where an <img> cannot reach them.
  addEventListener('error', async (event) => {
    const img = event.target;
    if (img?.tagName !== 'IMG' || !img.src.startsWith(__AIO_BASE + '/data/')) return;
    const wanted = img.src;
    const reply = await fetch(wanted);
    if (!reply.ok) return;
    const reader = new FileReader();
    reader.onload = () => { if (img.src === wanted) img.src = reader.result; };
    reader.readAsDataURL(new Blob([await reply.arrayBuffer()], { type: 'image/jpeg' }));
  }, true);
  addEventListener('click', (event) => {
    const link = event.target.closest?.('a[href]');
    if (!link) return;
    const url = new URL(link.href);
    if (link.href.startsWith(__AIO_BASE + '/') && url.pathname.endsWith('/')) {
      url.pathname += 'index.html';
      link.href = url.href;
    }
  }, true);
})();</script>`;
}

// Built files get short, numbered names: a/1.js, a/2.js, a/1.woff2, …
const short = new Map();
const counts = {};
for (const file of files) {
  if (!file.startsWith('_astro/') || !/\.(js|woff2)$/.test(file)) continue;
  const ext = path.extname(file);
  if (LEFT_OUT_FONTS.test(file)) continue;
  counts[ext] = (counts[ext] ?? 0) + 1;
  short.set(path.basename(file), `${counts[ext]}${ext}`);
}
const names = new RegExp([...short.keys()].map((n) => n.replace(/[.$+]/g, '\\$&')).join('|'), 'g');
const rename = (text) => text.replace(names, (n) => short.get(n));

/** Runs first in Python's worker: it takes the binary files out of the pack, compressed. */
const pythonFromPack = `{
  const pack = new URL('../data/py.json', self.location.href);
  const plain = self.fetch.bind(self);
  let files;
  const load = async () => {
    const reply = await plain(pack);
    const parts = [];
    let done = 0;
    for (const reader = reply.body.getReader(); ; ) {
      const { value, done: end } = await reader.read();
      if (end) break;
      parts.push(value);
      done += value.byteLength;
      self.postMessage({ kind: 'progress', done, total: PACK_SIZE });
    }
    return JSON.parse(await new Blob(parts).text());
  };
  self.fetch = async (input, init) => {
    const file = String(input?.url ?? input).split('/').pop();
    const packed = (await (files ??= load()))[file];
    if (!packed) return plain(input, init);
    const bytes = Uint8Array.from(atob(packed), (c) => c.charCodeAt(0));
    const type = file.endsWith('.wasm') ? 'application/wasm' : 'application/octet-stream';
    return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip')), {
      headers: { 'content-type': type },
    });
  };
}
`;

/**
 * What a lazy import() asks for in advance: a list of files, used by number. The scripts end up in
 * one bundle, so only the style sheets stay, and those are copied as files.
 */
const lazyStyles = new Set();
function onlyStyles(js) {
  const list = js.match(/__vite__mapDeps=[^[]*?(\[(?:"[^"]*",?)+\])/)?.[1];
  if (!list) return js;
  const deps = JSON.parse(list);
  return js.replace(/__vite__mapDeps\(\[([\d,]*)\]\)/g, (_, numbers) => {
    const styles = numbers.split(',').filter((n) => deps[n]?.endsWith('.css'));
    for (const n of styles) lazyStyles.add(deps[n]);
    return `__vite__mapDeps([${styles}])`;
  });
}

const packs = {};
let kept = 0;
for (const file of files) {
  if (/\.(ttf|woff)$/.test(file)) continue;
  if (LEFT_OUT_FONTS.test(file)) continue;
  if (/^pagefind\/(?!pagefind\.js$)/.test(file)) {
    // Search fetches these; the UI bundles of Pagefind are not used.
    if (!/\.(js|css)$/.test(file)) {
      (packs.pagefind ??= {})[file.slice('pagefind/'.length)] = fs
        .readFileSync(path.join(DIST, file))
        .toString('base64');
    }
    continue;
  }
  if (file.endsWith('.css')) continue; // set inline in each page, below
  if (file.startsWith('media/') && !allText.includes(file)) continue;
  const from = path.join(DIST, file);
  if (file.startsWith('data/')) {
    const [, module, ...rest] = file.split('/');
    const raw = fs.readFileSync(from);
    (packs[module] ??= {})[rest.join('/')] = file.endsWith('.json')
      ? JSON.parse(raw.toString('utf8'))
      : raw.toString('base64');
    continue;
  }
  if (/^py\/.*\.(wasm|zip|json|py)$/.test(file)) {
    (packs.py ??= {})[file.slice(3)] = gzipSync(fs.readFileSync(from), { level: 9 }).toString(
      'base64',
    );
    continue;
  }
  // Names that start with an underscore are reserved where the preview is hosted.
  const to = path.join(out, rename(file.replace(/^_astro\//, 'a/')));
  fs.mkdirSync(path.dirname(to), { recursive: true });
  kept++;
  if (file.endsWith('.html')) {
    const up = '../'.repeat(file.split('/').length - 1) || './';
    const html = fs
      .readFileSync(from, 'utf8')
      .replace(/<link rel="stylesheet" href="\/ai-inside-out\/([^"]+)"[^>]*>/g, (_, css) => {
        const text = fs.readFileSync(path.join(DIST, css), 'utf8');
        return `<style>${text.replace(/url\((["']?)(?:\/ai-inside-out\/_astro\/|\.\/)?(?!data:|#)([^)"']+)\1\)/g, `url(${up}a/$2)`)}</style>`;
      })
      .replace(new RegExp(`="${SITE}(/[^"#]*)?(#[^"]*)?"`, 'g'), (_, p = '/', hash = '') => {
        const page = (p.endsWith('/') ? `${p}index.html` : p).replace(/^\/_astro\//, '/a/');
        return `="${up}${page.slice(1)}${hash}"`;
      })
      .replace(/<head>/, `<head>${bootstrap(up)}`);
    const described =
      file === 'index.html'
        ? html.replace('</title>', `</title><meta name="claude:search" content="${ABOUT}">`)
        : html;
    fs.writeFileSync(to, rename(described));
  } else if (file.endsWith('.js') && !file.startsWith('pagefind/')) {
    const js = onlyStyles(fs.readFileSync(from, 'utf8')).replace(
      /([`"'])\/ai-inside-out\/?\1/g,
      '(globalThis.__AIO_BASE+"/")',
    );
    if (js.includes('/ai-inside-out/')) console.warn(`check ${file}: a fixed base path is left`);
    fs.writeFileSync(to, rename(js.replaceAll('_astro/', 'a/')));
  } else fs.copyFileSync(from, to);
}
for (const css of lazyStyles) {
  const text = fs
    .readFileSync(path.join(DIST, css), 'utf8')
    .replaceAll('/ai-inside-out/_astro/', './');
  fs.writeFileSync(path.join(out, css.replace(/^_astro\//, 'a/')), rename(text));
}
const worker = path.join(out, 'py/worker.js');
fs.writeFileSync(
  worker,
  pythonFromPack.replace('PACK_SIZE', String(JSON.stringify(packs.py).length)) +
    fs.readFileSync(worker, 'utf8'),
);
for (const [module, pack] of Object.entries(packs)) {
  fs.mkdirSync(path.join(out, 'data'), { recursive: true });
  fs.writeFileSync(path.join(out, 'data', `${module}.json`), JSON.stringify(pack));
  kept++;
}

/**
 * One script for every piece: the preview takes a limited number of files, and the build
 * makes one or more per component. Pages then ask for `app.js` and an export of it.
 */
const viteOf = createRequire(createRequire(import.meta.url).resolve('astro/package.json'));
const { rolldown } = createRequire(viteOf.resolve('vite'))('rolldown');
const pages = walk(out).filter((f) => f.endsWith('.html'));
const html = pages.map((f) => fs.readFileSync(f, 'utf8')).join('\n');
const used = (attribute) => [
  ...new Set(
    [...html.matchAll(new RegExp(`${attribute}="[^"]*?a/(\\d+)\\.js"`, 'g'))].map((m) => m[1]),
  ),
];
const from = path.join(out, 'a');
const [renderer] = used('renderer-url');
const app = path.join(from, 'app-entry.js');
fs.writeFileSync(
  app,
  [
    `export { default } from './${renderer}.js';`,
    ...used('component-url').map((n) => `export * as m${n} from './${n}.js';`),
  ].join('\n'),
);
const bundle = await rolldown({
  input: {
    app,
    ...Object.fromEntries(used('src').map((n) => [`page-${n}`, path.join(from, `${n}.js`)])),
  },
  external: (id) => id.includes('pagefind'),
});
const made = await bundle.generate({
  format: 'esm',
  minify: true,
  entryFileNames: '[name].js',
  chunkFileNames: 'part-[name].js',
});
for (const f of fs.readdirSync(from)) if (f.endsWith('.js')) fs.rmSync(path.join(from, f));
for (const chunk of made.output) fs.writeFileSync(path.join(from, chunk.fileName), chunk.code);
for (const page of pages) {
  const text = fs
    .readFileSync(page, 'utf8')
    .replace(/<astro-island[^>]*>/g, (tag) => {
      const n = tag.match(/component-url="[^"]*?a\/(\d+)\.js"/)?.[1];
      if (!n) return tag;
      return tag
        .replace(/((?:component|renderer)-url="[^"]*?a\/)\d+\.js"/g, '$1app.js"')
        .replace(/component-export="([^"]*)"/, `component-export="m${n}.$1"`);
    })
    .replace(/<link rel="modulepreload"[^>]*>/g, '')
    .replace(/(<script type="module" src="[^"]*?a\/)(\d+\.js")/g, '$1page-$2');
  fs.writeFileSync(page, text);
}
kept = walk(out).length;

const size = walk(out).reduce((n, f) => n + fs.statSync(f).size, 0);
console.log(`${kept} files, ${(size / 1e6).toFixed(1)} MB → ${out}`);
