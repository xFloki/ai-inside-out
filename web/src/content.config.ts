import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

/**
 * One MDX file per lesson: src/content/lessons/<module>/<lesson>.mdx.
 * The entry id is the lesson id used everywhere in the repo,
 * e.g. "m04_transformer/l05_build_a_gpt".
 */
const lessons = defineCollection({
  loader: glob({
    pattern: '**/*.mdx',
    base: './src/content/lessons',
    generateId: ({ entry }) => entry.replace(/\.mdx$/, ''),
  }),
  schema: z.object({
    title: z.string(),
    summary: z.string().max(220),
    module: z.string().regex(/^m\d{2}_[a-z0-9_]+$/),
    order: z.number().int().positive(),
    block: z.string(),
    level: z.enum(['intro', 'core', 'advanced']),
    prerequisites: z.array(z.string()).default([]),
    status: z.enum(['draft', 'ready', 'reviewed']).default('draft'),
    updated: z.coerce.date(),
    // Optional: time a learner needs, in minutes. Estimated from words when missing.
    minutes: z.number().int().positive().optional(),
  }),
});

export const collections = { lessons };
