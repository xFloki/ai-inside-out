export const LESSON = 'm11_beyond_transformers/l01_state_space_and_hybrids';

export type ModelName = 'plain' | 'selective';

/** tracker.json, written by the lesson's export.py. */
export interface Tracker {
  events: string[];
  n_keys: number;
  stream: number[];
  answer: number[];
  models: Record<
    ModelName,
    {
      n_params: number;
      accuracy: number;
      accuracy_by_age: number[];
      sure_by_age: number[];
      beliefs: number[][];
      /** Share every one of the 64 slots keeps at every event, the longest-lasting slot first. */
      keep: number[][];
      /** What is left of the last key in the slot that holds it best. */
      left: number[];
    }
  >;
}
