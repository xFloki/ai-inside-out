/**
 * Types and small helpers for the map of the field. The content itself comes from
 * lessons/m00_start_here/l01_map_of_ai/field.py through field.json.
 */
import type { DataKind } from '@kit';

export const LESSON = 'm00_start_here/l01_map_of_ai';

export type RingId = 'ai' | 'ml' | 'dl' | 'genai';

export interface Ring {
  id: RingId;
  name: string;
  parent: RingId | null;
  definition: string;
  how_it_works: string;
  examples: string[];
  modules: string[];
}

export interface Landmark {
  id: string;
  name: string;
  ring: RingId;
  what: string;
  lesson: string | null;
}

export interface Milestone {
  year: number;
  title: string;
  what: string;
  why: string;
  ring: RingId;
  source: string;
  major: boolean;
  lessons: string[];
}

export interface Field {
  rings: Ring[];
  landmarks: Landmark[];
  milestones: Milestone[];
  winters: { name: string; start: number; end: number }[];
  module_titles: Record<string, string>;
  lesson_titles: Record<string, string>;
}

/**
 * One color per ring, chosen for what each ring adds: machine learning learns
 * parameters, deep learning learns representations, generative AI produces outputs.
 * The outer ring, which includes systems that learn nothing, stays neutral.
 */
export const RING_KIND: Record<RingId, DataKind | 'neutral'> = {
  ai: 'neutral',
  ml: 'param',
  dl: 'vector',
  genai: 'prob',
};

export const RING_SHORT: Record<RingId, string> = {
  ai: 'AI',
  ml: 'Machine learning',
  dl: 'Deep learning',
  genai: 'Generative AI',
};

/** "m04_transformer/l02_self_attention" -> "m04_transformer" */
export const moduleOf = (lessonId: string): string => lessonId.split('/')[0];

/** "m04_transformer" -> 4 */
export const moduleNumber = (moduleId: string): number => Number(moduleId.slice(1, 3));

/** Ring ids from the outermost down to `id`: ringPath(rings, 'dl') -> ['ai', 'ml', 'dl']. */
export function ringPath(rings: readonly Ring[], id: RingId): RingId[] {
  const byId = new Map(rings.map((ring) => [ring.id, ring]));
  const path: RingId[] = [];
  let current: RingId | null = id;
  while (current) {
    path.unshift(current);
    current = byId.get(current)?.parent ?? null;
  }
  return path;
}
