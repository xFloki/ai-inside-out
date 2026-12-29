---
name: capture-media
description: Capture a star piece of the AI Inside Out course to GIF, MP4 and poster PNG, check the result, and embed it in READMEs. Use when a star lesson needs media, when a scene changed, or when asked for GIFs or videos of the site.
---

# Capture media

Star pieces are deterministic scenes: their picture is a function of a time or step value. The
capture script seeks the scene frame by frame, screenshots each frame in headless Chrome, and
assembles the frames with ffmpeg. Nothing is recorded in real time, so the result is the same on
every machine.

## Before capturing

- The lesson passes `pnpm check:lesson <lessonId>`.
- The scene registers itself for capture (the kit's `Scene` does this) and has a duration.
- The scene tells its story in **8 seconds or less**: the first frame already shows what the
  piece is, something visibly changes in every second, and the last frame is the result. If the
  full scene is longer, capture the part that shows the mechanism.

## Capture

```bash
pnpm capture <lessonId>                       # the first capturable piece on the page
pnpm capture <lessonId> --piece <pieceId>     # one piece by its id
pnpm capture <lessonId> --all-pieces          # every capturable piece
```

Output: `web/public/media/<lessonId>/<pieceId>.gif`, `.mp4` (1280×720) and `.png` (the poster
frame). A scene longer than 8 seconds is played faster to fit, never cut; use `--from` and `--to`
to film only the part that shows the mechanism, and `--poster <s>` to choose the poster frame.
All options, the capture contract and troubleshooting are in `web/scripts/README.md`.

The script seeks back to three moments after filming and warns if a picture changed. That
warning means the scene is not a pure function of its time (a timer, `Math.random()`, a CSS
transition on a data mark, or state kept between seeks): fix the scene, do not ignore it.

If another agent is working in the same checkout, give the run its own build folder:
`AIO_DIST=/tmp/<name>/dist pnpm capture <lessonId>`.

## Check what you captured

1. **Budgets** (the doctor enforces them): each GIF under 4 MB (at most 8 s, 12 fps, 720 px wide),
   other files under 8 MB.
2. **Look at it.** Open the poster PNG with the Read tool. Then pull five frames out of the MP4
   and open them:

   ```bash
   ffmpeg -v error -i web/public/media/<lessonId>/<piece>.mp4 -vf fps=5/8 -frames:v 5 /tmp/frame-%d.png
   ```

   The frames must differ and show the mechanism progressing. Text must be readable at the GIF's
   size. No cut-off frame, no blank first frame, no loading state.

3. If the GIF is too big: shorten the scene, lower the frame count, or simplify what moves. Do
   not raise the budget.

## Embed

In `lessons/<lessonId>/README.md`, under the summary:

```markdown
![<what the animation shows>](../../../web/public/media/<lessonId>/<piece>.gif)
```

The alt text says what happens in the animation ("Gradient descent rolling down the loss surface
while the line fits the points"), not "demo" or "animation". The integrator picks GIFs for the
module READMEs and the root README from these.

Commit the media with the lesson. If the scene changes later, capture again: stale media is worse
than no media.
