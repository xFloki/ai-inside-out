/** Turns the question files into what ModuleTest takes: each question with its lesson's title and link. */
import { findLesson } from '@/data/curriculum';
import { lessonHref } from '@core/paths';
import type { ModuleQuestion } from '@kit/exercises/module-test';
import { defineQuestions } from '@kit/exercises/questions';
import { fundamentals } from './fundamentals';
import { training } from './training';
import type { FinalQuestion } from './types';

/** `id` is the key the best score is saved under (progress.ts), next to the module tests. */
export const FINAL_TESTS = {
  fundamentals: { id: 'final/fundamentals', questions: fundamentals },
  training: { id: 'final/training', questions: training },
} as const satisfies Record<string, { id: string; questions: FinalQuestion[] }>;

/** The title and link of a lesson. Fails the build when the id is wrong. */
export function lessonLink(id: string): { title: string; href: string } {
  const lesson = findLesson(id);
  if (!lesson) throw new Error(`final-tests: there is no lesson "${id}".`);
  return { title: lesson.title, href: lessonHref(id) };
}

export function finalQuestions(test: keyof typeof FINAL_TESTS): ModuleQuestion[] {
  const { id, questions } = FINAL_TESTS[test];
  defineQuestions(questions);
  return questions.map((question) => {
    const { title, href } = lessonLink(question.lesson);
    return {
      key: `${id}#${question.id}`,
      lessonId: question.lesson,
      lessonTitle: title,
      lessonHref: href,
      question,
    };
  });
}
