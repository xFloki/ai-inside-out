/**
 * Named regions of a source file, for showing real code on a page.
 *
 * A region is marked in the source with a comment line and closed with another:
 *
 *     Python          # region: fit      …   # endregion
 *     TS / JS         // region: fit     …   // endregion
 *
 * Regions may nest. Marker lines never appear in what is extracted.
 * Everything here is pure (no file access): `CodeFromRepo.astro` reads the file
 * at build time and calls `extractRegion`.
 */

/** Thrown for a missing region or for markers that do not pair up. */
export class RegionError extends Error {
  /** Names of the regions that do exist in the source, in file order. */
  readonly regions: string[];

  constructor(message: string, regions: string[] = []) {
    super(message);
    this.name = 'RegionError';
    this.regions = regions;
  }
}

export interface Region {
  name: string;
  /** 1-based line number of the opening marker. */
  open: number;
  /** 1-based line number of the closing marker. */
  close: number;
}

export interface Extract {
  /** The code to show: markers removed, blank edges trimmed, dedented. */
  code: string;
  /** 1-based line of the first line shown, in the original file. */
  startLine: number;
  /** 1-based line of the last line shown, in the original file. */
  endLine: number;
  /** Every region name in the file, in file order. */
  regions: string[];
}

const OPEN = /^\s*(?:#|\/\/)\s*region:\s*(.*?)\s*$/;
const CLOSE = /^\s*(?:#|\/\/)\s*endregion\b/;
const NAME = /^[A-Za-z0-9][A-Za-z0-9_.-]*$/;

function splitLines(source: string): string[] {
  return source.replace(/^\uFEFF/, '').split(/\r?\n/);
}

/** Finds every region and checks that the markers pair up. */
export function parseRegions(source: string): {
  lines: string[];
  regions: Region[];
  markers: Set<number>;
} {
  const lines = splitLines(source);
  const regions: Region[] = [];
  const markers = new Set<number>();
  const stack: Region[] = [];

  lines.forEach((line, i) => {
    const n = i + 1;
    const open = OPEN.exec(line);
    if (open) {
      const name = open[1];
      if (!NAME.test(name)) {
        throw new RegionError(
          `line ${n}: "${line.trim()}" is not a valid region marker. A region name uses letters, digits, "_", "-" and "." only.`,
        );
      }
      if (regions.some((r) => r.name === name)) {
        throw new RegionError(
          `line ${n}: region "${name}" is defined twice. Region names must be unique in a file.`,
        );
      }
      const region = { name, open: n, close: -1 };
      regions.push(region);
      stack.push(region);
      markers.add(n);
    } else if (CLOSE.test(line)) {
      const region = stack.pop();
      if (!region)
        throw new RegionError(`line ${n}: "endregion" without a matching "region: name" above it.`);
      region.close = n;
      markers.add(n);
    }
  });

  if (stack.length > 0) {
    const open = stack[stack.length - 1];
    throw new RegionError(
      `region "${open.name}" (opened on line ${open.open}) is never closed with "endregion".`,
    );
  }
  return { lines, regions, markers };
}

/** Names of the regions in a source text, in file order. */
export function listRegions(source: string): string[] {
  return parseRegions(source).regions.map((r) => r.name);
}

// region: dedent
/** Removes the indentation that every non-blank line shares. */
export function dedent(lines: readonly string[]): string[] {
  let common: string | null = null;
  for (const line of lines) {
    if (line.trim() === '') continue;
    const indent = /^[ \t]*/.exec(line)![0];
    if (common === null) {
      common = indent;
      continue;
    }
    let shared = 0;
    const limit = Math.min(common.length, indent.length);
    while (shared < limit && common[shared] === indent[shared]) shared++;
    common = common.slice(0, shared);
  }
  const cut = common?.length ?? 0;
  return lines.map((line) => (line.trim() === '' ? '' : line.slice(cut)));
}
// endregion

/**
 * The code of one region, or of the whole file when `region` is not given.
 * Nested region markers are stripped, blank lines at the edges are dropped and
 * the block is dedented.
 */
export function extractRegion(source: string, region?: string): Extract {
  const { lines, regions, markers } = parseRegions(source);
  const names = regions.map((r) => r.name);

  let from = 1;
  let to = lines.length;
  if (region !== undefined) {
    const found = regions.find((r) => r.name === region);
    if (!found) {
      const have =
        names.length > 0 ? `Regions that exist: ${names.join(', ')}.` : 'The file has no regions.';
      throw new RegionError(`no region "${region}". ${have}`, names);
    }
    from = found.open + 1;
    to = found.close - 1;
  }

  const kept: { n: number; text: string }[] = [];
  for (let n = from; n <= to; n++) {
    if (!markers.has(n)) kept.push({ n, text: lines[n - 1] });
  }
  while (kept.length > 0 && kept[0].text.trim() === '') kept.shift();
  while (kept.length > 0 && kept[kept.length - 1].text.trim() === '') kept.pop();
  if (kept.length === 0) {
    throw new RegionError(
      region !== undefined ? `region "${region}" is empty.` : 'the file is empty.',
      names,
    );
  }

  return {
    code: dedent(kept.map((k) => k.text)).join('\n'),
    startLine: kept[0].n,
    endLine: kept[kept.length - 1].n,
    regions: names,
  };
}

const LANG_BY_EXT: Record<string, string> = {
  py: 'python',
  java: 'java',
  xml: 'xml',
  pyi: 'python',
  ts: 'ts',
  mts: 'ts',
  tsx: 'tsx',
  js: 'js',
  mjs: 'js',
  cjs: 'js',
  jsx: 'jsx',
  svelte: 'svelte',
  astro: 'astro',
  json: 'json',
  jsonl: 'json',
  toml: 'toml',
  yaml: 'yaml',
  yml: 'yaml',
  sh: 'bash',
  bash: 'bash',
  md: 'markdown',
  mdx: 'mdx',
  css: 'css',
  html: 'html',
  sql: 'sql',
};

/** Highlighter language for a file path, from its extension ("text" when unknown). */
export function langFromFile(file: string): string {
  const ext = /\.([A-Za-z0-9]+)$/.exec(file)?.[1].toLowerCase() ?? '';
  return LANG_BY_EXT[ext] ?? 'text';
}
