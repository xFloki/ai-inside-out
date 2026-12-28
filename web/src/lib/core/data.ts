import { dataUrl } from './paths';

const cache = new Map<string, Promise<unknown>>();

/**
 * Fetches a JSON file exported by `lessons/<lessonId>/export.py` into
 * web/public/data/<lessonId>/. Cached per URL for the page's lifetime.
 *
 *   const run = await loadData<Run>('m01_learning_from_data/l01_linear_regression', 'run.json');
 */
export function loadData<T = unknown>(lessonId: string, file: string): Promise<T> {
  const url = dataUrl(lessonId, file);
  let hit = cache.get(url);
  if (!hit) {
    hit = fetch(url).then((res) => {
      if (!res.ok) throw new Error(`Could not load ${url} (HTTP ${res.status}). Run the lesson's export script.`);
      return res.json();
    });
    cache.set(url, hit);
  }
  return hit as Promise<T>;
}

type TypedArrayName = 'float32' | 'int8' | 'uint8' | 'int32';

const CTORS = {
  float32: Float32Array,
  int8: Int8Array,
  uint8: Uint8Array,
  int32: Int32Array,
} as const;

/**
 * Fetches a raw binary file (weights, embeddings) as a typed array.
 * Binary files are little-endian, as written by `lessons/common/export.py`.
 */
export async function loadBinary<K extends TypedArrayName>(
  lessonId: string,
  file: string,
  dtype: K,
): Promise<InstanceType<(typeof CTORS)[K]>> {
  const url = dataUrl(lessonId, file);
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Could not load ${url} (HTTP ${res.status}). Run the lesson's export script.`);
  const buf = await res.arrayBuffer();
  return new CTORS[dtype](buf) as InstanceType<(typeof CTORS)[K]>;
}
