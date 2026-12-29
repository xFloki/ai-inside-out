/**
 * Runs Python for the exercises in web/src/build/, away from the page, so that a heavy or
 * endless program cannot freeze it. Served as it is, next to Pyodide's own files, by
 * src/pages/py/[file].ts. The page talks to it through ./python.ts.
 *
 * In:  { id, kind: 'run' | 'draw' | 'grade', request }   (request: see harness.py)
 * Out: { kind: 'progress', done, total } while Python loads, { kind: 'ready', version },
 *      { kind: 'failed', message }, and { id, result } for every request.
 */
const here = new URL('./', self.location.href).href;
const SIZES = { 'pyodide.asm.wasm': 9_597_892, 'python_stdlib.zip': 2_545_550 };
const total = Object.values(SIZES).reduce((a, b) => a + b, 0);
const loaded = {};

/** Counts the bytes of the two large files as they arrive. */
const plainFetch = self.fetch.bind(self);
self.fetch = async (input, init) => {
  const url = String(input?.url ?? input);
  const reply = await plainFetch(input, init);
  const file = url.split('/').pop();
  if (!SIZES[file] || !reply.ok || !reply.body) return reply;
  const count = new TransformStream({
    transform(chunk, controller) {
      loaded[file] = (loaded[file] ?? 0) + chunk.byteLength;
      const done = Object.values(loaded).reduce((a, b) => a + b, 0);
      self.postMessage({ kind: 'progress', done, total });
      controller.enqueue(chunk);
    },
  });
  return new Response(reply.body.pipeThrough(count), {
    status: reply.status,
    headers: reply.headers,
  });
};

const ready = (async () => {
  const { loadPyodide } = await import(`${here}pyodide.mjs`);
  const python = await loadPyodide({ indexURL: here });
  python.runPython(await (await plainFetch(`${here}harness.py`)).text());
  self.postMessage({ kind: 'ready', version: python.runPython('sys.version.split()[0]') });
  return python;
})();
ready.catch((error) => self.postMessage({ kind: 'failed', message: String(error) }));

self.onmessage = async ({ data: { id, kind, request } }) => {
  const python = await ready;
  const call = python.globals.get(kind);
  self.postMessage({ id, result: JSON.parse(call(JSON.stringify(request))) });
  call.destroy();
};
