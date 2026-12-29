/** Text with `backticks` split into plain and code parts. No HTML is ever injected. */
export type RichPart = { code: boolean; text: string };

export function richParts(text: string): RichPart[] {
  return text
    .split(/(`[^`]+`)/g)
    .filter((s) => s !== '')
    .map((s) =>
      s.length > 2 && s.startsWith('`') && s.endsWith('`')
        ? { code: true, text: s.slice(1, -1) }
        : { code: false, text: s },
    );
}
