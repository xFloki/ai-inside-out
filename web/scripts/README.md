# Site scripts

Three scripts look at the built site in headless Chrome. They serve the build folder under the
site's base path, so they test what gets deployed.

| Script        | Run it as                               | What it is for                                  |
| ------------- | --------------------------------------- | ----------------------------------------------- |
| `verify.mjs`  | `pnpm verify <lessonId>`                | The browser check of the gate, plus screenshots |
| `capture.mjs` | `pnpm capture <lessonId>`               | Film a piece to MP4, GIF and poster PNG         |
| `shot.mjs`    | `node scripts/shot.mjs /route/ out.png` | One quick screenshot of a page or an element    |

`pnpm verify` and `pnpm capture` work from the repository root and from `web/`. A page is named by
its lesson id (`m04_transformer/l05_build_a_gpt`) or, when it is not a lesson, by its route
relative to the base path (`/kit/`, `/`).

Both scripts first run `astro build` with drafts included (`AIO_DRAFTS=1`), printing the build
output only if it fails. `--no-build` skips that and uses the build that is already there.

## verify

```bash
pnpm verify m04_transformer/l05_build_a_gpt
pnpm verify m04_transformer/l05_build_a_gpt /kit/ --no-build
pnpm verify --all                  # every built lesson page, plus / and /kit/
```

| Option            | Meaning                                                                                                                          |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `--all`           | Every page with a `data-lesson` attribute in the build, `/`, `/kit/`                                                             |
| `--no-build`      | Do not build first                                                                                                               |
| `--jobs <n>`      | Pages checked at once: 3 with `--all`, otherwise 1. A page that fails is checked again alone, and called flaky if it then passes |
| `--out <dir>`     | Where screenshots go (default `web/.verify`)                                                                                     |
| `--out-dir <dir>` | Build into and serve this folder instead of `web/dist`                                                                           |

Each page is opened three ways: **desktop** (1280×900, light), **mobile** (360×740, touch, 2×
pixels, light) and **dark** (desktop with `?theme=dark`). The script scrolls through the whole
page so `client:visible` islands hydrate.

It fails (exit code 1) on:

- an HTTP status other than 200 for the page;
- a console error or an uncaught error in the page;
- a failed request to the site itself (a 404 on a data file, a video, an asset);
- an `astro-island` that still has its `ssr` attribute 5 s after scrolling (it did not hydrate);
- a `[data-piece]` element without `data-hydrated="true"`;
- horizontal overflow at any size; the report names the elements that reach furthest right;
- a lesson page without any piece, unless its status is `draft` (then it is a warning);
- two pieces with the same id on one page;
- an image without an `alt` attribute (`alt=""` is fine for decoration);
- an internal link whose target is not in the build, or that leaves the base path;
- a page that stops responding for 45 s.

It warns on: the text `undefined` or `NaN` showing inside a piece, a link to an anchor that does
not exist, an internal link without its trailing slash, a failed request to another host, and on the
phone size a label of a prose drawing (`Sketch`, `Tile`, `KeyIdea`) that leaves its box, runs off the
drawing or touches another label.

Output, per page, in `web/.verify/<lessonId or route>/` (the folder is emptied first):

```
desktop.png  mobile.png  dark.png          full-page screenshots
piece-<id>-desktop.png  piece-<id>-mobile.png    one per piece
```

The paths are printed. Open them: a passing check does not mean the page looks right. The run
ends with one line per page:

```
Summary
  PASS  /kit/                                         islands 1, pieces 9, failures 0, warnings 0  9.7s
  FAIL  m01_learning_from_data/l01_linear_regression  islands 0, pieces 0, failures 1, warnings 1  3.1s
```

A failure names the page, the configurations it happened in and what to do about it. Fix the page;
do not loosen the check.

## capture

```bash
pnpm capture m04_transformer/l05_build_a_gpt                      # the first capturable piece
pnpm capture m04_transformer/l05_build_a_gpt --piece attention-flow
pnpm capture m04_transformer/l05_build_a_gpt --all-pieces --no-build
node scripts/capture.mjs /kit/ --piece kit-piece-demo
```

| Option                  | Default | Meaning                                                     |
| ----------------------- | ------- | ----------------------------------------------------------- |
| `--piece <id>`          | first   | Which piece to film                                         |
| `--all-pieces`          |         | Film every capturable piece on the page                     |
| `--fps <n>`             | 12      | GIF frame rate; the MP4 has twice as many frames            |
| `--width <px>`          | 720     | GIF width; MP4 and poster are always 1280×720               |
| `--max-seconds <s>`     | 8       | Longest film; a longer scene is sped up to fit              |
| `--from <s>` `--to <s>` | all     | Film only this part of the scene (scene seconds)            |
| `--speed <x>`           | auto    | Scene seconds per film second, instead of the automatic fit |
| `--hold <s>`            | 1       | How long the last frame stays, so a loop is readable        |
| `--poster <s>`          | 60%     | Scene time of the poster frame (frame 0 is often empty)     |
| `--theme light\|dark`   | light   | Page theme                                                  |
| `--no-build`            |         | Do not build first                                          |
| `--out <dir>`           |         | Write the three files here instead                          |
| `--out-dir <dir>`       |         | Build into and serve this folder instead of `web/dist`      |
| `--keep-frames`         |         | Keep the PNG frames and print their folder                  |

Output: `web/public/media/<lessonId>/<pieceId>.{mp4,gif,png}`. For a page that is not a lesson
(such as `/kit/`): `web/.capture/<route>/`, which git ignores. The three files are written
together at the end, so a failed run leaves nothing half done.

- **MP4**: H.264, yuv420p, CRF 20, 1280×720, at twice `--fps` (24 fps). Every frame is a real
  frame of the scene, not a duplicate, so motion is smooth.
- **GIF**: every other frame (12 fps), 720 px wide, one palette for the whole film, ordered
  dithering. The budget is 4 MB (`docs/CONVENTIONS.md`). If the GIF is larger, the script retries
  with 128 then 64 colors, then 10 and 8 fps, then 640 and 560 px, says what it did, and fails
  if nothing fits. Then shorten the film (`--from`, `--to`, `--max-seconds`) or calm the scene.
- **PNG**: the frame at 60% of the scene, 1280×720, for `poster=` and link previews.

### The capture contract

Defined in [`../src/kit/capture.ts`](../src/kit/capture.ts). A piece that can be filmed registers

```ts
window.__aio.pieces[id] = { duration, seek(t), ready };
```

A `Scene` inside a `Piece` does this by itself. The script opens the page with `?capture=<id>`,
which makes that piece fill the 1280×720 viewport (a taller scene gets a larger window of the same
shape, scaled back to 1280×720; `html` gets the class `is-capture`), waits up
to 15 s for `ready` (a boolean or a promise) and for fonts, then for every frame calls
`await seek(t)`, waits two animation frames and takes a screenshot.

The film depends on `t` alone, so two runs give the same frames, byte for byte. That only holds if
the picture is a pure function of the scene's time: no `Date.now()`, timers, `Math.random()`, CSS
transitions on data marks, or state carried from one `seek` to the next. After filming, the script
seeks back to three moments and compares; if a picture changed it prints a warning that says so.

A scene longer than `--max-seconds` is played faster, never cut: a 12 s scene becomes an 8 s
film at 1.5×, and the speed is printed.

## shot

```bash
node scripts/shot.mjs /kit/ out.png
node scripts/shot.mjs /kit/ out.png --width 360 --theme dark
node scripts/shot.mjs /kit/ out.png --selector '#piece-kit-heatmap'
```

Options: `--width` (1280), `--height` (900), `--theme light|dark`, `--viewport` (first screen
only), `--selector <css>`, `--scale <n>`. It does not build: run `pnpm build` first, or point it
at another build with `AIO_DIST`.

## Search index

The search dialog in the header ([`../src/components/Search.astro`](../src/components/Search.astro))
reads an index that [Pagefind](https://pagefind.app) makes from the built HTML. `pnpm build` runs
`astro build && pagefind --site dist`, so the deployed site always has one, in `dist/pagefind/`.

- **What is indexed**: elements with `data-pagefind-body`, which are the lesson article
  (`src/layouts/Lesson.astro`) and the glossary entries (`src/pages/glossary.astro`). Every other
  page is left out. [`../pagefind.yml`](../pagefind.yml) lists what is removed from inside those
  bodies: instruments, quizzes, term notes, labels, displayed equations.
- **verify, capture and `pnpm dev` have no index.** They call `astro build` directly, or do not
  build at all. The page asks for nothing from `pagefind/` until someone types in the dialog, so
  the browser check passes either way; typing there shows "Search works on the built site".
- **To try search**, build with the index and serve the result: `pnpm build`, then
  `pnpm --dir web preview`. Next to other agents, use a folder of your own instead of `web/dist`:

  ```bash
  cd web
  AIO_DRAFTS=1 pnpm astro build --outDir /tmp/my-build && pnpm exec pagefind --site /tmp/my-build
  pnpm astro preview --outDir /tmp/my-build
  ```

  Pagefind prints how many pages and words it indexed. A lesson that is missing from the results
  is a draft built without `AIO_DRAFTS=1`, or its page does not use the `Lesson` layout.

## Working next to other agents

`astro build` empties its output folder, so two runs that share `web/dist` would break each
other. The scripts therefore take a lock on the build folder for the whole run and wait for each
other (a line says so). That makes parallel runs correct, but they queue. To not wait at all, give
each worker its own build folder:

```bash
AIO_DIST=/tmp/aio-B04/dist pnpm verify m04_transformer/l05_build_a_gpt
```

A plain `pnpm build` (or the build step of `pnpm check`) does not take the lock: do not run it
into a folder another run is verifying.

## Environment

| Variable                | Meaning                                                           | Default          |
| ----------------------- | ----------------------------------------------------------------- | ---------------- |
| `AIO_DIST`              | Build folder to build into and serve (same as `--out-dir`)        | `web/dist`       |
| `BASE_PATH`, `SITE_URL` | Passed to the build; the server mounts the site under `BASE_PATH` | `/ai-inside-out` |
| `CHROME_PATH`           | Chrome or Chromium executable                                     | found by itself  |
| `FFMPEG_PATH`           | ffmpeg executable (capture only)                                  | `ffmpeg` on PATH |

## Troubleshooting

- **"No Chrome found"**: set `CHROME_PATH` to a Chrome or Chromium executable. The scripts use
  `playwright-core`, which does not download a browser.
- **"ffmpeg was not found"**: install it (`apt install ffmpeg`, `brew install ffmpeg`) or set
  `FFMPEG_PATH`. Only capture needs it.
- **"… has no index.html"**: there is no build in that folder. Drop `--no-build`.
- **HTTP 404 for a lesson page**: the MDX file is missing, or the build was made without drafts.
  Let verify build, or build with `AIO_DRAFTS=1`.
- **Every asset is a 404 and the page is unstyled**: the build and the script disagree about
  `BASE_PATH`. Use the same value for both; the script prints a warning when it sees this.
- **"this page has no capturable piece"**: the picture must be inside a `Scene` inside a `Piece`
  (or call `registerPiece`), and the island needs a `client:` directive.
- **"… was not ready after 15s"**: the scene's `ready` never became true. Check that the data
  file exists (verify reports a 404) and that the scene gets `ready={…}` once it has loaded.
- **"the page stopped responding"**: something on the page never returns: an endless loop, an
  `$effect` that keeps triggering itself, or heavy work on the main thread.
- **"waiting for another verify/capture run"**: another run uses the same build folder. Wait, or
  use your own `AIO_DIST`. A lock whose owner has died is taken over automatically.
- **The scripts never hang**: every run has a global timeout, closes the browser and the server
  when it ends, and exits with 1 on failure and 2 on a wrong command line.
