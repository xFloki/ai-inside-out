#!/usr/bin/env node
// Screenshot one page (or one element) of the built site. A quick way to look at
// your work; `pnpm verify <lessonId>` is the full check.
//
//   node scripts/shot.mjs /kit/ out.png
//   node scripts/shot.mjs /kit/ out.png --width 360 --theme dark
//   node scripts/shot.mjs /kit/ out.png --selector '#piece-kit-heatmap'
//   AIO_DIST=/tmp/my-build node scripts/shot.mjs / out.png     (a build made with --outDir)
//
// Options: --width <px> (1280), --height <px> (900), --theme light|dark, --viewport
// (only the first screen instead of the full page), --selector <css>, --scale <n> (1).
import { chromium } from 'playwright-core';
import { serveDist, chromePath } from './lib/server.mjs';

const args = process.argv.slice(2);
const positional = [];
const opt = { width: 1280, height: 900, theme: 'light', viewport: false, selector: null, scale: 1 };
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--viewport') opt.viewport = true;
  else if (a.startsWith('--')) opt[a.slice(2)] = args[++i];
  else positional.push(a);
}
const [route = '/', out = 'shot.png'] = positional;

const server = await serveDist();
const browser = await chromium.launch({ executablePath: chromePath(), args: ['--no-sandbox'] });
try {
  const page = await browser.newPage({
    viewport: { width: Number(opt.width), height: Number(opt.height) },
    deviceScaleFactor: Number(opt.scale),
  });
  page.on('console', (m) => m.type() === 'error' && console.log('console error:', m.text()));
  page.on('pageerror', (e) => console.log('page error:', e.message));
  const sep = route.includes('?') ? '&' : '?';
  await page.goto(`${server.url}${route}${sep}theme=${opt.theme}`, { waitUntil: 'networkidle' });
  // Scroll through the page so islands that hydrate when visible do so.
  await page.evaluate(async () => {
    for (let y = 0; y < document.body.scrollHeight; y += 500) {
      window.scrollTo(0, y);
      await new Promise((r) => setTimeout(r, 50));
    }
    window.scrollTo(0, 0);
  });
  await page.waitForTimeout(300);
  if (opt.selector) {
    const el = page.locator(opt.selector).first();
    await el.scrollIntoViewIfNeeded();
    await page.waitForTimeout(150);
    await el.screenshot({ path: out });
  } else {
    await page.screenshot({ path: out, fullPage: !opt.viewport });
  }
  console.log(`wrote ${out}`);
} finally {
  await browser.close();
  await server.close();
}
