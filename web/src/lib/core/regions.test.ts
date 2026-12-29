import { describe, expect, it } from 'vitest';
import { RegionError, dedent, extractRegion, langFromFile, listRegions } from './regions';
import ownSource from './regions.ts?raw';

const PY = [
  'import numpy as np',
  '',
  '',
  'def fit(x, y, steps=100):',
  '    w, b = 0.0, 0.0',
  '    # region: loop',
  '    for _ in range(steps):',
  '        # region: gradients',
  '        error = w * x + b - y',
  '        dw = 2 * np.mean(error * x)',
  '        # endregion',
  '',
  '        w -= 0.1 * dw',
  '    # endregion',
  '    return w, b',
  '',
].join('\n');

const TS = [
  'export const answer = 42;',
  '// region: add',
  'export function add(a: number, b: number): number {',
  '  return a + b;',
  '}',
  '// endregion',
  '',
].join('\n');

describe('listRegions', () => {
  it('lists regions in file order, nested ones included', () => {
    expect(listRegions(PY)).toEqual(['loop', 'gradients']);
    expect(listRegions(TS)).toEqual(['add']);
    expect(listRegions('x = 1\n')).toEqual([]);
  });
});

describe('extractRegion', () => {
  it('returns a dedented Python region without its nested markers', () => {
    const out = extractRegion(PY, 'loop');
    expect(out.code).toBe(
      [
        'for _ in range(steps):',
        '    error = w * x + b - y',
        '    dw = 2 * np.mean(error * x)',
        '',
        '    w -= 0.1 * dw',
      ].join('\n'),
    );
    expect(out.startLine).toBe(7);
    expect(out.endLine).toBe(13);
    expect(out.regions).toEqual(['loop', 'gradients']);
  });

  it('returns a nested region on its own', () => {
    const out = extractRegion(PY, 'gradients');
    expect(out.code).toBe('error = w * x + b - y\ndw = 2 * np.mean(error * x)');
    expect([out.startLine, out.endLine]).toEqual([9, 10]);
  });

  it('reads // markers in TypeScript', () => {
    expect(extractRegion(TS, 'add').code).toBe(
      'export function add(a: number, b: number): number {\n  return a + b;\n}',
    );
  });

  it('returns the whole file minus marker lines when no region is asked for', () => {
    const out = extractRegion(PY);
    expect(out.code).not.toMatch(/region/);
    expect(out.code.split('\n')[0]).toBe('import numpy as np');
    expect(out.code.endsWith('    return w, b')).toBe(true);
    expect(out.code.split('\n')).toHaveLength(PY.trimEnd().split('\n').length - 4);
  });

  it('accepts Windows line endings and trims blank edges', () => {
    const out = extractRegion('# region: a\r\n\r\n  x = 1\r\n\r\n# endregion\r\n', 'a');
    expect(out.code).toBe('x = 1');
    expect([out.startLine, out.endLine]).toEqual([3, 3]);
  });

  it('accepts a named endregion and loose spacing', () => {
    expect(
      extractRegion('#region:  a.b-c_1 \ny = 2\n#  endregion: a.b-c_1\n', 'a.b-c_1').code,
    ).toBe('y = 2');
  });

  it('names the regions that exist when the one asked for is missing', () => {
    let error: unknown;
    try {
      extractRegion(PY, 'lop');
    } catch (e) {
      error = e;
    }
    expect(error).toBeInstanceOf(RegionError);
    expect((error as RegionError).message).toContain('no region "lop"');
    expect((error as RegionError).message).toContain('loop, gradients');
    expect((error as RegionError).regions).toEqual(['loop', 'gradients']);
    expect(() => extractRegion('x = 1\n', 'a')).toThrow(/has no regions/);
  });

  it('rejects markers that do not pair up', () => {
    expect(() => extractRegion('# region: a\nx = 1\n')).toThrow(
      /"a" \(opened on line 1\) is never closed/,
    );
    expect(() => extractRegion('x = 1\n# endregion\n')).toThrow(/line 2: "endregion" without/);
    expect(() => extractRegion('# region: a\n# endregion\n# region: a\n# endregion\n')).toThrow(
      /defined twice/,
    );
    expect(() => extractRegion('# region: two words\n# endregion\n')).toThrow(
      /not a valid region marker/,
    );
    expect(() => extractRegion('# region: a\n\n# endregion\n', 'a')).toThrow(/is empty/);
  });

  it('does not mistake ordinary comments for markers', () => {
    const source = '# regions are fun\n# a region: of space\nx = "# region: no"\n// endregions\n';
    expect(listRegions(source)).toEqual([]);
    expect(extractRegion(source).code.split('\n')).toHaveLength(4);
  });
});

describe('dedent', () => {
  it('removes only the indentation every non-blank line shares', () => {
    expect(dedent(['    a', '      b', '', '    c'])).toEqual(['a', '  b', '', 'c']);
    expect(dedent(['\ta', '\t\tb'])).toEqual(['a', '\tb']);
    expect(dedent(['a', '  b'])).toEqual(['a', '  b']);
    expect(dedent(['   ', ''])).toEqual(['', '']);
  });
});

describe('langFromFile', () => {
  it('maps extensions to highlighter languages', () => {
    expect(langFromFile('lessons/m01_x/l01_y/gradient_descent.py')).toBe('python');
    expect(langFromFile('web/src/lib/core/math.ts')).toBe('ts');
    expect(langFromFile('web/scripts/shot.mjs')).toBe('js');
    expect(langFromFile('web/src/kit/Piece.svelte')).toBe('svelte');
    expect(langFromFile('LICENSE')).toBe('text');
  });
});

describe('regions.ts itself', () => {
  it('keeps the region that the kit gallery shows', () => {
    expect(listRegions(ownSource)).toContain('dedent');
    expect(extractRegion(ownSource, 'dedent').code).toContain('export function dedent');
  });
});
