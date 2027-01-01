#!/usr/bin/env node
// Loads built pages in headless Chrome and fails on anything a reader would trip over.
//
//   pnpm verify m04_transformer/l05_build_a_gpt          (from the repo root or from web/)
//   node scripts/verify.mjs /kit/ / --no-build
//   node scripts/verify.mjs --all
//
// Each page is opened three ways: desktop 1280×900 light, mobile 360×740 light, desktop dark.
// What is checked, where screenshots go and how to read a failure: scripts/README.md.
import fs from 'node:fs';
import path from 'node:path';
import {
  BASE,
  DeadlineError,
  Failure,
  UsageError,
  WEB_ROOT,
  bold,
  dim,
  discoverLessonPages,
  green,
  launchBrowser,
  parseArgs,
  parseTarget,
  pieceSelector,
  prepareSite,
  red,
  resolveDist,
  runMain,
  scrollThrough,
  seconds,
  sleep,
  startWatchdog,
  waitForHydration,
  withDeadline,
  withQuery,
  yellow,
} from './lib/site.mjs';

const USAGE = `Usage: node scripts/verify.mjs <lessonId | /route/> [more ids or routes…] [options]

  <lessonId>        for example m04_transformer/l05_build_a_gpt
  </route/>         a page that is not a lesson, for example /kit/ or /

Options:
  --all             every built lesson page, plus / and /kit/
  --jobs <n>        pages checked at the same time (default: 3 with --all, otherwise 1). With more
                    than one, a page that fails is checked again alone; if it then passes, the
                    summary calls it flaky and shows what failed
  --shard <i/n>     with --all, check only part i of n of the pages (CI runs the parts side by side)
  --no-build        use the existing build instead of running astro build (drafts included) first
  --out <dir>       where screenshots go (default: web/.verify)
  --out-dir <dir>   build into and serve this folder instead of web/dist (or set AIO_DIST)`;

const DESKTOP = {
  viewport: { width: 1280, height: 900 },
  deviceScaleFactor: 1,
  colorScheme: 'light',
};
const CONFIGS = [
  {
    name: 'desktop',
    label: 'desktop 1280×900 light',
    theme: 'light',
    structural: true,
    pieceShots: true,
    context: DESKTOP,
  },
  {
    name: 'mobile',
    label: 'mobile 360×740 light',
    theme: 'light',
    drawingLabels: true,
    pieceShots: true,
    context: {
      viewport: { width: 360, height: 740 },
      deviceScaleFactor: 2,
      isMobile: true,
      hasTouch: true,
      colorScheme: 'light',
    },
  },
  // The system stays light here on purpose: ?theme=dark must be enough to turn everything dark.
  {
    name: 'dark',
    label: 'desktop 1280×900 dark',
    theme: 'dark',
    pieceShots: false,
    context: DESKTOP,
  },
];

const ALL_JOBS = 3; // The container has 4 CPUs, and each page keeps a browser busy.
const MAX_JOBS = 8;
const HYDRATION_TIMEOUT_MS = 5000;
const CONFIG_DEADLINE_MS = 45_000; // One page in one configuration. A healthy page needs 1 to 3 s.
const MAX_SHOT_PX = 16000; // Chrome cannot paint a taller screenshot in one piece.

const clip = (text, max = 400) => {
  const flat = String(text).replace(/\s+/g, ' ').trim();
  return flat.length > max ? `${flat.slice(0, max)}…` : flat;
};
const safeName = (id) => String(id).replace(/[^a-zA-Z0-9._-]+/g, '-');

// ---------------------------------------------------------------------------------- one page

/** Runs in the page. Everything the checks need, gathered in one round trip. */
function inspectPage() {
  const de = document.documentElement;
  const describe = (el) => {
    const one = (node) => {
      let s = node.tagName.toLowerCase();
      if (node.id) s += `#${node.id}`;
      const classes = [...node.classList].filter((c) => !/^(svelte|astro)-/.test(c)).slice(0, 2);
      if (classes.length) s += `.${classes.join('.')}`;
      return s;
    };
    const chain = [one(el)];
    for (
      let p = el.parentElement, n = 0;
      p && p !== document.body && n < 2;
      p = p.parentElement, n++
    ) {
      chain.unshift(one(p));
    }
    return chain.join(' > ');
  };

  // Horizontal overflow: which elements stick out past the right edge?
  const viewport = de.clientWidth;
  const overflow = { scrollWidth: de.scrollWidth, viewport, offenders: [] };
  if (de.scrollWidth > viewport + 1) {
    const hiddenByAncestor = (el) => {
      for (let p = el.parentElement; p && p !== de; p = p.parentElement) {
        const style = getComputedStyle(p);
        if (p !== document.body && style.overflowX !== 'visible') return true; // clipped or scrolls inside
        if (style.position === 'fixed') return true; // fixed boxes do not widen the page
      }
      return getComputedStyle(el).position === 'fixed';
    };
    const wide = [];
    for (const el of document.body.querySelectorAll('*')) {
      const rect = el.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) continue;
      if (rect.right <= viewport + 1) continue;
      if (hiddenByAncestor(el)) continue;
      wide.push({ el, right: rect.right, width: rect.width });
    }
    // Keep the culprits: an element is only a symptom if something inside it reaches as far.
    const culprits = wide.filter(
      (a) => !wide.some((b) => b.el !== a.el && a.el.contains(b.el) && b.right >= a.right - 1),
    );
    culprits.sort((a, b) => b.right - a.right);
    const seen = new Set();
    for (const c of culprits) {
      const what = describe(c.el);
      if (seen.has(what)) continue;
      seen.add(what);
      const piece = c.el.closest('[data-piece]')?.getAttribute('data-piece') ?? null;
      const text = (c.el.textContent ?? '').replace(/\s+/g, ' ').trim().slice(0, 40);
      overflow.offenders.push({
        what,
        right: Math.round(c.right),
        width: Math.round(c.width),
        piece,
        text,
      });
      if (overflow.offenders.length >= 5) break;
    }
  }

  const pieceEls = [...document.querySelectorAll('[data-piece]')];
  const pieces = pieceEls.map((el) => {
    const rect = el.getBoundingClientRect();
    return {
      id: el.getAttribute('data-piece'),
      hydrated: el.getAttribute('data-hydrated') === 'true',
      visible: rect.width > 0 && rect.height > 0,
    };
  });

  // Text a reader can see inside a piece that says "undefined" or "NaN".
  const badText = [];
  for (const el of pieceEls) {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const value = node.nodeValue ?? '';
      if (!/(^|[^\w$.])(undefined|NaN)(?![\w$])/.test(value)) continue;
      const parent = node.parentElement;
      if (!parent || parent.closest('script, style, template, code, pre')) continue;
      if (parent.checkVisibility && !parent.checkVisibility({ visibilityProperty: true })) continue;
      badText.push({
        piece: el.getAttribute('data-piece'),
        text: value.replace(/\s+/g, ' ').trim().slice(0, 80),
      });
      if (badText.length >= 10) break;
    }
  }

  const lessonEl = document.querySelector('[data-lesson]');
  const links = [...document.querySelectorAll('a[href]')].map((a) => ({
    raw: a.getAttribute('href'),
    abs: a.href,
    text: (a.textContent ?? '').replace(/\s+/g, ' ').trim().slice(0, 40),
  }));
  const samePageHashes = {};
  for (const a of document.querySelectorAll('a[href]')) {
    let url;
    try {
      url = new URL(a.href);
    } catch {
      continue;
    }
    if (url.origin !== location.origin || url.pathname !== location.pathname || url.hash.length < 2)
      continue;
    let id = url.hash.slice(1);
    try {
      id = decodeURIComponent(id);
    } catch {
      // Keep the raw hash.
    }
    samePageHashes[url.hash] = Boolean(
      document.getElementById(id) || document.getElementsByName(id).length,
    );
  }

  return {
    title: document.title,
    lesson: lessonEl
      ? { id: lessonEl.getAttribute('data-lesson'), status: lessonEl.getAttribute('data-status') }
      : null,
    islandCount: document.querySelectorAll('astro-island').length,
    pieces,
    overflow,
    badText,
    imagesWithoutAlt: [...document.querySelectorAll('img:not([alt])')].map(
      (img) => img.getAttribute('src') ?? describe(img),
    ),
    links,
    samePageHashes,
    height: de.scrollHeight,
  };
}

/**
 * Runs in the page. Labels of prose drawings (Sketch, Tile, KeyIdea) that do not fit: text in a
 * drawing grows to 16 units on a phone (base.css), so a label that fits on a desktop can leave its
 * box, run off the drawing or touch its neighbor.
 */
function inspectDrawingLabels() {
  const short = (value) => value.replace(/\s+/g, ' ').trim().slice(0, 60);
  const overlap = (a, b) => ({
    x: Math.min(a.right, b.right) - Math.max(a.left, b.left),
    y: Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top),
  });
  const found = [];
  for (const svg of document.querySelectorAll('.sketch-svg')) {
    const frame = svg.getBoundingClientRect();
    if (!frame.width) continue; // in a closed tab
    const boxes = [...svg.querySelectorAll('rect')].map((el) => el.getBoundingClientRect());
    // Boxes are often drawn as "M x y h w v h h -w z" subpaths of one path.
    const m = svg.getScreenCTM();
    const box =
      /M\s*(-?[\d.]+)[\s,]+(-?[\d.]+)\s*h\s*([\d.]+)\s*v\s*([\d.]+)\s*h\s*-\s*([\d.]+)\s*z/gi;
    for (const el of svg.querySelectorAll('path:not([transform])')) {
      if (el.closest('g[transform]')) continue;
      for (const match of (el.getAttribute('d') ?? '').matchAll(box)) {
        const [x, y, w, h] = match.slice(1).map(Number);
        boxes.push({
          left: m.a * x + m.e,
          right: m.a * (x + w) + m.e,
          top: m.d * y + m.f,
          bottom: m.d * (y + h) + m.f,
        });
      }
    }
    const labels = [...svg.querySelectorAll('text')]
      .map((el) => ({ text: short(el.textContent ?? ''), rect: el.getBoundingClientRect() }))
      .filter((label) => label.text && label.rect.width);
    const alt = short(svg.getAttribute('aria-label') ?? '');
    labels.forEach(({ text, rect }, i) => {
      const add = (problem) => found.push({ alt, text, problem });
      if (rect.right > frame.right + 1 || rect.left < frame.left - 1) add('runs off the drawing');
      const crossed = boxes.some((b) => {
        const o = overlap(rect, b);
        return o.x > 1 && o.y > 3 && (rect.left < b.left || rect.right > b.right);
      });
      if (crossed) add('crosses the edge of a box');
      for (const other of labels.slice(i + 1)) {
        const o = overlap(rect, other.rect);
        if (o.x > 1 && o.y > 4) add(`touches the label "${other.text}"`);
      }
    });
  }
  return found;
}

/** The cheap dead-link check: does each internal link point at a file that exists in dist? */
function checkLinks(info, { origin, dist, pagePath }) {
  const problems = [];
  const htmlCache = new Map();
  const seen = new Set();
  const readHtml = (file) => {
    if (!htmlCache.has(file)) htmlCache.set(file, fs.readFileSync(file, 'utf8'));
    return htmlCache.get(file);
  };
  for (const link of info.links) {
    if (seen.has(link.raw)) continue;
    seen.add(link.raw);
    let url;
    try {
      url = new URL(link.abs);
    } catch {
      problems.push({
        level: 'fail',
        msg: `link href="${link.raw}" ("${link.text}") is not a valid URL`,
      });
      continue;
    }
    if (!/^https?:$/.test(url.protocol) || url.origin !== origin) continue; // external, mailto, …
    let pathname;
    try {
      pathname = decodeURIComponent(url.pathname);
    } catch {
      pathname = url.pathname;
    }
    if (BASE && pathname !== BASE && !pathname.startsWith(`${BASE}/`)) {
      problems.push({
        level: 'fail',
        msg: `link href="${link.raw}" ("${link.text}") leaves the base path "${BASE}": it will 404 once deployed. Build internal links with href() or lessonHref() from @core/paths`,
      });
      continue;
    }
    const rel = pathname.slice(BASE.length) || '/';
    const onDisk = path.join(dist, rel);
    let htmlFile = null;
    if (rel.endsWith('/')) {
      htmlFile = path.join(onDisk, 'index.html');
      if (!fs.existsSync(htmlFile)) {
        problems.push({
          level: 'fail',
          msg: `dead link: href="${link.raw}" ("${link.text}") points at ${rel}, which is not in the build. Is the target a lesson that does not exist yet? Link only to pages that are built`,
        });
        continue;
      }
    } else if (fs.existsSync(onDisk) && fs.statSync(onDisk).isFile()) {
      if (onDisk.endsWith('.html')) htmlFile = onDisk;
    } else if (fs.existsSync(path.join(onDisk, 'index.html'))) {
      problems.push({
        level: 'warn',
        msg: `link href="${link.raw}" ("${link.text}") lacks the trailing slash every page URL has (use href() from @core/paths)`,
      });
      htmlFile = path.join(onDisk, 'index.html');
    } else {
      problems.push({
        level: 'fail',
        msg: `dead link: href="${link.raw}" ("${link.text}") points at ${rel}, which is not in the build`,
      });
      continue;
    }
    // Anchors: checked in the live DOM for this page, in the built HTML for other pages.
    if (url.hash.length > 1) {
      let ok = true;
      if (pathname === pagePath) ok = info.samePageHashes[url.hash] !== false;
      else if (htmlFile) {
        let id = url.hash.slice(1);
        try {
          id = decodeURIComponent(id);
        } catch {
          // Keep the raw hash.
        }
        const html = readHtml(htmlFile);
        ok =
          html.includes(`id="${id}"`) || html.includes(`id=${id}`) || html.includes(`name="${id}"`);
      }
      if (!ok) {
        problems.push({
          level: 'warn',
          msg: `link href="${link.raw}" ("${link.text}") points at an anchor (${url.hash}) that does not exist on the target page`,
        });
      }
    }
  }
  return problems;
}

async function checkConfig(context, target, config, { server, dist, outDir }) {
  const issues = [];
  const shots = [];
  const url = `${server.url}${withQuery(target.route, { theme: config.theme })}`;
  // Messages name site paths, not this run's port or theme, so equal problems group together.
  const tidy = (msg) =>
    msg.replaceAll(server.origin, '').replace(/[?&]theme=(light|dark)(?=$|[^\w])/g, '');
  const fail = (msg) => issues.push({ level: 'fail', config: config.name, msg: tidy(msg) });
  const warn = (msg) => issues.push({ level: 'warn', config: config.name, msg: tidy(msg) });
  const result = { issues, shots, reachable: false, info: null, pendingIslands: 0 };

  const pagePath = new URL(url).pathname;
  const page = await context.newPage();
  const badResponses = new Set();
  const consoleErrors = [];
  const shortUrl = (u) => (u.startsWith(server.origin) ? u.slice(server.origin.length) : u);

  page.on('console', (message) => {
    if (message.type() !== 'error') return;
    consoleErrors.push({ text: message.text(), url: message.location()?.url ?? '' });
  });
  page.on('pageerror', (error) => {
    const where = (error.stack ?? '').split('\n').find((line) => line.includes('http')) ?? '';
    fail(
      `uncaught error in the page: ${clip(error.message)}${where ? ` (${clip(shortUrl(where.trim()), 160)})` : ''}`,
    );
  });
  page.on('response', (response) => {
    const u = response.url();
    if (response.status() < 400 || /favicon/i.test(u)) return;
    badResponses.add(u);
    if (u === url) return; // The page itself: reported once, below.
    if (u.startsWith(server.origin)) {
      fail(
        `request failed with HTTP ${response.status()}: ${shortUrl(u)}. Data lives in web/public/data/<lessonId>/ ` +
          '(run the lesson export), media in web/public/media/<lessonId>/; build URLs with dataUrl(), mediaUrl() or asset()',
      );
    } else {
      warn(
        `external request failed with HTTP ${response.status()}: ${u}. The site should not need other hosts`,
      );
    }
  });
  page.on('requestfailed', (request) => {
    const u = request.url();
    const reason = request.failure()?.errorText ?? 'failed';
    if (/favicon/i.test(u)) return;
    // Chrome cancels ranged media requests as a matter of course.
    if (reason === 'net::ERR_ABORTED' && ['media', 'other'].includes(request.resourceType()))
      return;
    badResponses.add(u);
    if (u.startsWith(server.origin)) fail(`request failed (${reason}): ${shortUrl(u)}`);
    else
      warn(`external request failed (${reason}): ${u}. The site should work without other hosts`);
  });

  try {
    let response;
    try {
      response = await page.goto(url, { waitUntil: 'load', timeout: 20_000 });
    } catch (error) {
      fail(`the page did not load: ${clip(error.message, 200)}`);
      return result;
    }
    const status = response?.status() ?? 0;
    if (status !== 200) {
      const hint = target.lessonId
        ? ` Is web/src/content/lessons/${target.lessonId}.mdx there, and was the site built with drafts (AIO_DRAFTS=1; verify does that unless --no-build)?`
        : ' Check the route (it is relative to the base path and ends in a slash).';
      fail(`HTTP ${status} for ${shortUrl(url)}.${hint}`);
      return result;
    }
    result.reachable = true;
    await page.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {});

    await scrollThrough(page);
    const pending = await waitForHydration(page, HYDRATION_TIMEOUT_MS);
    result.pendingIslands = pending.islands.length;
    for (const island of pending.islands) {
      fail(
        `island did not hydrate within ${HYDRATION_TIMEOUT_MS / 1000}s: ${island.name ?? 'component'} ` +
          `(component-url ${island.url}, client:${island.client}). Look for an error above; ` +
          'an island inside a display:none container never becomes visible',
      );
    }
    for (const id of pending.pieces) {
      fail(
        `piece "${id}" never reached data-hydrated="true": its island did not run in the browser. ` +
          'Does the component have a client: directive (client:visible) where the page uses it?',
      );
    }
    // Let data that pieces fetch on mount arrive before judging and photographing them.
    await page.waitForLoadState('networkidle', { timeout: 3000 }).catch(() => {});
    await page.evaluate(() => document.fonts.ready.then(() => true)).catch(() => {});

    const info = await page.evaluate(inspectPage);
    result.info = info;

    if (info.overflow.scrollWidth > info.overflow.viewport + 1) {
      const list = info.overflow.offenders.length
        ? info.overflow.offenders
            .map(
              (o) =>
                `\n        ${o.what}${o.piece ? ` (in piece "${o.piece}")` : ''}: right edge at ${o.right}px, ${o.width}px wide` +
                (o.text ? `, text "${o.text}"` : ''),
            )
            .join('')
        : '\n        (no single element found; look for negative margins or 100vw widths)';
      fail(
        `horizontal overflow: the page is ${info.overflow.scrollWidth}px wide in a ${info.overflow.viewport}px viewport. ` +
          `Elements that reach furthest right:${list}`,
      );
    }
    for (const bad of info.badText) {
      warn(
        `piece "${bad.piece}" shows the text "${bad.text}": a value is missing or a calculation went wrong`,
      );
    }

    if (config.drawingLabels) {
      for (const label of await page.evaluate(inspectDrawingLabels)) {
        warn(
          `drawing "${label.alt}": the label "${label.text}" ${label.problem} on a phone. ` +
            'Shorten it or move it: text in a drawing is larger there (16 units, not 12)',
        );
      }
    }

    if (config.structural) {
      if (target.lessonId && info.lesson?.id !== target.lessonId) {
        fail(
          `expected the page of ${target.lessonId}, but it says data-lesson="${info.lesson?.id ?? 'nothing'}". ` +
            'The lesson id and the MDX path must match',
        );
      }
      if (info.lesson && info.pieces.length === 0) {
        const msg = `the lesson has no interactive piece (no [data-piece] element). Every lesson opens with a star piece`;
        if (info.lesson.status === 'draft') warn(`${msg}; allowed only while status is "draft"`);
        else fail(`${msg}, and status is "${info.lesson.status}"`);
      }
      const counts = new Map();
      for (const piece of info.pieces) counts.set(piece.id, (counts.get(piece.id) ?? 0) + 1);
      for (const [id, n] of counts) {
        if (n > 1)
          fail(
            `piece id "${id}" is used ${n} times on this page. Ids must be unique: anchors and capture depend on them`,
          );
        if (!id) fail('a piece has an empty id');
      }
      for (const src of info.imagesWithoutAlt) {
        fail(
          `image without alt text: ${clip(src, 120)}. Describe it, or use alt="" if it is decoration`,
        );
      }
      for (const problem of checkLinks(info, { origin: server.origin, dist, pagePath })) {
        issues.push({ ...problem, config: config.name });
      }
    }

    // Console errors last, so a 404 that is already reported above is not listed twice.
    for (const entry of consoleErrors) {
      if (/favicon/i.test(entry.text) || /favicon/i.test(entry.url)) continue;
      const isLoadNoise = /^Failed to load resource/.test(entry.text);
      if (isLoadNoise && badResponses.has(entry.url)) continue;
      if (isLoadNoise && entry.url && !entry.url.startsWith(server.origin)) continue; // warned above
      fail(`console error: ${clip(entry.text)}${entry.url ? ` (${shortUrl(entry.url)})` : ''}`);
    }

    // Screenshots.
    fs.mkdirSync(outDir, { recursive: true });
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
    const full = path.join(outDir, `${config.name}.png`);
    const dsf = config.context.deviceScaleFactor ?? 1;
    try {
      await page.screenshot({
        path: full,
        fullPage: true,
        scale: info.height * dsf > MAX_SHOT_PX ? 'css' : 'device',
        timeout: 20_000,
      });
      shots.push(full);
      if (info.height > MAX_SHOT_PX) {
        warn(
          `the page is ${info.height}px tall: the full-page screenshot may be incomplete below ${MAX_SHOT_PX}px`,
        );
      }
    } catch (error) {
      warn(`could not take the full-page screenshot: ${clip(error.message, 200)}`);
    }
    if (config.pieceShots) {
      const done = new Set();
      for (const piece of info.pieces) {
        if (!piece.id || done.has(piece.id)) continue;
        done.add(piece.id);
        const file = path.join(outDir, `piece-${safeName(piece.id)}-${config.name}.png`);
        if (!piece.visible) {
          warn(`piece "${piece.id}" has no size here (hidden?), so there is no screenshot of it`);
          continue;
        }
        try {
          await page
            .locator(pieceSelector(piece.id))
            .first()
            .screenshot({ path: file, timeout: 8000 });
          shots.push(file);
        } catch (error) {
          warn(`could not screenshot piece "${piece.id}": ${clip(error.message, 200)}`);
        }
      }
    }
    return result;
  } finally {
    await page.close().catch(() => {});
  }
}

async function verifyPage(session, target, shared) {
  const started = Date.now();
  const outDir = path.join(shared.out, target.slug);
  // Old screenshots would pass for new ones: start clean.
  fs.rmSync(outDir, { recursive: true, force: true });
  const record = { target, issues: [], shots: [], islands: 0, pieces: 0, pending: 0, outDir };
  for (let i = 0; i < CONFIGS.length; i++) {
    const config = CONFIGS[i];
    let result;
    try {
      result = await withDeadline(
        checkConfig(session.contexts[i], target, config, { ...shared, outDir }),
        CONFIG_DEADLINE_MS,
        config.label,
      );
    } catch (error) {
      if (error instanceof DeadlineError) {
        record.issues.push({
          level: 'fail',
          config: config.name,
          msg:
            `the page stopped responding: ${error.message}. Something on it never gives control back: ` +
            'an endless loop, an $effect that keeps triggering itself, or a computation too heavy for the main thread',
        });
        await session.reset(); // The stuck tab cannot be closed politely.
        break;
      }
      record.issues.push({
        level: 'fail',
        config: config.name,
        msg: `the check itself broke: ${clip(error.message, 300)}`,
      });
      continue;
    }
    record.issues.push(...result.issues);
    record.shots.push(...result.shots);
    record.pending = Math.max(record.pending, result.pendingIslands);
    if (result.info) {
      record.islands = Math.max(record.islands, result.info.islandCount);
      record.pieces = Math.max(record.pieces, result.info.pieces.length);
    }
    if (!result.reachable) break; // A missing page fails once, not three times.
  }
  record.ms = Date.now() - started;
  return record;
}

/** One browser with one context per configuration. Pages are checked in it one after another. */
function createSession() {
  return {
    browser: null,
    contexts: [],
    async open() {
      this.browser = await launchBrowser();
      this.contexts = [];
      for (const config of CONFIGS) {
        const context = await this.browser.newContext({
          ...config.context,
          reducedMotion: 'no-preference',
        });
        context.setDefaultTimeout(15_000);
        this.contexts.push(context);
      }
    },
    async close() {
      await Promise.race([this.browser.close().catch(() => {}), sleep(5000)]);
    },
    async reset() {
      await this.close();
      await this.open();
    },
  };
}

// ---------------------------------------------------------------------------------- report

/** The same message from several configurations is printed once, with all their names. */
function groupIssues(issues) {
  const groups = new Map();
  for (const issue of issues) {
    const key = `${issue.level}\n${issue.msg}`;
    if (!groups.has(key)) groups.set(key, { level: issue.level, msg: issue.msg, configs: [] });
    const group = groups.get(key);
    if (!group.configs.includes(issue.config)) group.configs.push(issue.config);
  }
  const all = [...groups.values()];
  return {
    fails: all.filter((g) => g.level === 'fail'),
    warns: all.filter((g) => g.level === 'warn'),
  };
}

function printRecord(record) {
  const { fails, warns } = groupIssues(record.issues);
  record.failCount = fails.length;
  record.warnCount = warns.length;
  const title = record.target.lessonId
    ? `${record.target.lessonId}  ${dim(`→ ${BASE}${record.target.route}`)}`
    : `${BASE}${record.target.route}`;
  console.log(`\n${bold(title)}`);
  for (const f of fails) console.log(`  ${red('✖ FAIL')} [${f.configs.join(', ')}] ${f.msg}`);
  for (const w of warns) console.log(`  ${yellow('⚠ warn')} [${w.configs.join(', ')}] ${w.msg}`);
  if (!fails.length && !warns.length) console.log(`  ${green('✔')} no problems found`);
  if (record.shots.length) {
    console.log(dim('  screenshots (open them and look):'));
    for (const shot of record.shots) console.log(`    ${shot}`);
  }
}

// ---------------------------------------------------------------------------------- main

async function main() {
  const { positional, opts } = parseArgs(process.argv.slice(2), {
    '--no-build': Boolean,
    '--all': Boolean,
    '--jobs': Number,
    '--shard': String,
    '--out': String,
    '--out-dir': String,
  });
  if (opts.help) {
    console.log(USAGE);
    return 0;
  }
  if (!positional.length && !opts.all) {
    throw new UsageError('Say which page to verify: a lesson id, a route, or --all.');
  }
  if (
    opts.jobs !== undefined &&
    !(Number.isInteger(opts.jobs) && opts.jobs >= 1 && opts.jobs <= MAX_JOBS)
  ) {
    throw new UsageError(`--jobs needs a whole number from 1 to ${MAX_JOBS}.`);
  }
  const shard = opts.shard === undefined ? null : /^([1-9]\d*)\/([1-9]\d*)$/.exec(opts.shard);
  if (opts.shard !== undefined && (!opts.all || !shard || Number(shard[1]) > Number(shard[2]))) {
    throw new UsageError('--shard goes with --all and looks like 1/2: part 1 of 2.');
  }
  let targets = positional.map(parseTarget);
  const dist = resolveDist(opts['out-dir']);
  const out = path.resolve(opts.out ?? path.join(WEB_ROOT, '.verify'));

  const server = await prepareSite({ dist, noBuild: Boolean(opts['no-build']) });

  if (opts.all) {
    const have = new Set(targets.map((t) => t.route));
    const add = (target) => {
      if (!have.has(target.route)) targets.push(target);
      have.add(target.route);
    };
    add(parseTarget('/'));
    add(parseTarget('/kit/'));
    for (const lesson of discoverLessonPages(dist)) {
      add({
        label: lesson.lessonId,
        lessonId: lesson.lessonId,
        route: lesson.route,
        slug: lesson.lessonId,
      });
    }
  }

  if (shard) {
    const [part, parts] = [Number(shard[1]), Number(shard[2])];
    const all = targets.length;
    targets = targets.filter((_, i) => i % parts === part - 1);
    if (!targets.length) throw new UsageError(`Part ${opts.shard} of ${all} page(s) is empty.`);
    console.log(`Part ${part} of ${parts}: ${targets.length} of ${all} pages.`);
  }

  startWatchdog(
    'verify',
    60_000 + targets.length * 60_000,
    'A page is probably stuck loading or running a long script.',
  );
  const started = Date.now();
  const shared = { server, dist, out };
  const jobs = Math.min(opts.jobs ?? (opts.all ? ALL_JOBS : 1), targets.length);

  // Each job has its own browser, so a page that hangs takes down only its own job.
  // A page's lines are printed together, when it is done.
  const records = new Array(targets.length);
  const sessions = [];
  let next = 0;
  const work = async () => {
    const session = createSession();
    sessions.push(session);
    await session.open();
    while (next < targets.length) {
      const i = next++;
      records[i] = await verifyPage(session, targets[i], shared);
      printRecord(records[i]);
    }
  };
  await Promise.all(Array.from({ length: jobs }, work));

  // A slow machine can fail a healthy page. Look again, alone, and say so either way.
  if (jobs > 1 && records.some((r) => r.failCount)) {
    await Promise.all(sessions.slice(1).map((session) => session.close()));
    for (let i = 0; i < records.length; i++) {
      const first = records[i];
      if (!first.failCount) continue;
      console.log(`\n${bold('Checking again, alone:')} ${first.target.label}`);
      const again = await verifyPage(sessions[0], first.target, shared);
      printRecord(again);
      again.ms += first.ms;
      if (!again.failCount) again.flaky = groupIssues(first.issues).fails;
      records[i] = again;
    }
  }

  console.log(`\n${bold('Summary')}`);
  const width = Math.max(...records.map((r) => r.target.label.length));
  for (const r of records) {
    const verdict = r.failCount ? red('FAIL ') : r.flaky ? yellow('FLAKY') : green('PASS ');
    const islands = r.pending ? `${r.islands} (${r.pending} not hydrated)` : `${r.islands}`;
    console.log(
      `  ${verdict}  ${r.target.label.padEnd(width)}  islands ${islands}, pieces ${r.pieces}, ` +
        `failures ${r.failCount}, warnings ${r.warnCount}  ${dim(seconds(r.ms))}`,
    );
  }
  const flaky = records.filter((r) => r.flaky);
  if (flaky.length) {
    console.log(
      yellow(`\n${flaky.length} flaky page(s)`) +
        ': failed while other pages were being checked, passed alone. First failures:',
    );
    for (const r of flaky) {
      for (const f of r.flaky)
        console.log(`  ${r.target.label} [${f.configs.join(', ')}] ${f.msg}`);
    }
  }
  const failed = records.filter((r) => r.failCount);
  console.log(
    failed.length
      ? red(`\n${failed.length} of ${records.length} page(s) failed.`) +
          ' Fix the page, not the check; then run verify again.'
      : green(`\n${records.length} page(s) passed`) + dim(` in ${seconds(Date.now() - started)}.`),
  );
  if (failed.length) throw new Failure(`${failed.length} page(s) failed verification.`);
  return 0;
}

runMain('verify', USAGE, main);
