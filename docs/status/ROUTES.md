# Learning routes

Owner: thread Prisma. Updated: 2026-12-29. Code: `web/src/routes/`, pages: `web/src/pages/routes/`.

- **What it is.** Two short ways through the course: `/routes/open-a-gpt/` (8 stops) and
  `/routes/java-to-agent/` (7 stops). A route only points at lessons. To add or change one, edit
  `web/src/routes/routes.ts`; the build and `routes.test.ts` fail on a lesson that does not exist.
- **For other pages.** `RoutePicker.astro` (no props) shows both routes with the learner's place.
- **Saved state.** `aio:route:v1` holds the route followed and the place on each one. Lesson
  progress is only read. Resetting the progress clears the places.
- **Times** (`time.ts`) are an estimate from assumed paces: the whole course is about 35 hours to
  read and play and 85 in full. No learner has been timed. Replace `PACE` when there are timings.
- **Review notice** (`ReviewNotice.astro`): says that only AI and tests have checked the lessons,
  and opens a prefilled GitHub issue. Change it there once people have reviewed lessons. The link
  works for readers once the repository is public.

Shared files changed: `Lesson.astro`, `course.ts` (`estimateMinutes` now uses `time.ts`),
`SiteHeader.astro` (Routes takes the place of Kit, which stays in the footer; four links do not
fit a phone), `SiteFooter.astro`.

Review: one fresh reader, 5 must-fix findings, fixed and checked in the browser by the author. No
second reader has looked since.
