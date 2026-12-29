import { expect, it } from 'vitest';
import { codeLines } from './code-lines';

it('gives every line its own indentation, through nested spans', () => {
  const node = {
    type: 'element',
    properties: {} as Record<string, unknown>,
    children: [
      { type: 'element', children: [{ type: 'text', value: '    ' }] },
      { type: 'element', children: [{ type: 'text', value: '  return 1' }] },
    ],
  };
  codeLines.line.call({} as never, node as never);
  expect(node.properties.style).toBe('--in:6');
});

it('marks a block by how much room its lines need', () => {
  const marks = (...lengths: number[]) => {
    const names: string[] = [];
    const context = {
      source: lengths.map((n) => 'x'.repeat(n)).join('\n'),
      addClassToHast: (_: never, name: string) => names.push(name),
    };
    codeLines.pre.call(context as never, {} as never);
    return names;
  };
  expect(marks(62, 10)).toEqual([]);
  expect(marks(63)).toEqual(['is-wide']);
  expect(marks(90, 90, 90)).toEqual(['is-wide']);
  expect(marks(90, 90, 90, 90)).toEqual(['is-full']);
});
