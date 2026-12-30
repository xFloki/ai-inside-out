/**
 * Two drawings of the same tree, worked out from what each lesson builds on:
 *
 *   wide    every module is a small tree that grows to the right. The modules of a part stand
 *           side by side, in reading order, on as many shelves as they need.
 *   narrow  one row per lesson, with rails on the left like a subway line.
 */
import { ancestors, type Graph } from '@/roadmap/graph';

export interface LayoutNode {
  id: string;
  /** Lessons are drawn module by module. A project is drawn with what it builds on. */
  group: string;
  part: string;
}
export interface Place {
  col: number;
  row: number;
  lane: number;
  line: number;
}
export interface Edge {
  from: string;
  to: string;
  /** Both ends are in the same group. */
  inside: boolean;
  /** `to` hangs from `from` in the drawings. Any other link is an extra one. */
  hangs: boolean;
}
export interface GroupPlace {
  id: string;
  col: number;
  row: number;
  line: number;
}
export interface Layout {
  places: Record<string, Place>;
  /** The nodes in the order of the narrow drawing: groups in the order given, and rails order inside. */
  order: string[];
  edges: Edge[];
  groups: GroupPlace[];
  /** Where each part starts: `col` is always 0. */
  parts: GroupPlace[];
  cols: number;
  rows: number;
  lines: number;
}

/** Height of a group's title, in rows of the wide drawing and in lines of the narrow one. */
export const HEAD = 0.45;
/** The same for a part's title. */
const PART_HEAD = 0.9;
/** Columns of the wide drawing. */
const COLS = 11;

/** Drops a link when a longer path says the same: A to C goes if A to B to C is there. */
export function reduce(graph: Graph): Graph {
  const behind = Object.fromEntries(Object.keys(graph).map((id) => [id, ancestors(graph, id)]));
  return Object.fromEntries(
    Object.entries(graph).map(([id, needs]) => [
      id,
      needs.filter((need) => !needs.some((other) => other !== need && behind[other].has(need))),
    ]),
  );
}

/** Characters of a module's title that fit above one column, with air before the next title. */
const TITLE_CHARS = 11;

export function layout(
  nodes: LayoutNode[],
  full: Graph,
  width = COLS,
  titles: Record<string, string> = {},
): Layout {
  const graph = reduce(full);
  const groupOf = new Map(nodes.map((n) => [n.id, n.group]));
  const position = new Map(nodes.map((n, i) => [n.id, i]));

  // Columns count from the left edge of the group.
  const cols = new Map<string, number>();
  const colOf = (id: string): number => {
    const known = cols.get(id);
    if (known !== undefined) return known;
    const near = graph[id].filter((need) => groupOf.get(need) === groupOf.get(id));
    const col = Math.max(-1, ...near.map(colOf)) + 1;
    cols.set(id, col);
    return col;
  };
  nodes.forEach((n) => colOf(n.id));

  // Inside a group every lesson hangs from the last thing it needs there, so that in the
  // narrow drawing it comes after all of them.
  const parent = new Map<string, string>();
  const kids = new Map<string, string[]>();
  const roots = new Map<string, string[]>();
  for (const { id, group } of nodes) {
    const near = graph[id].filter((need) => groupOf.get(need) === group);
    near.sort((a, b) => colOf(b) - colOf(a) || position.get(b)! - position.get(a)!);
    if (near.length) parent.set(id, near[0]);
    const [map, key] = near.length ? [kids, near[0]] : [roots, group];
    map.set(key, [...(map.get(key) ?? []), id]);
  }
  const height = (id: string): number =>
    1 + Math.max(0, ...(kids.get(id) ?? []).map((kid) => height(kid)));
  /** The child that goes on in a straight line, if one leads further than the others. */
  const mainKid = (id: string): string | undefined => {
    const all = kids.get(id) ?? [];
    if (all.length === 1) return all[0];
    const best = [...all].sort((a, b) => height(b) - height(a))[0];
    return best && height(best) > 1 ? best : undefined;
  };

  const places: Record<string, Place> = {};
  const order: string[] = [];
  const groups: GroupPlace[] = [];
  const parts: GroupPlace[] = [];
  let line = 0;
  /** The shelf being filled: its top, the first free column, and the top of the next one. */
  let top = 0;
  let left = 0;
  let floor = 0;

  for (const group of new Set(nodes.map((n) => n.group))) {
    const part = nodes.find((n) => n.group === group)!.part;
    if (parts.at(-1)?.id !== part) {
      parts.push({ id: part, col: 0, row: floor, line });
      line += 2;
      top = floor + PART_HEAD;
      left = 0;
    }
    const taken = new Set<string>();
    const rows = new Map<string, number>();
    const settle = (id: string, from: number, row: number) => {
      const cells = (at: number) =>
        Array.from({ length: colOf(id) - from + 1 }, (_, i) => `${from + i}:${at}`);
      while (cells(row).some((cell) => taken.has(cell))) row += 1;
      cells(row).forEach((cell) => taken.add(cell));
      rows.set(id, row);
      const main = mainKid(id);
      const rest = (kids.get(id) ?? []).filter((kid) => kid !== main);
      for (const kid of main ? [main, ...rest] : rest) settle(kid, colOf(id) + 1, row);
    };
    const mine = roots.get(group) ?? [];
    // At least two columns, so that the title has room.
    const wide = Math.max(2, ...mine.map(height));
    for (const id of mine) {
      if (kids.has(id)) {
        settle(id, 0, 0);
        continue;
      }
      // A lesson with no line inside its group takes the first gap, to save height.
      let cell = 0;
      while (taken.has(`${cell % wide}:${Math.floor(cell / wide)}`)) cell += 1;
      cols.set(id, cell % wide);
      settle(id, cell % wide, Math.floor(cell / wide));
    }
    // A long title keeps free columns beside its lessons, so that it never meets the next one.
    const room = Math.max(wide, Math.ceil((titles[group]?.length ?? 0) / TITLE_CHARS));
    if (left > 0 && left + room > width) {
      top = floor;
      left = 0;
    }
    const start = left;
    left += room;
    // A little more than the row: the last name may have three lines.
    floor = Math.max(floor, top + HEAD + Math.max(...rows.values()) + 1.1);
    groups.push({ id: group, col: start, row: top, line });
    line += 1;

    const ride = (id: string, lane: number) => {
      places[id] = { col: start + colOf(id), row: top + HEAD + rows.get(id)!, lane, line };
      line += 1;
      order.push(id);
      const main = mainKid(id);
      for (const kid of kids.get(id) ?? []) if (kid !== main) ride(kid, lane + 1);
      if (main) ride(main, lane);
    };
    mine.forEach((id) => ride(id, 0));
  }

  return {
    places,
    order,
    groups,
    parts,
    edges: order.flatMap((to) =>
      graph[to].map((from) => ({
        from,
        to,
        inside: groupOf.get(from) === groupOf.get(to),
        hangs: parent.get(to) === from,
      })),
    ),
    cols: Math.max(...Object.values(places).map((place) => place.col)) + 1,
    rows: floor,
    lines: line,
  };
}
