/** Server-side view of the tree: the lessons that have a page, grouped as the roadmap orders them. */
import { getRoadmap, type Stop } from '@/roadmap/build';
import type { Graph } from '@/roadmap/graph';
import { layout, type Edge, type Layout } from './layout';

export interface TreeGroup {
  id: string;
  /** Id of the part of the roadmap it belongs to. */
  part: string;
  title: string;
  stops: Stop[];
}
export interface Tree extends Layout {
  stops: Record<string, Stop>;
  titled: (TreeGroup & { col: number; row: number; line: number })[];
  /** Titles of the parts by id. */
  partTitles: Record<string, string>;
  projects: Set<string>;
}

export async function getTree(): Promise<Tree> {
  const parts = await getRoadmap();
  const ready = (stops: Stop[]) => stops.filter((stop) => stop.state === 'ready');
  const groups: TreeGroup[] = parts
    .flatMap((part) =>
      part.modules.map((mod) => ({
        id: mod.id,
        part: part.id,
        title: mod.title,
        stops: ready(mod.stops),
      })),
    )
    .filter((group) => group.stops.length > 0);
  const projects = ready(parts.flatMap((part) => part.projects));
  // A project joins the last module it builds on. One project can build on another.
  const waiting = [...projects];
  for (let tries = waiting.length ** 2; waiting.length && tries > 0; tries--) {
    const project = waiting.shift()!;
    const homes = project.needs.map((need) =>
      groups.findIndex((group) => group.stops.some((stop) => stop.id === need)),
    );
    if (homes.includes(-1)) waiting.push(project);
    else groups[Math.max(0, ...homes)].stops.push(project);
  }
  if (waiting.length) throw new Error(`tree: "${waiting[0].id}" builds on no lesson with a page.`);

  const all = groups.flatMap((group) => group.stops);
  const stops = Object.fromEntries(all.map((stop) => [stop.id, stop]));
  const graph: Graph = Object.fromEntries(
    all.map((stop) => [stop.id, stop.needs.filter((need) => stops[need])]),
  );
  const drawn = layout(
    groups.flatMap((group) =>
      group.stops.map((stop) => ({ id: stop.id, group: group.id, part: group.part })),
    ),
    graph,
  );
  return {
    ...drawn,
    stops,
    projects: new Set(projects.map((project) => project.id)),
    partTitles: Object.fromEntries(parts.map((part) => [part.id, part.title])),
    titled: drawn.groups.map((place) => {
      const group = groups.find((g) => g.id === place.id)!;
      const mine = new Set(group.stops.map((stop) => stop.id));
      return {
        ...place,
        ...group,
        stops: drawn.order.filter((id) => mine.has(id)).map((id) => stops[id]),
      };
    }),
  };
}

/** Units of the wide drawing's viewBox for one column and one row. */
export const UNIT = 100;
/** Where the lamp sits inside its row. */
export const LAMP_Y = 0.3;
/** Pixels of the narrow drawing. */
export const LANE = 28;
export const LINE = 48;

export function widePath(edge: Edge, { places }: Layout): string {
  const from = places[edge.from];
  const to = places[edge.to];
  const x1 = (from.col + 0.5) * UNIT;
  const y1 = (from.row + LAMP_Y) * UNIT;
  const x2 = (to.col + 0.5) * UNIT;
  const y2 = (to.row + LAMP_Y) * UNIT;
  if (!edge.inside) {
    // Between modules: a loose curve that leaves to the right and arrives from the left.
    const pull = Math.max(UNIT, Math.abs(x2 - x1) / 2);
    if (y1 === y2) {
      // Over the lamps in between, which have nothing to do with it.
      const over = y1 - 0.5 * UNIT;
      return `M${x1} ${y1}C${x1 + UNIT} ${over} ${x2 - UNIT} ${over} ${x2} ${y2}`;
    }
    return `M${x1} ${y1}C${x1 + pull} ${y1} ${x2 - pull} ${y2} ${x2} ${y2}`;
  }
  if (y1 === y2) return `M${x1} ${y1}H${x2}`;
  const turn = y2 > y1 ? 14 : -14;
  // Siblings share a trunk just after their parent, then run along their own row.
  const trunk = (from.col + 1) * UNIT;
  return `M${x1} ${y1}H${trunk - 14}Q${trunk} ${y1} ${trunk} ${y1 + turn}V${y2 - turn}Q${trunk} ${y2} ${trunk + 14} ${y2}H${x2}`;
}

export function narrowPath(edge: Edge, { places }: Layout): string {
  const from = places[edge.from];
  const to = places[edge.to];
  const x1 = (from.lane + 0.5) * LANE;
  const y1 = (from.line + 0.5) * LINE;
  const x2 = (to.lane + 0.5) * LANE;
  const y2 = (to.line + 0.5) * LINE;
  if (x1 === x2) return `M${x1} ${y1}V${y2}`;
  const turn = x2 > x1 ? 12 : -12;
  return `M${x1} ${y1}V${y2 - 12}Q${x1} ${y2} ${x1 + turn} ${y2}H${x2}`;
}
