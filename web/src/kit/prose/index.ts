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
export { default as LessonLink } from './LessonLink.astro';
export { default as CodeFromRepo } from './CodeFromRepo.astro';
