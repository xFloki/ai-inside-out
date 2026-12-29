/**
 * Loaders for the files that `lessons/<lessonId>/export.py` writes into
 * web/public/data/<lessonId>/ through lessons/common/export.py.
 *
 *   write_json(LESSON, "run", {...})        -> loadData(LESSON, 'run')
 *   write_tensors(LESSON, "weights", {...}) -> loadTensors(LESSON, 'weights')
 */
import { dataUrl } from './paths';

const JSON_FORMAT = 'aio-data/1';
const TENSOR_FORMAT = 'aio-tensors/1';

export interface DataMeta {
  format: string;
  lesson: string;
  /** Python module that wrote the file, e.g. "lessons.m01_learning_from_data.l01_linear_regression.export". */
  generator: string;
  seed?: number;
  [key: string]: unknown;
}

interface Envelope<T> {
  meta: DataMeta;
  data: T;
}

const cache = new Map<string, Promise<unknown>>();

function fetchOnce<T>(url: string, read: (res: Response) => Promise<T>): Promise<T> {
  let hit = cache.get(url) as Promise<T> | undefined;
  if (!hit) {
    hit = fetch(url).then((res) => {
      if (!res.ok) {
        throw new Error(
          `Could not load ${url} (HTTP ${res.status}). Run the lesson's export script.`,
        );
      }
      return read(res);
    });
    // A failed load must not poison the cache: the next call retries.
    hit.catch(() => cache.delete(url));
    cache.set(url, hit);
  }
  return hit;
}

function isEnvelope(doc: unknown): doc is Envelope<unknown> {
  const meta = (doc as Envelope<unknown> | null)?.meta;
  return typeof meta === 'object' && meta !== null && meta.format === JSON_FORMAT;
}

/** Splits an exported document into payload and meta. Plain JSON has no meta. */
export function unwrapData<T>(doc: unknown): { data: T; meta: DataMeta | null } {
  return isEnvelope(doc) ? { data: doc.data as T, meta: doc.meta } : { data: doc as T, meta: null };
}

const jsonName = (name: string) => (name.endsWith('.json') ? name : `${name}.json`);

/**
 * Loads a JSON data file and returns its payload. Cached for the page's lifetime.
 *
 *   const run = await loadData<Run>('m01_learning_from_data/l01_linear_regression', 'run');
 */
export async function loadData<T = unknown>(lessonId: string, name: string): Promise<T> {
  const doc = await fetchOnce(dataUrl(lessonId, jsonName(name)), (res) => res.json());
  return unwrapData<T>(doc).data;
}

/** Like loadData, but also returns the file's meta (generator module, seed). */
export async function loadDataWithMeta<T = unknown>(
  lessonId: string,
  name: string,
): Promise<{ data: T; meta: DataMeta | null }> {
  const doc = await fetchOnce(dataUrl(lessonId, jsonName(name)), (res) => res.json());
  return unwrapData<T>(doc);
}

const CTORS = {
  float32: Float32Array,
  int8: Int8Array,
  uint8: Uint8Array,
  int16: Int16Array,
  int32: Int32Array,
} as const;

export type TensorDtype = keyof typeof CTORS;
export type TensorData = Float32Array | Int8Array | Uint8Array | Int16Array | Int32Array;

export interface Tensor {
  data: TensorData;
  shape: number[];
  dtype: TensorDtype;
}

export interface TensorManifest {
  meta: DataMeta;
  file: string;
  byteLength: number;
  littleEndian: boolean;
  tensors: Record<
    string,
    { dtype: TensorDtype; shape: number[]; offset: number; byteLength: number }
  >;
}

/** Turns a manifest and its buffer into typed arrays. Views share the buffer (no copy). */
export function parseTensors(
  manifest: TensorManifest,
  buffer: ArrayBuffer,
): Record<string, Tensor> {
  if (manifest.meta?.format !== TENSOR_FORMAT) {
    throw new Error(`Not an ${TENSOR_FORMAT} manifest (format: ${manifest.meta?.format}).`);
  }
  if (buffer.byteLength !== manifest.byteLength) {
    throw new Error(
      `${manifest.file} is ${buffer.byteLength} bytes but its manifest says ${manifest.byteLength}. Re-run the export.`,
    );
  }
  const out: Record<string, Tensor> = {};
  for (const [key, t] of Object.entries(manifest.tensors)) {
    const Ctor = CTORS[t.dtype];
    if (!Ctor) throw new Error(`Unknown dtype "${t.dtype}" for tensor "${key}".`);
    const length = t.byteLength / Ctor.BYTES_PER_ELEMENT;
    out[key] = { data: new Ctor(buffer, t.offset, length), shape: t.shape, dtype: t.dtype };
  }
  return out;
}

/**
 * Loads `<name>.tensors.json` and `<name>.bin` and returns one typed array per tensor.
 *
 *   const w = await loadTensors('m04_transformer/l05_build_a_gpt', 'weights');
 *   w.wte.data   // Float32Array
 *   w.wte.shape  // [65, 128]
 */
export async function loadTensors(lessonId: string, name: string): Promise<Record<string, Tensor>> {
  const manifest = await fetchOnce(
    dataUrl(lessonId, `${name}.tensors.json`),
    (res) => res.json() as Promise<TensorManifest>,
  );
  const buffer = await fetchOnce(dataUrl(lessonId, manifest.file), (res) => res.arrayBuffer());
  return parseTensors(manifest, buffer);
}

/** Converts a generator module name into its path in the repository, for "code behind this" links. */
export function generatorPath(generator: string): string {
  return `${generator.replaceAll('.', '/')}.py`;
}
