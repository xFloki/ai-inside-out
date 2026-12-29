/**
 * /py/…: Python for the browser. Pyodide's files come from node_modules, so the repository does
 * not carry 14 MB of them, and the site still loads nothing from another host.
 */
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import type { APIRoute } from 'astro';
import harness from '@/build/python/harness.py?raw';
import worker from '@/build/python/worker.js?raw';

const own: Record<string, string> = { 'harness.py': harness, 'worker.js': worker };
const pyodide = [
  'pyodide.mjs',
  'pyodide.asm.mjs',
  'pyodide.asm.wasm',
  'python_stdlib.zip',
  'pyodide-lock.json',
];
const TYPES: Record<string, string> = {
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.wasm': 'application/wasm',
  '.json': 'application/json',
  '.zip': 'application/zip',
  '.py': 'text/plain',
};

export const getStaticPaths = () =>
  [...Object.keys(own), ...pyodide].map((file) => ({ params: { file } }));

export const GET: APIRoute = ({ params }) => {
  const file = params.file!;
  const folder = path.dirname(
    createRequire(path.resolve('package.json')).resolve('pyodide/package.json'),
  );
  const body = own[file] ?? new Uint8Array(fs.readFileSync(path.join(folder, file)));
  return new Response(body, { headers: { 'content-type': TYPES[path.extname(file)] } });
};
