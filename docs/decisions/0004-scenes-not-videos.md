# 0004. Deterministic scenes captured to GIF and MP4; no video stack

Status: accepted · Date: 2026-12-29 · Decided by: planning thread

## Context

The course should show "what is happening technically" in motion, both on the site and as GIFs in
READMEs. A separate animation toolchain would mean a second implementation of every visual, which
would drift from the interactive one.

## Decision

Every star piece is a **scene**: its picture is a function of a time or step value, never of
wall-clock timers. That gives the learner play, pause, step and scrub, and gives us exact capture:
`pnpm capture <lessonId>` opens the piece in capture mode in headless Chrome, seeks frame by frame,
screenshots each frame, and assembles MP4, GIF and a poster PNG with ffmpeg. GIFs stay under 4 MB
(at most 8 s, 12 fps, 720 px wide).

## Consequences

One source of truth for each animation; media is reproducible on any machine and never out of
date for long. Narrated videos are out of scope for now. Pieces must be written so that state
derives from time, which the lesson doctor nudges (`wall-clock`).

## Revisit when

Narrated module videos are wanted: build them from the same scenes plus a voice track.
