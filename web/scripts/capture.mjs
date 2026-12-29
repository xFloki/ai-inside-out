#!/usr/bin/env node
// Films a piece frame by frame and writes an MP4, a GIF and a poster PNG.
//
//   pnpm capture m04_transformer/l05_build_a_gpt                (the first capturable piece)
//   pnpm capture m04_transformer/l05_build_a_gpt --piece attention-flow
//   node scripts/capture.mjs /kit/ --piece kit-piece-demo --no-build
//
// The page is opened with ?capture=<pieceId>, which makes that Piece fill a 1280×720 viewport.
// For every frame the script calls window.__aio.pieces[id].seek(t) and takes a screenshot, so
// the film depends only on the scene's own time, never on the wall clock. The contract is in
// src/kit/capture.ts; outputs, flags and troubleshooting are in scripts/README.md.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  Failure,
  UsageError,
  WEB_ROOT,
  withDeadline,
  bold,
  dim,
  fileSize,
  green,
  launchBrowser,
  onCleanup,
  parseArgs,
  parseTarget,
  pieceSelector,
  prepareSite,
  resolveDist,
  runMain,
  runProcess,
  scrollThrough,
  seconds,
  startWatchdog,
  waitForHydration,
  withQuery,
  yellow,
} from './lib/site.mjs';

const USAGE = `Usage: node scripts/capture.mjs <lessonId | /route/> [options]

  --piece <id>        which piece to film (default: the first capturable piece on the page)
  --all-pieces        film every capturable piece on the page
  --fps <n>           GIF frame rate (default 12). The MP4 gets twice as many frames
  --width <px>        GIF width (default 720). The MP4 and the poster are always 1280×720
  --max-seconds <s>   longest film (default 8). A longer scene is sped up to fit
  --from <s> --to <s> film only this part of the scene (scene seconds)
  --speed <x>         scene seconds per film second, instead of the automatic fit
  --hold <s>          how long the last frame stays (default 1), so a loop is readable
  --poster <s>        scene time of the poster frame (default: 60% of the way through)
  --theme light|dark  page theme (default light)
  --no-build          use the existing build instead of running astro build first
  --out <dir>         write here instead of web/public/media/<lessonId>/ (or web/.capture/<slug>/)
  --out-dir <dir>     build into and serve this folder instead of web/dist (or set AIO_DIST)
  --keep-frames       keep the PNG frames and print where they are`;

const VIEWPORT = { width: 1280, height: 720 };
const GIF_LIMIT_BYTES = 4_000_000; // The media budget in docs/CONVENTIONS.md. Not an option on purpose.
const MIN_GIF_FPS = 8;
const MIN_GIF_WIDTH = 560;
const READY_TIMEOUT_MS = 15_000;
const NO_PIECE =
  'this page has no capturable piece: wrap the picture in a Scene inside a Piece, see web/src/kit/capture.ts';

const FFMPEG = process.env.FFMPEG_PATH || 'ffmpeg';

async function ffmpeg(args, what) {
  const result = await runProcess(FFMPEG, ['-hide_banner', '-loglevel', 'error', '-y', ...args], {
    cwd: WEB_ROOT,
    env: process.env,
    timeoutMs: 180_000,
  });
  if (result.code !== 0) {
    throw new Failure(
      `ffmpeg failed while writing the ${what}${result.timedOut ? ' (timed out)' : ''}:\n${result.output.trim().split('\n').slice(-12).join('\n')}`,
    );
  }
}

async function requireFfmpeg() {
  const result = await runProcess(FFMPEG, ['-version'], {
    cwd: WEB_ROOT,
    env: process.env,
    timeoutMs: 15_000,
  });
  if (result.code !== 0) {
    throw new Failure(
      `ffmpeg was not found (tried "${FFMPEG}"). Install it (apt install ffmpeg, brew install ffmpeg) ` +
        'or set FFMPEG_PATH to the executable.',
    );
  }
}

/**
 * True when two PNGs show different pictures. Equal bytes settle it at once; otherwise pixels
 * are compared, and a handful of antialiasing shades (below 40/255) do not count.
 */
async function picturesDiffer(a, b) {
  if (fs.readFileSync(a).equals(fs.readFileSync(b))) return false;
  const result = await runProcess(
    FFMPEG,
    [
      '-hide_banner',
      '-loglevel',
      'error',
      '-i',
      a,
      '-i',
      b,
      '-filter_complex',
      "blend=all_mode=difference,format=gray,lutyuv=y='if(gt(val,40),255,0)',signalstats,metadata=print:file=-",
      '-f',
      'null',
      '-',
    ],
    { cwd: WEB_ROOT, env: process.env, timeoutMs: 30_000 },
  );
  const average = Number(result.output.match(/YAVG=([0-9.eE+-]+)/)?.[1]);
  if (result.code !== 0 || !Number.isFinite(average)) return true;
  return average > 0; // At least one pixel clearly changed.
}

// ---------------------------------------------------------------------------------- browser side

/** Ids of the pieces that registered for capture, in page order. */
async function listPieces(context, server, target, theme) {
  const page = await context.newPage();
  try {
    const url = `${server.url}${withQuery(target.route, { theme })}`;
    const response = await page.goto(url, { waitUntil: 'load', timeout: 20_000 });
    if (response?.status() !== 200) {
      throw new Failure(
        `HTTP ${response?.status()} for ${url.slice(server.origin.length)}. ` +
          (target.lessonId
            ? `Is web/src/content/lessons/${target.lessonId}.mdx there, and was the site built with drafts?`
            : 'Check the route (it is relative to the base path and ends in a slash).'),
      );
    }
    await scrollThrough(page);
    const pending = await waitForHydration(page, 5000);
    if (pending.islands.length) {
      console.log(
        yellow(
          `warning: ${pending.islands.length} island(s) did not hydrate (${pending.islands.map((i) => i.name ?? i.url).join(', ')}). Run verify to see why.`,
        ),
      );
    }
    await page.waitForLoadState('networkidle', { timeout: 3000 }).catch(() => {});
    return await page.evaluate(() => {
      const registered = Object.keys(window.__aio?.pieces ?? {});
      const onPage = [...document.querySelectorAll('[data-piece]')].map((el) =>
        el.getAttribute('data-piece'),
      );
      const ordered = onPage.filter((id) => registered.includes(id));
      for (const id of registered) if (!ordered.includes(id)) ordered.push(id);
      return {
        capturable: [...new Set(ordered)],
        onPage: [...new Set(onPage)],
        lessonId: document.querySelector('[data-lesson]')?.getAttribute('data-lesson') ?? null,
      };
    });
  } finally {
    await page.close().catch(() => {});
  }
}

/** Opens the page in capture mode and waits until the piece can draw its first frame. */
async function openForCapture(context, server, target, pieceId, theme) {
  const page = await context.newPage();
  page.on('console', (message) => {
    if (message.type() === 'error' && !/favicon/i.test(message.text())) {
      console.log(yellow(`  console error in the page: ${message.text().slice(0, 300)}`));
    }
  });
  page.on('pageerror', (error) =>
    console.log(yellow(`  uncaught error in the page: ${error.message.slice(0, 300)}`)),
  );

  const url = `${server.url}${withQuery(target.route, { theme, capture: pieceId })}`;
  await page.goto(url, { waitUntil: 'load', timeout: 20_000 });
  const selector = pieceSelector(pieceId);

  // A client:visible island far down the page hydrates only once it is scrolled to.
  const hydrated = () =>
    page.evaluate(
      (sel) => document.querySelector(sel)?.getAttribute('data-hydrated') === 'true',
      selector,
    );
  if (!(await hydrated())) {
    await page.evaluate(async (sel) => {
      const el = document.querySelector(sel);
      if (el) el.scrollIntoView({ block: 'center', behavior: 'instant' });
      await new Promise((resolve) => setTimeout(resolve, 150));
    }, selector);
    if (!(await hydrated())) await scrollThrough(page);
    await waitForHydration(page, 5000);
  }
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));

  // ready may be a boolean (also behind a getter) or a promise.
  const started = Date.now();
  let state = 'missing';
  while (Date.now() - started < READY_TIMEOUT_MS) {
    state = await page.evaluate(async (id) => {
      const el = document.querySelector(`[data-piece=${JSON.stringify(id)}]`);
      if (!el) return 'missing';
      if (el.getAttribute('data-hydrated') !== 'true') return 'not hydrated';
      const api = window.__aio?.pieces?.[id];
      if (!api) return 'not registered';
      const ready = await Promise.race([
        Promise.resolve(api.ready).catch(() => false),
        new Promise((resolve) => setTimeout(() => resolve(false), 400)),
      ]);
      return ready ? 'ready' : 'not ready';
    }, pieceId);
    if (state === 'ready') break;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  if (state !== 'ready') {
    const why = {
      missing: `no element with data-piece="${pieceId}" on the page`,
      'not hydrated': 'its island did not hydrate (run verify on the page to see why)',
      'not registered': `nothing registered window.__aio.pieces["${pieceId}"] (the picture needs a Scene inside the Piece, or a registerPiece call)`,
      'not ready':
        '`ready` never became true. Is the data file there, and does the Scene get ready={…} set once it is loaded?',
    }[state];
    throw new Failure(
      `piece "${pieceId}" was not ready after ${READY_TIMEOUT_MS / 1000}s: ${why}.`,
    );
  }
  await page.evaluate(() => document.fonts.ready.then(() => true));

  const meta = await page.evaluate((id) => {
    const el = document.querySelector(`[data-piece=${JSON.stringify(id)}]`);
    const rect = el.getBoundingClientRect();
    return {
      duration: Number(window.__aio.pieces[id].duration),
      rect: { x: rect.x, y: rect.y, width: rect.width, height: rect.height },
      capturing: el.classList.contains('is-capture'),
    };
  }, pieceId);
  return { page, meta };
}

/**
 * A scene that is taller than the frame would lose its bottom, usually the readouts. The smallest
 * window of the same shape that shows all of it is used instead, and the film is scaled back to
 * 1280×720. Returns the size of that window.
 */
async function fitWindow(page, pieceId, timeOf, frameCount) {
  const missing = async () => {
    let worst = 0;
    for (let k = 0; k <= 12; k++) {
      await seek(page, pieceId, timeOf(Math.round((k / 12) * (frameCount - 1))));
      worst = Math.max(
        worst,
        await page.evaluate((id) => {
          const el = document.querySelector(`[data-piece=${JSON.stringify(id)}]`);
          const bottoms = [...el.children]
            .map((child) => child.getBoundingClientRect())
            .filter((box) => box.height > 0)
            .map((box) => box.bottom);
          return Math.max(0, ...bottoms) - window.innerHeight;
        }, pieceId),
      );
    }
    return worst;
  };
  let size = VIEWPORT;
  let hidden = 0;
  for (const zoom of [1, 1.1, 1.2, 1.3, 1.4, 1.5]) {
    size = { width: Math.round(1280 * zoom), height: Math.round(720 * zoom) };
    if (zoom > 1) await page.setViewportSize(size);
    hidden = await missing();
    if (hidden <= 1) {
      if (zoom > 1)
        console.log(
          dim(`  the scene needs a ${size.width}×${size.height} window; scaled to 1280×720`),
        );
      return size;
    }
  }
  console.log(
    yellow(
      `  warning: ${Math.round(hidden)}px at the bottom of the scene do not fit even in a ${size.width}×${size.height} window. ` +
        'Make the scene shorter in capture layout.',
    ),
  );
  return size;
}

/** seek(t), then two animation frames so observers and layout have settled. */
async function seek(page, pieceId, t) {
  const done = page.evaluate(
    async ([id, time]) => {
      await window.__aio.pieces[id].seek(time);
      const frame = () =>
        Promise.race([
          new Promise((resolve) => requestAnimationFrame(() => resolve())),
          new Promise((resolve) => setTimeout(resolve, 250)),
        ]);
      await frame();
      await frame();
    },
    [pieceId, t],
  );
  try {
    await withDeadline(done, 15_000, 'seek');
  } catch (error) {
    throw new Failure(
      `seek(${t.toFixed(2)}) of piece "${pieceId}" failed: ${error.message.split('\n')[0]}. ` +
        'seek must draw the frame and return (or resolve) promptly, without waiting for timers or animations.',
    );
  }
}

// ---------------------------------------------------------------------------------- one piece

async function capturePiece({ context, server, target, pieceId, opts, outDir }) {
  const started = Date.now();
  console.log(`\n${bold(`piece "${pieceId}"`)}`);
  const { page, meta } = await openForCapture(context, server, target, pieceId, opts.theme);
  const framesDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aio-capture-'));
  if (!opts.keepFrames)
    onCleanup(async () => fs.rmSync(framesDir, { recursive: true, force: true }));

  try {
    const { duration } = meta;
    if (!Number.isFinite(duration) || duration <= 0) {
      throw new Failure(
        `piece "${pieceId}" registered duration ${meta.duration}; it must be a positive number of seconds.`,
      );
    }
    if (!meta.capturing) {
      console.log(
        yellow(
          '  warning: the piece element did not switch to capture layout (no is-capture class).',
        ),
      );
    }
    const from = opts.from ?? 0;
    const to = opts.to ?? duration;
    if (from < 0 || to > duration + 1e-6 || to <= from) {
      throw new Failure(
        `--from/--to must satisfy 0 <= from < to <= ${duration} (the duration of "${pieceId}").`,
      );
    }
    const span = to - from;
    const speed = opts.speed ?? span / Math.min(span, opts.maxSeconds);
    const filmSeconds = span / speed;
    const posterTime = opts.poster ?? from + 0.6 * span;
    if (posterTime < from - 1e-6 || posterTime > to + 1e-6) {
      throw new Failure(`--poster ${posterTime} is outside the filmed part (${from}–${to} s).`);
    }
    if (filmSeconds > opts.maxSeconds + 1e-6) {
      throw new Failure(
        `--speed ${speed} makes a ${filmSeconds.toFixed(1)} s film, longer than --max-seconds ${opts.maxSeconds}. ` +
          'Raise --speed, shorten the part with --from/--to, or drop --speed to fit automatically.',
      );
    }

    // Twice the GIF's frame rate is captured: the MP4 uses every frame, the GIF every other one.
    const captureFps = opts.fps <= 15 ? opts.fps * 2 : opts.fps;
    const frameCount = Math.max(2, Math.round(filmSeconds * captureFps) + 1);
    const timeOf = (i) => from + (span * i) / (frameCount - 1);
    console.log(
      dim(
        `  scene ${from.toFixed(2)}–${to.toFixed(2)} s of ${duration.toFixed(2)} s, played at ${speed.toFixed(2)}× ` +
          `→ ${filmSeconds.toFixed(2)} s of film, ${frameCount} frames at ${captureFps} fps`,
      ),
    );
    if (speed > 1.001 && opts.speed === undefined) {
      console.log(
        `  the scene is longer than ${opts.maxSeconds} s, so it is sped up ${speed.toFixed(2)}× to fit`,
      );
    }

    const frame = await fitWindow(page, pieceId, timeOf, frameCount);

    // The clip is the piece element, cut to the viewport. In capture layout that is all of it.
    const r = await page.evaluate((id) => {
      const box = document
        .querySelector(`[data-piece=${JSON.stringify(id)}]`)
        .getBoundingClientRect();
      return { x: box.x, y: box.y, width: box.width, height: box.height };
    }, pieceId);
    const x = Math.max(0, Math.floor(r.x));
    const y = Math.max(0, Math.floor(r.y));
    const clip = {
      x,
      y,
      width: Math.min(frame.width, Math.ceil(r.x + r.width)) - x,
      height: Math.min(frame.height, Math.ceil(r.y + r.height)) - y,
    };
    if (clip.width < 16 || clip.height < 16) {
      throw new Failure(
        `piece "${pieceId}" is not visible in the viewport (its box is ${Math.round(r.width)}×${Math.round(r.height)}).`,
      );
    }
    const framePath = (i) => path.join(framesDir, `${String(i).padStart(5, '0')}.png`);
    const shoot = (file) =>
      page.screenshot({
        path: file,
        clip,
        animations: 'disabled',
        caret: 'hide',
        scale: 'css',
        timeout: 15_000,
      });

    await seek(page, pieceId, timeOf(0));
    await page.waitForTimeout(100); // First layout: element sizes reach the scene through observers.
    for (let i = 0; i < frameCount; i++) {
      await seek(page, pieceId, timeOf(i));
      await shoot(framePath(i));
    }

    // Spot check: the same time must give the same picture, whatever was drawn in between.
    const unstable = [];
    for (const fraction of [0.25, 0.6, 0.9]) {
      const i = Math.round(fraction * (frameCount - 1));
      const again = path.join(framesDir, `again-${i}.png`);
      await seek(page, pieceId, timeOf(i));
      await shoot(again);
      if (await picturesDiffer(again, framePath(i))) unstable.push(timeOf(i).toFixed(2));
      fs.rmSync(again);
    }
    if (unstable.length) {
      console.log(
        yellow(
          `  warning: seeking again to t=${unstable.join(', ')} s drew a different picture. A scene must be a pure ` +
            'function of its time: no Date.now(), timers, Math.random() or state carried from one seek to the next.',
        ),
      );
    }
    const captureMs = Date.now() - started;

    // ---- assemble
    // Files are made next to the frames and moved into place only when all three exist,
    // so a failed run never leaves half a set behind.
    const name = pieceId.replace(/[^a-zA-Z0-9._-]+/g, '-');
    const base = path.join(framesDir, `out-${name}`);
    const input = ['-framerate', String(captureFps), '-i', path.join(framesDir, '%05d.png')];
    const hold = `tpad=stop_mode=clone:stop_duration=${opts.hold}`;

    // Back to 1280 px wide when the window had to be larger.
    const shrink = frame.width > VIEWPORT.width ? `,scale=${VIEWPORT.width}:-2:flags=lanczos` : '';

    const mp4 = `${base}.mp4`;
    await ffmpeg(
      [
        ...input,
        '-vf',
        `${hold}${shrink},pad=ceil(iw/2)*2:ceil(ih/2)*2,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p`,
        '-c:v',
        'libx264',
        '-preset',
        'slow',
        '-crf',
        '20',
        '-colorspace',
        'bt709',
        '-color_primaries',
        'bt709',
        '-color_trc',
        'bt709',
        '-movflags',
        '+faststart',
        '-an',
        // No timestamps or encoder version in the file: the same frames give the same bytes.
        '-map_metadata',
        '-1',
        '-fflags',
        '+bitexact',
        '-flags:v',
        '+bitexact',
        mp4,
      ],
      'MP4',
    );

    const gif = `${base}.gif`;
    const limit = Math.min(
      GIF_LIMIT_BYTES,
      Number(process.env.AIO_TEST_GIF_LIMIT_BYTES) || GIF_LIMIT_BYTES,
    );
    const gifWidth = Math.min(opts.width, clip.width);
    const ladder = [
      { colors: 256, fps: opts.fps, width: gifWidth },
      { colors: 128, fps: opts.fps, width: gifWidth },
      { colors: 64, fps: opts.fps, width: gifWidth },
      { colors: 64, fps: Math.min(opts.fps, 10), width: gifWidth },
      { colors: 64, fps: Math.min(opts.fps, MIN_GIF_FPS), width: gifWidth },
      { colors: 64, fps: Math.min(opts.fps, MIN_GIF_FPS), width: Math.min(gifWidth, 640) },
      {
        colors: 64,
        fps: Math.min(opts.fps, MIN_GIF_FPS),
        width: Math.min(gifWidth, MIN_GIF_WIDTH),
      },
    ].filter((step, i, all) => i === 0 || JSON.stringify(step) !== JSON.stringify(all[i - 1]));
    let used = null;
    let gifBytes = 0;
    for (const step of ladder) {
      await ffmpeg(
        [
          ...input,
          '-filter_complex',
          `[0:v]${hold},fps=${step.fps},scale=${step.width}:-1:flags=lanczos,split[a][b];` +
            `[a]palettegen=max_colors=${step.colors}:stats_mode=full[p];` +
            '[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle',
          '-loop',
          '0',
          gif,
        ],
        'GIF',
      );
      gifBytes = fs.statSync(gif).size;
      if (gifBytes <= limit) {
        used = step;
        break;
      }
      console.log(
        dim(
          `  GIF at ${step.colors} colors, ${step.fps} fps, ${step.width}px is ${fileSize(gifBytes)}: over ${fileSize(limit)}, trying smaller`,
        ),
      );
    }
    if (!used) {
      fs.rmSync(gif, { force: true });
      throw new Failure(
        `the GIF of "${pieceId}" is still ${fileSize(gifBytes)} at 64 colors, ${MIN_GIF_FPS} fps and ${MIN_GIF_WIDTH}px; the budget is ${fileSize(limit)}. ` +
          'Film a shorter part (--from/--to or a lower --max-seconds), or make the scene calmer: fewer things moving at once, no full-screen fades.',
      );
    }
    if (used !== ladder[0]) {
      console.log(
        yellow(
          `  the GIF was over ${fileSize(limit)} at full quality; reduced to ${used.colors} colors, ${used.fps} fps, ${used.width}px wide`,
        ),
      );
    }

    const posterIndex = Math.round(((posterTime - from) / span) * (frameCount - 1));
    const png = `${base}.png`;
    if (shrink) {
      const still = ['-i', framePath(posterIndex), '-vf', shrink.slice(1), '-frames:v', '1'];
      await ffmpeg([...still, png], 'poster');
    } else fs.copyFileSync(framePath(posterIndex), png);

    fs.mkdirSync(outDir, { recursive: true });
    const final = {};
    for (const [kind, file] of Object.entries({ mp4, gif, png })) {
      final[kind] = path.join(outDir, `${name}.${kind}`);
      fs.copyFileSync(file, final[kind]);
    }

    const mp4Seconds = frameCount / captureFps + opts.hold;
    console.log(
      `  ${green('✔')} ${final.mp4}  ${dim(`${fileSize(fs.statSync(mp4).size)}, ${shrink ? `${VIEWPORT.width}×${VIEWPORT.height}` : `${clip.width}×${clip.height}`}, ${captureFps} fps, ${mp4Seconds.toFixed(1)} s`)}`,
    );
    console.log(
      `  ${green('✔')} ${final.gif}  ${dim(`${fileSize(gifBytes)}, ${used.width}px wide, ${used.fps} fps, ${used.colors} colors, last frame held ${opts.hold} s`)}`,
    );
    console.log(
      `  ${green('✔')} ${final.png}  ${dim(`${fileSize(fs.statSync(png).size)}, poster at t=${timeOf(posterIndex).toFixed(2)} s`)}`,
    );
    if (opts.keepFrames) console.log(dim(`  frames kept in ${framesDir}`));
    console.log(
      dim(
        `  ${seconds(captureMs)} to film, ${seconds(Date.now() - started - captureMs)} to encode`,
      ),
    );
    return { pieceId, ...final };
  } finally {
    await page.close().catch(() => {});
  }
}

// ---------------------------------------------------------------------------------- main

async function main() {
  const { positional, opts: raw } = parseArgs(process.argv.slice(2), {
    '--piece': String,
    '--all-pieces': Boolean,
    '--fps': Number,
    '--width': Number,
    '--max-seconds': Number,
    '--from': Number,
    '--to': Number,
    '--speed': Number,
    '--hold': Number,
    '--poster': Number,
    '--theme': String,
    '--no-build': Boolean,
    '--out': String,
    '--out-dir': String,
    '--keep-frames': Boolean,
  });
  if (raw.help) {
    console.log(USAGE);
    return 0;
  }
  if (positional.length !== 1) throw new UsageError('Give exactly one lesson id or route.');
  const opts = {
    fps: raw.fps ?? 12,
    width: Math.round(raw.width ?? 720),
    maxSeconds: raw['max-seconds'] ?? 8,
    from: raw.from,
    to: raw.to,
    speed: raw.speed,
    hold: raw.hold ?? 1,
    poster: raw.poster,
    theme: raw.theme ?? 'light',
    keepFrames: Boolean(raw['keep-frames']),
  };
  if (!Number.isInteger(opts.fps) || opts.fps < 1 || opts.fps > 30)
    throw new UsageError('--fps must be a whole number from 1 to 30.');
  if (opts.width < 160 || opts.width > VIEWPORT.width)
    throw new UsageError(`--width must be between 160 and ${VIEWPORT.width}.`);
  if (!(opts.maxSeconds > 0) || opts.maxSeconds > 60)
    throw new UsageError('--max-seconds must be between 0 and 60.');
  if (opts.hold < 0 || opts.hold > 5)
    throw new UsageError('--hold must be between 0 and 5 seconds.');
  if (!['light', 'dark'].includes(opts.theme)) throw new UsageError('--theme is light or dark.');
  if (opts.speed !== undefined && !(opts.speed > 0))
    throw new UsageError('--speed must be positive.');
  if (raw.piece && raw['all-pieces'])
    throw new UsageError('Use --piece or --all-pieces, not both.');

  const target = parseTarget(positional[0]);
  const dist = resolveDist(raw['out-dir']);
  await requireFfmpeg();
  const server = await prepareSite({ dist, noBuild: Boolean(raw['no-build']) });

  startWatchdog('capture', 4 * 60_000, 'The page or ffmpeg is stuck.');
  const browser = await launchBrowser();
  const context = await browser.newContext({
    viewport: VIEWPORT,
    deviceScaleFactor: 1,
    colorScheme: 'light',
    reducedMotion: 'no-preference',
  });
  context.setDefaultTimeout(15_000);

  const found = await listPieces(context, server, target, opts.theme);
  if (!found.capturable.length) {
    const others = found.onPage.length
      ? ` Pieces on the page that did not register: ${found.onPage.join(', ')}.`
      : ' There is no Piece on the page at all.';
    throw new Failure(`${NO_PIECE}.${others}`);
  }
  let ids;
  if (raw['all-pieces']) ids = found.capturable;
  else if (raw.piece) {
    if (!found.capturable.includes(raw.piece)) {
      throw new Failure(
        found.onPage.includes(raw.piece)
          ? `piece "${raw.piece}" is on the page but is not capturable: wrap its picture in a Scene inside the Piece, see web/src/kit/capture.ts. Capturable here: ${found.capturable.join(', ')}.`
          : `there is no piece "${raw.piece}" on this page. Capturable here: ${found.capturable.join(', ')}.`,
      );
    }
    ids = [raw.piece];
  } else {
    ids = [found.capturable[0]];
    if (found.capturable.length > 1) {
      console.log(
        dim(
          `capturable pieces: ${found.capturable.join(', ')}. Filming the first; choose with --piece <id> or --all-pieces.`,
        ),
      );
    }
  }

  // Media of a lesson belongs to the lesson, also when the page was named by its route.
  const lessonId = target.lessonId ?? found.lessonId;
  const outDir = raw.out
    ? path.resolve(raw.out)
    : lessonId
      ? path.join(WEB_ROOT, 'public', 'media', lessonId)
      : path.join(WEB_ROOT, '.capture', target.slug);

  startWatchdog('capture', 60_000 + ids.length * 3 * 60_000, 'The page or ffmpeg is stuck.');
  const results = [];
  for (const pieceId of ids) {
    results.push(await capturePiece({ context, server, target, pieceId, opts, outDir }));
  }
  console.log(
    `\n${green(`captured ${results.length} piece(s)`)} into ${outDir}` +
      (lessonId && !raw.out
        ? dim(
            `\nOn a page: mediaUrl('${lessonId}', '<piece>.gif'). In the lesson README: ../../../web/public/media/${lessonId}/<piece>.gif`,
          )
        : ''),
  );
  return 0;
}

runMain('capture', USAGE, main);
