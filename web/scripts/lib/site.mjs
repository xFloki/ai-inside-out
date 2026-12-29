// Shared plumbing for verify.mjs and capture.mjs: arguments, lesson ids and routes, the build,
// a lock so parallel runs do not trample one dist folder, the browser, and a main() wrapper
// that always cleans up and never hangs.
import { spawn } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { chromium } from 'playwright-core';
import { BASE, DIST, WEB_ROOT, chromePath, serveDist } from './server.mjs';

export { BASE, DIST, WEB_ROOT };

// ------------------------------------------------------------------ output helpers

const TTY = Boolean(process.stdout.isTTY) && !process.env.NO_COLOR;
const paint = (code) => (s) => (TTY ? `\x1b[${code}m${s}\x1b[0m` : String(s));
export const bold = paint(1);
export const dim = paint(2);
export const red = paint(31);
export const green = paint(32);
export const yellow = paint(33);

export const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
export const seconds = (ms) => `${(ms / 1000).toFixed(1)}s`;

export function fileSize(bytes) {
  if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(2)} MB`;
  if (bytes >= 1e3) return `${(bytes / 1e3).toFixed(0)} kB`;
  return `${bytes} B`;
}

// ------------------------------------------------------------------ errors and main()

/** Wrong command line: exit code 2, message plus usage. */
export class UsageError extends Error {}
/** A problem the user has to fix: exit code 1, message without a stack trace. */
export class Failure extends Error {}

const cleanups = [];
/** Registers something to undo when the script ends, however it ends. Last in, first out. */
export function onCleanup(fn) {
  cleanups.push(fn);
}
async function runCleanups() {
  while (cleanups.length) {
    const fn = cleanups.pop();
    try {
      await Promise.race([fn(), sleep(4000)]);
    } catch {
      // Cleanup is best effort.
    }
  }
}

/** Thrown by withDeadline when the time is up. */
export class DeadlineError extends Error {}

/**
 * Resolves like `promise`, or rejects with a DeadlineError after `ms`. The work itself cannot
 * be cancelled (a page stuck in an endless loop never answers), so the caller must throw away
 * whatever it was using, usually by restarting the browser.
 */
export function withDeadline(promise, ms, what) {
  let timer;
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(
      () => reject(new DeadlineError(`${what} did not finish within ${seconds(ms)}`)),
      ms,
    );
  });
  promise.catch(() => {}); // If it fails after the deadline, nobody is listening any more.
  return Promise.race([promise, timeout]).finally(() => clearTimeout(timer));
}

let watchdog = null;
/**
 * A hard deadline for everything after this call. When it passes, the script says so,
 * closes what it opened and exits with code 1, so a stuck page can never hang the caller.
 */
export function startWatchdog(name, ms, hint = '') {
  clearTimeout(watchdog);
  watchdog = setTimeout(async () => {
    console.error(
      red(`\n${name}: gave up after ${seconds(ms)} (global timeout).`) + (hint ? ` ${hint}` : ''),
    );
    await runCleanups();
    process.exit(1);
  }, ms);
  watchdog.unref?.();
}

/** Runs main(), prints errors in a readable way, cleans up, and sets the exit code. */
export async function runMain(name, usage, main) {
  let code = 0;
  for (const signal of ['SIGINT', 'SIGTERM']) {
    process.once(signal, async () => {
      await runCleanups();
      process.exit(130);
    });
  }
  try {
    code = (await main()) ?? 0;
  } catch (error) {
    if (error instanceof UsageError) {
      console.error(`${name}: ${error.message}\n\n${usage}`);
      code = 2;
    } else if (error instanceof Failure) {
      console.error(red(`\n${name}: ${error.message}`));
      code = 1;
    } else {
      console.error(red(`\n${name}: unexpected error`));
      console.error(error?.stack ?? error);
      code = 1;
    }
  } finally {
    clearTimeout(watchdog);
    await runCleanups();
  }
  process.exit(code);
}

// ------------------------------------------------------------------ arguments

/**
 * parseArgs(argv, { '--no-build': Boolean, '--out': String, '--fps': Number })
 * -> { positional: [...], opts: { 'no-build': true, out: '…', fps: 12 } }
 * Accepts "--flag value" and "--flag=value". Unknown options are usage errors.
 */
export function parseArgs(argv, spec) {
  const positional = [];
  const opts = {};
  for (let i = 0; i < argv.length; i++) {
    let arg = argv[i];
    if (arg === '--') continue; // pnpm may pass its separator through
    if (arg === '-h' || arg === '--help') {
      opts.help = true;
      continue;
    }
    if (!arg.startsWith('--')) {
      if (arg.startsWith('-') && arg.length > 1) throw new UsageError(`Unknown option ${arg}.`);
      positional.push(arg);
      continue;
    }
    let inline = null;
    const eq = arg.indexOf('=');
    if (eq > 0) {
      inline = arg.slice(eq + 1);
      arg = arg.slice(0, eq);
    }
    const type = spec[arg];
    if (!type) throw new UsageError(`Unknown option ${arg}.`);
    const key = arg.slice(2);
    if (type === Boolean) {
      opts[key] = inline === null ? true : inline !== 'false';
      continue;
    }
    const value = inline ?? argv[++i];
    if (value === undefined || (inline === null && value.startsWith('--'))) {
      throw new UsageError(`Option ${arg} needs a value.`);
    }
    if (type === Number) {
      const n = Number(value);
      if (!Number.isFinite(n))
        throw new UsageError(`Option ${arg} needs a number, got "${value}".`);
      opts[key] = n;
    } else {
      opts[key] = value;
    }
  }
  return { positional, opts };
}

// ------------------------------------------------------------------ lesson ids and routes

export const LESSON_ID = /m\d{2}_[a-z0-9_]+\/[lc]\d{2}_[a-z0-9_]+/;

/** Drops the ordering prefix ("m04_", "l05_", "c01_") and turns "_" into "-". Mirrors src/lib/core/paths.ts. */
export function slugPart(part) {
  return part.replace(/^[a-z]\d+_/, '').replaceAll('_', '-');
}

/** "m04_transformer/l05_build_a_gpt" -> "/transformer/build-a-gpt/" (before the base path). */
export function lessonPath(lessonId) {
  const [mod, lesson] = lessonId.split('/');
  return `/${slugPart(mod)}/${slugPart(lesson)}/`;
}

/** "/kit/" -> "kit", "/" -> "home", "/a/b/" -> "a-b". */
export function routeSlug(route) {
  const clean = route
    .split(/[?#]/)[0]
    .replace(/^\/+|\/+$/g, '')
    .replace(/[^a-zA-Z0-9._-]+/g, '-');
  return clean || 'home';
}

/**
 * Turns a command-line argument into a page to open. Accepts a lesson id (also inside a path
 * such as lessons/<id>/ or web/src/content/lessons/<id>.mdx) or a route that starts with "/".
 * Returns { label, lessonId, route, slug }: route is relative to the base path, slug names
 * the output folder.
 */
export function parseTarget(arg) {
  const isRoute = arg.startsWith('/') && !/\.(mdx?|py)$/.test(arg) && !arg.includes('/lessons/');
  if (!isRoute) {
    const match = arg.match(LESSON_ID);
    if (match) {
      const lessonId = match[0];
      return { label: lessonId, lessonId, route: lessonPath(lessonId), slug: lessonId };
    }
    throw new UsageError(
      `"${arg}" is neither a lesson id (like m04_transformer/l05_build_a_gpt) nor a route (like /kit/).`,
    );
  }
  let route = arg;
  // A pasted full path ("/ai-inside-out/kit/") works too.
  if (BASE && (route === BASE || route.startsWith(`${BASE}/`)))
    route = route.slice(BASE.length) || '/';
  const [pathname, query = ''] = route.split('#')[0].split('?');
  let p = pathname;
  if (!p.endsWith('/') && !/\.[a-z0-9]+$/i.test(p)) p += '/';
  route = query ? `${p}?${query}` : p;
  return { label: route, lessonId: null, route, slug: routeSlug(route) };
}

/** Adds query parameters to a route that may already have some. */
export function withQuery(route, params) {
  const query = Object.entries(params)
    .filter(([, v]) => v !== null && v !== undefined)
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
    .join('&');
  if (!query) return route;
  return `${route}${route.includes('?') ? '&' : '?'}${query}`;
}

/** Every built lesson page, found by its data-lesson attribute: [{ lessonId, status, route }]. */
export function discoverLessonPages(dist) {
  const found = [];
  const walk = (dir, route, depth) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      if (!entry.isDirectory()) continue;
      if (depth === 0 && ['_astro', 'data', 'media'].includes(entry.name)) continue;
      const sub = path.join(dir, entry.name);
      const subRoute = `${route}${entry.name}/`;
      const index = path.join(sub, 'index.html');
      if (fs.existsSync(index)) {
        const html = fs.readFileSync(index, 'utf8');
        const id = html.match(/data-lesson="([^"]+)"/)?.[1];
        if (id) {
          const status = html.match(/data-status="([^"]+)"/)?.[1] ?? null;
          found.push({ lessonId: id, status, route: subRoute });
        }
      }
      if (depth < 3) walk(sub, subRoute, depth + 1);
    }
  };
  walk(dist, '/', 0);
  return found.sort((a, b) => a.lessonId.localeCompare(b.lessonId));
}

// ------------------------------------------------------------------ locks

function processAlive(pid) {
  if (!Number.isInteger(pid) || pid <= 0) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch (error) {
    return error.code === 'EPERM';
  }
}

/**
 * A cross-process lock (a folder in the temp dir). Other agents work in the same tree at the
 * same time; without this, one run's build would empty the dist folder another run is serving.
 * A lock whose owner has died is taken over. Returns a release function.
 */
export async function acquireLock(key, { label, waitMs = 10 * 60_000 } = {}) {
  const hash = crypto.createHash('sha1').update(key).digest('hex').slice(0, 12);
  const dir = path.join(os.tmpdir(), `aio-lock-${hash}`);
  const pidFile = path.join(dir, 'pid');
  const started = Date.now();
  let told = 0;
  for (;;) {
    try {
      fs.mkdirSync(dir);
      fs.writeFileSync(pidFile, String(process.pid));
      break;
    } catch (error) {
      if (error.code !== 'EEXIST') throw error;
    }
    let owner = NaN;
    let alive;
    try {
      owner = Number(fs.readFileSync(pidFile, 'utf8'));
      alive = processAlive(owner);
    } catch {
      // No pid yet: the owner is between mkdir and write, unless the folder is old.
      try {
        alive = Date.now() - fs.statSync(dir).mtimeMs < 5000;
      } catch {
        continue; // The lock vanished: try again at once.
      }
    }
    if (!alive) {
      fs.rmSync(dir, { recursive: true, force: true });
      continue;
    }
    if (Date.now() - started > waitMs) {
      throw new Failure(
        `Still waiting for ${label} after ${seconds(waitMs)} (held by process ${owner}). ` +
          `If that process is stuck, stop it, or use your own build folder: AIO_DIST=/tmp/my-build/dist.`,
      );
    }
    if (Date.now() - told > 15_000) {
      console.log(dim(`waiting for ${label} (in use by process ${owner})…`));
      told = Date.now();
    }
    await sleep(400);
  }
  let released = false;
  const release = () => {
    if (released) return;
    released = true;
    try {
      if (Number(fs.readFileSync(pidFile, 'utf8')) === process.pid) {
        fs.rmSync(dir, { recursive: true, force: true });
      }
    } catch {
      // Already gone.
    }
  };
  process.on('exit', release);
  onCleanup(async () => release());
  return release;
}

// ------------------------------------------------------------------ build, serve, browser

/** --out-dir wins, then AIO_DIST, then web/dist. */
export function resolveDist(outDirOption) {
  return outDirOption ? path.resolve(outDirOption) : DIST;
}

function runProcess(command, args, { cwd, env, timeoutMs }) {
  return new Promise((resolve) => {
    const child = spawn(command, args, { cwd, env, stdio: ['ignore', 'pipe', 'pipe'] });
    let output = '';
    let timedOut = false;
    child.stdout.on('data', (chunk) => (output += chunk));
    child.stderr.on('data', (chunk) => (output += chunk));
    const timer = setTimeout(() => {
      timedOut = true;
      child.kill('SIGKILL');
    }, timeoutMs);
    onCleanup(async () => {
      if (child.exitCode === null) child.kill('SIGKILL');
    });
    child.on('error', (error) => {
      clearTimeout(timer);
      resolve({ code: -1, output: `${output}\n${error.message}`, timedOut, error });
    });
    child.on('close', (code) => {
      clearTimeout(timer);
      resolve({ code, output, timedOut });
    });
  });
}
export { runProcess };

/**
 * `astro build` with drafts included, into `dist`. Quiet on success; on failure the whole
 * build output is printed and a Failure is thrown.
 */
export async function buildSite(dist, { timeoutMs = 5 * 60_000 } = {}) {
  const astro = path.join(WEB_ROOT, 'node_modules', 'astro', 'bin', 'astro.mjs');
  if (!fs.existsSync(astro)) {
    throw new Failure(
      'web dependencies are not installed. Run `pnpm run setup` from the repo root.',
    );
  }
  // Two builds of the same project at once fight over web/.astro, so they take turns.
  const release = await acquireLock(`build:${WEB_ROOT}`, {
    label: 'another astro build to finish',
  });
  const started = Date.now();
  process.stdout.write(dim(`building the site (astro build, drafts included) → ${dist} … `));
  try {
    const result = await runProcess(process.execPath, [astro, 'build', '--outDir', dist], {
      cwd: WEB_ROOT,
      env: { ...process.env, AIO_DRAFTS: '1' },
      timeoutMs,
    });
    if (result.code !== 0) {
      console.log('failed');
      console.error(result.output.trimEnd());
      throw new Failure(
        result.timedOut
          ? `astro build did not finish in ${seconds(timeoutMs)}.`
          : 'astro build failed (output above). Fix the build first; nothing was checked in the browser.',
      );
    }
    console.log(dim(`done in ${seconds(Date.now() - started)}`));
  } finally {
    release();
  }
}

/**
 * Builds (unless noBuild), then serves `dist`. Holds a lock on the dist folder until the
 * script ends, so a parallel run cannot rebuild it underneath this one.
 */
export async function prepareSite({ dist, noBuild }) {
  await acquireLock(`dist:${dist}`, { label: `another verify/capture run on ${dist}` });
  if (!noBuild) await buildSite(dist);
  let server;
  try {
    server = await serveDist({ dist });
  } catch (error) {
    throw new Failure(error.message);
  }
  onCleanup(() => server.close());
  // A build made with another BASE_PATH would 404 on every asset: say so up front.
  if (BASE) {
    const home = fs.readFileSync(path.join(dist, 'index.html'), 'utf8');
    if (!home.includes(`"${BASE}/`)) {
      console.log(
        yellow(
          `warning: ${dist} does not seem to be built for BASE_PATH="${BASE}". ` +
            'Use the same BASE_PATH for the build and for this script.',
        ),
      );
    }
  }
  return server;
}

export async function launchBrowser() {
  let executablePath;
  try {
    executablePath = chromePath();
  } catch (error) {
    throw new Failure(error.message);
  }
  const browser = await chromium.launch({
    executablePath,
    // --disable-partial-raster: without it Chrome repaints only what changed, and antialiased
    // edges come out a shade different depending on what was drawn before. With it, the same
    // DOM gives the same pixels, which capture needs to be reproducible.
    args: [
      '--no-sandbox',
      '--force-color-profile=srgb',
      '--font-render-hinting=none',
      '--disable-partial-raster',
    ],
  });
  onCleanup(() => browser.close());
  return browser;
}

// ------------------------------------------------------------------ in-page helpers

/** Scrolls through the whole page so islands that hydrate when visible do so, then back to the top. */
export async function scrollThrough(page) {
  await page.evaluate(async () => {
    const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const step = Math.max(200, Math.floor(window.innerHeight * 0.8));
    let y = 0;
    for (let guard = 0; guard < 400; guard++) {
      window.scrollTo({ top: y, behavior: 'instant' });
      await pause(50);
      const max = document.documentElement.scrollHeight - window.innerHeight;
      if (y >= max) break;
      y = Math.min(y + step, max);
    }
    window.scrollTo({ top: 0, behavior: 'instant' });
  });
}

/**
 * Waits until no astro-island has the `ssr` attribute and every [data-piece] says
 * data-hydrated="true", or until the timeout. Returns what is still pending:
 * { islands: [{ name, url, client }], pieces: [id] }.
 */
export async function waitForHydration(page, timeoutMs = 5000) {
  const pending = () =>
    page.evaluate(() => ({
      islands: [...document.querySelectorAll('astro-island[ssr]')].map((el) => {
        let name = null;
        try {
          name = JSON.parse(el.getAttribute('opts') ?? '{}').name ?? null;
        } catch {
          // Leave the name out.
        }
        return { name, url: el.getAttribute('component-url'), client: el.getAttribute('client') };
      }),
      pieces: [...document.querySelectorAll('[data-piece]')]
        .filter((el) => el.getAttribute('data-hydrated') !== 'true')
        .map((el) => el.getAttribute('data-piece')),
    }));
  const started = Date.now();
  let nudged = false;
  for (;;) {
    const left = await pending();
    if (!left.islands.length && !left.pieces.length) return left;
    const waited = Date.now() - started;
    if (waited >= timeoutMs) return left;
    if (!nudged && waited >= 800) {
      // Second chance for client:visible islands the scroll passed too quickly.
      nudged = true;
      await page.evaluate(async () => {
        for (const el of document.querySelectorAll('astro-island[ssr]')) {
          (el.firstElementChild ?? el).scrollIntoView({ block: 'center', behavior: 'instant' });
          await new Promise((resolve) => setTimeout(resolve, 80));
        }
        window.scrollTo({ top: 0, behavior: 'instant' });
      });
    }
    await sleep(100);
  }
}

/** A CSS attribute selector for a piece id. */
export function pieceSelector(id) {
  return `[data-piece=${JSON.stringify(id)}]`;
}
