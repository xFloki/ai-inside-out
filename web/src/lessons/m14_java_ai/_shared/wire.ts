/**
 * Turning request and response bodies into lines for `WireBody.svelte`.
 *
 * Every lesson of this module shows JSON that really crossed a wire (HTTP bodies, tool calls,
 * JSON-RPC frames). This file lays such a value out one line per array item, so a line can carry
 * a mark that says what it is.
 */

/** What a line is, for its color and its note. */
export type Mark = 'new' | 'again' | 'reply' | 'tool' | 'result' | null;

export interface BodyLine {
  /** The text of the line, without indentation. */
  text: string;
  /** Indentation level (two spaces each). */
  indent: number;
  mark: Mark;
  /** Short note at the end of the line, e.g. "earlier turn". */
  note?: string;
}

export const line = (text: string, indent = 0, mark: Mark = null, note?: string): BodyLine => ({
  text,
  indent,
  mark,
  note,
});

/** JSON on one line, with a space after colons and commas like a pretty printer would. */
export function compact(value: unknown): string {
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(compact).join(', ')}]`;
  const entries = Object.entries(value as Record<string, unknown>);
  return `{${entries.map(([k, v]) => `${JSON.stringify(k)}: ${compact(v)}`).join(', ')}}`;
}

/**
 * Lays an object out with one line per top-level field. Arrays named in `expand` get one line
 * per item, and `markItem` decides the mark and note of each item line.
 */
export function objectLines(
  value: Record<string, unknown>,
  expand: readonly string[] = [],
  markItem: (
    field: string,
    index: number,
    count: number,
    item: unknown,
  ) => { mark: Mark; note?: string } | null = () => null,
): BodyLine[] {
  const out: BodyLine[] = [line('{')];
  const entries = Object.entries(value);
  entries.forEach(([key, field], i) => {
    const comma = i < entries.length - 1 ? ',' : '';
    if (expand.includes(key) && Array.isArray(field)) {
      out.push(line(`${JSON.stringify(key)}: [`, 1));
      field.forEach((item, j) => {
        const marked = markItem(key, j, field.length, item);
        out.push(
          line(
            compact(item) + (j < field.length - 1 ? ',' : ''),
            2,
            marked?.mark ?? null,
            marked?.note,
          ),
        );
      });
      out.push(line(`]${comma}`, 1));
    } else {
      out.push(line(`${JSON.stringify(key)}: ${compact(field)}${comma}`, 1));
    }
  });
  out.push(line('}'));
  return out;
}
