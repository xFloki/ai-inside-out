import { expect, test } from 'vitest';
import remarkSvgText from './remark-svg-text';

const label = () => ({ type: 'paragraph', children: [{ type: 'text', value: '76%' }] });

test('a label on its own line loses its paragraph, also when nested', () => {
  const tree = {
    type: 'root',
    children: [
      {
        type: 'mdxJsxFlowElement',
        name: 'Sketch',
        children: [
          {
            type: 'mdxJsxFlowElement',
            name: 'text',
            children: [{ type: 'mdxJsxFlowElement', name: 'tspan', children: [label()] }],
          },
        ],
      },
    ],
  };
  remarkSvgText()(tree);
  expect(tree.children[0]!.children[0]!.children[0]!.children).toEqual([
    { type: 'text', value: '76%' },
  ]);
});

test('paragraphs everywhere else stay', () => {
  const tree = {
    type: 'root',
    children: [label(), { type: 'mdxJsxFlowElement', name: 'KeyIdea', children: [label()] }],
  };
  const before = structuredClone(tree);
  remarkSvgText()(tree);
  expect(tree).toEqual(before);
});
