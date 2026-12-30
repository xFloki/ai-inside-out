/**
 * Prose components: the parts of a lesson page that sit on paper, between the
 * instruments. They are Astro components, used directly in lesson MDX:
 *
 *   import { Callout, Term, Figure, Exercise, LessonLink, CodeFromRepo } from '@kit/prose';
 *
 * Quiz is a Svelte island and is imported on its own:
 *
 *   import Quiz from '@kit/Quiz.svelte';
 *   <Quiz client:visible question="…" options={['…', '…']} answer={0} explain="…" />
 *
 * Gallery with live examples: /kit/prose/ on the site.
 */
export { default as Callout } from './Callout.astro';
export { default as Term } from './Term.astro';
export { default as Figure } from './Figure.astro';
export { default as Exercise } from './Exercise.astro';
export { default as Optional } from './Optional.astro';
export { default as LessonLink } from './LessonLink.astro';
export { default as CodeFromRepo } from './CodeFromRepo.astro';

// Paper patterns (block FV): the rhythm of a lesson page between the pieces.
// Guide: docs/PATTERNS.md. Gallery: /kit/patterns/ on the site.
export { default as Spread } from './Spread.astro';
export { default as Walkthrough } from './Walkthrough.astro';
export { default as WalkStep } from './WalkStep.astro';
export { default as KeyIdea } from './KeyIdea.astro';
export { default as Tiles } from './Tiles.astro';
export { default as Tile } from './Tile.astro';
export { default as Tabs } from './Tabs.astro';
export { default as Tab } from './Tab.astro';
export { default as Formula } from './Formula.astro';
export { default as Pipeline } from './Pipeline.astro';
export { default as Sketch } from './Sketch.astro';
export { default as Stats } from './Stats.astro';
export { default as Stat } from './Stat.astro';
export { default as Recap } from './Recap.astro';
export { default as DrawOnce } from './DrawOnce.astro';
