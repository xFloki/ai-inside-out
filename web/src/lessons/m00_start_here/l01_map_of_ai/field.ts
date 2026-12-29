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

/**
 * Which milestone the timeline shows at position `pos`, counted in steps: the one it is
 * heading to. The card changes as soon as a step starts, so a press of "next" is answered
 * at once and the cursor travels while the learner already reads.
 */
export function milestoneAt(pos: number, count: number): number {
  return Math.min(count - 1, Math.max(0, Math.ceil(pos - 1e-6)));
}

/**
 * Vertical offsets that keep neighbors in the same lane from sitting on top of each other.
 * Marks closer than `minGap` to the previous mark of their lane form a run, and a run walks
 * through `levels` (multiples of `offset`): by default above, below, above…
 */
export function staggerOffsets(
  xs: readonly number[],
  lanes: readonly string[],
  minGap: number,
  offset: number,
  levels: readonly number[] = [-1, 1],
): number[] {
  const out = xs.map(() => 0);
  const last = new Map<string, number>();
  const place = xs.map(() => 0); // position of each mark in its run
  xs.forEach((x, i) => {
    const previous = last.get(lanes[i]);
    if (previous !== undefined && x - xs[previous] < minGap) {
      if (place[previous] === 0) out[previous] = levels[0] * offset;
      place[i] = place[previous] + 1;
      out[i] = levels[place[i] % levels.length] * offset;
    }
    last.set(lanes[i], i);
  });
  return out;
}
