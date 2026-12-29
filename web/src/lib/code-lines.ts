/**
 * Shiki transformer: what base.css needs so that no code block has to scroll sideways.
 *
 * Every line learns its own indentation (`--in`), so when it has to wrap, the rest of it continues
 * under the code and not at the margin. A block whose longest line does not fit in half a page is
 * marked `is-wide`, and gets the larger column when it stands beside text. One with several lines
 * that do not fit there either is marked `is-full`, and goes under its text.
 *
 * Used for Markdown code (astro.config.mjs) and for CodeFromRepo.
 */
import type { ShikiConfig } from 'astro';

interface Node {
  type: string;
  value?: string;
  children?: Node[];
}
type Transformer = NonNullable<ShikiConfig['transformers']>[number];

/** Characters that fit in one of two equal columns at the size code has there. */
const HALF = 62;
/** The same for the larger of a 2:3 pair, and how many longer lines are too many. */
const LARGER = 77;
const TOO_MANY = 4;

const textOf = (node: Node): string =>
  node.value ?? (node.children ?? []).map((child) => textOf(child)).join('');

export const indentOf = (line: string) => line.length - line.trimStart().length;

export const codeLines = {
  name: 'aio-code-lines',
  line(node) {
    const indent = indentOf(textOf(node as Node));
    if (indent) node.properties.style = `--in:${indent}`;
  },
  pre(node) {
    const lengths = this.source.split('\n').map((l) => l.trimEnd().length);
    if (lengths.filter((n) => n > LARGER).length >= TOO_MANY) this.addClassToHast(node, 'is-full');
    else if (lengths.some((n) => n > HALF)) this.addClassToHast(node, 'is-wide');
  },
} satisfies Transformer;
