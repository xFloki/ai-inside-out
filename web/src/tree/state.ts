/** What each node of the tree shows, from what the learner has done or knows. */
import type { Graph } from '@/roadmap/graph';
import {
  lessonCount,
  lessonProgress,
  lessonState,
  type ProgressData,
} from '@kit/exercises/progress';
import { isKnown } from './known';

/** lit: done or known. open: everything it builds on is lit, so it can be next. */
export type Glow = 'done' | 'known' | 'open' | 'dim';

export interface NodeState {
  glow: Glow;
  /** Share of the exercises done, 0 to 1. */
  share: number;
  text: string;
  /** Some exercises done, not all. */
  begun: boolean;
}

export const isLit = (state: NodeState): boolean => state.glow === 'done' || state.glow === 'known';

export function treeState(
  graph: Graph,
  data: ProgressData,
  known: Set<string>,
): Record<string, NodeState> {
  const lit = (id: string) =>
    lessonState(lessonProgress(data, id)) === 'done' || isKnown(known, id);
  return Object.fromEntries(
    Object.entries(graph).map(([id, needs]) => {
      const saved = lessonProgress(data, id);
      const state = lessonState(saved);
      const { done, total } = lessonCount(saved);
      const glow: Glow =
        state === 'done' ? 'done' : lit(id) ? 'known' : needs.every(lit) ? 'open' : 'dim';
      const begun = !lit(id) && state === 'started';
      const text =
        glow === 'done'
          ? 'Done'
          : glow === 'known'
            ? 'You know this already'
            : state === 'started'
              ? `${done} of ${total} exercises done`
              : [state === 'seen' ? 'Opened' : '', glow === 'open' ? 'You can take this next' : '']
                  .filter(Boolean)
                  .join('. ');
      return [id, { glow, share: total ? done / total : 0, text, begun }];
    }),
  );
}

/**
 * The lesson to suggest: one that is half done, or the first one that is open. An optional lesson
 * comes up only when it is half done, or when no main lesson is left.
 */
export function suggest(
  order: string[],
  states: Record<string, NodeState>,
  isOptional: (id: string) => boolean = () => false,
): string | undefined {
  const open = order.filter((id) => states[id].glow === 'open');
  return order.find((id) => states[id].begun) ?? open.find((id) => !isOptional(id)) ?? open.at(0);
}
