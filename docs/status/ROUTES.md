# Learning routes, roadmap and skill tree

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

## Roadmap (`/roadmap/`, code in `web/src/roadmap/`)

- **What it is.** The course in four parts. Lessons, titles and what each one builds on come from
  the course; `roadmap.ts` adds only the parts, the best reading order and the work that is not in
  the course yet, from the course review of 2026-12-29.
- **Keeping it current.** Give a planned item the lesson's real id: when the lesson is merged it
  turns into a ready one by itself and keeps its place. Items with a short name of their own (labs,
  sections, exercises) must be removed by hand, or added to their lesson, when they are done.
- **Order.** No lesson asks for one that comes later. The map suggests four places that differ from
  the lesson numbers: tool use before context engineering (m06), scaling up after pretraining
  (m05), judging a detector after generalization (m01), text from files before chunking (m07). The
  "Next" links still follow the course order.
- **Review.** One fresh reader, 4 must-fix findings, fixed and tested by the author.

## Skill tree (on the landing page, `/#course`; code in `web/src/tree/`)

- **What it is.** Every lesson with a page as a lamp, tied to the ones it builds on. It lights when
  its exercises are done or the learner says they know it. The drawing is worked out from each
  page's `prerequisites`, so new lessons join by themselves.
- **Place.** It replaces the lesson list (`CourseMap.astro`) and keeps its links to module pages and
  tests and the progress reset (`ProgressReset.astro`). The star marks are gone from the page.
- **Two drawings.** Wide: small trees side by side. Narrow: one line with branches; there a lesson
  hangs only from the last one it needs in its module, and the panel names the rest.
- **Stores.** Progress is only read, through the kit. "I know this already" is `aio:known:v1`, and
  the lamps already seen lit are `aio:tree:v1`; `resetProgress` in the kit clears both, and the
  route.
- **Color.** A lit lamp takes the color of what its lesson is mostly about, `mainPlate` in
  `web/src/data/lit.ts`; ink means the whole model. Add a line there for a new lesson.
- **Phones.** The four parts fold, and only the one with the suggested lesson starts open.
- **Review.** One fresh reader (2 must-fix and 9 smaller findings, all fixed), then Tiza's five
  changes: color, ink for the path, fewer lines, folding parts, a shorter key.
