/**
 * Keeps the labels of inline drawings visible.
 *
 * MDX reads text that stands on its own line as a paragraph. Inside an SVG `<text>` element that
 * produces `<text><p>label</p></text>`, and browsers do not draw a `<p>` there: the label vanishes
 * without an error. Prettier breaks long lines exactly that way, so this plugin removes the
 * paragraph instead of asking every author to remember it.
 */
interface Node {
  type: string;
  name?: string | null;
  children?: Node[];
}

const SVG_TEXT = new Set(['text', 'tspan', 'textPath', 'title', 'desc']);

function unwrap(node: Node): void {
  if (!node.children) return;
  if (node.type.startsWith('mdxJsx') && node.name && SVG_TEXT.has(node.name)) {
    node.children = node.children.flatMap((child) =>
      child.type === 'paragraph' ? (child.children ?? []) : [child],
    );
  }
  node.children.forEach(unwrap);
}

export default function remarkSvgText() {
  return (tree: unknown) => unwrap(tree as Node);
}
