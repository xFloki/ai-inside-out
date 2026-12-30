/** Server-side view of the roadmap: the parts joined with the lessons that exist. */
import { getCourse, type CourseLesson } from '@/lib/course';
import { href } from '@core/paths';
import { parts, START, type PlannedItem, type RoadmapPart, type Wave } from './roadmap';

export interface Stop {
  id: string;
  title: string;
  /** "ready" for a lesson with a page, otherwise the wave of the planned work. */
  state: 'ready' | Wave;
  form: PlannedItem['form'];
  text: string;
  needs: string[];
  href?: string;
  /** "Nice to know": last in its module, and not needed to finish it. */
  optional?: boolean;
}
export interface BuiltModule {
  id: string;
  title: string;
  tagline: string;
  isNew: boolean;
  stops: Stop[];
  /** Modules its first lesson builds on, so you need them to begin. */
  buildsOn: string[];
  /** Modules that only some of its later lessons build on. */
  alsoUses: string[];
}
export interface BuiltPart extends Omit<RoadmapPart, 'modules' | 'projects'> {
  modules: BuiltModule[];
  projects: Stop[];
}

function ready(lesson: CourseLesson): Stop {
  return {
    id: lesson.spec.id,
    title: lesson.spec.title,
    state: lesson.href ? 'ready' : 'now',
    form: 'lesson',
    text: lesson.entry?.data.summary ?? lesson.spec.understand,
    needs: lesson.entry?.data.prerequisites ?? [],
    href: lesson.href,
    optional: lesson.optional,
  };
}

/**
 * Puts each planned item after its lesson; several after the same one keep their order. An item
 * that is already in the course keeps the course's title and page, and only takes its place.
 */
export function placeItems(
  stops: Stop[],
  planned: PlannedItem[],
  move: { lesson: string; after: string }[] = [],
): Stop[] {
  const out = [...stops];
  const lastAfter = new Map<string, string>();
  const place = (stop: Stop, after: string | undefined) => {
    const old = out.findIndex((s) => s.id === stop.id);
    if (old >= 0) out.splice(old, 1);
    const anchor = after && (lastAfter.get(after) ?? after);
    const at = out.findIndex((s) => s.id === anchor);
    if (anchor && anchor !== START && at < 0) {
      throw new Error(
        `roadmap.ts: "${stop.id}" goes after "${after}", which is not in its module.`,
      );
    }
    out.splice(anchor ? at + 1 : out.length, 0, stop);
    if (after) lastAfter.set(after, stop.id);
  };
  for (const { lesson, after } of move) {
    const stop = out.find((s) => s.id === lesson);
    if (!stop) throw new Error(`roadmap.ts: cannot move "${lesson}", it is not in its module.`);
    place(stop, after);
  }
  for (const item of planned) {
    const known = out.find((s) => s.id === item.id);
    const { page, wave, why, ...rest } = item;
    const stop: Stop = { ...rest, text: why, state: page ? 'ready' : wave };
    place(known ?? (page ? { ...stop, href: href(page) } : stop), item.after);
  }
  // Work that is planned for the end of the module still comes before its optional lessons.
  return [...out.filter((stop) => !stop.optional), ...out.filter((stop) => stop.optional)];
}

export async function getRoadmap(): Promise<BuiltPart[]> {
  const course = await getCourse();
  const modules = new Map(course.map((m) => [m.spec.id, m]));
  const lessons = new Map(course.flatMap((m) => m.lessons).map((l) => [l.spec.id, l]));
  const placed = new Map<string, string>();

  const built = parts.map((part) => ({
    ...part,
    modules: part.modules.map((spec) => {
      const existing = modules.get(spec.id);
      const title = existing?.spec.title ?? spec.title;
      if (!title) throw new Error(`roadmap.ts: module "${spec.id}" is unknown and has no title.`);
      const stops = placeItems((existing?.lessons ?? []).map(ready), spec.planned ?? [], spec.move);
      stops.forEach((stop) => placed.set(stop.id, title));
      return {
        id: spec.id,
        title,
        tagline: existing?.spec.tagline ?? spec.tagline ?? '',
        isNew: !existing,
        stops,
        buildsOn: [] as string[],
        alsoUses: [] as string[],
      };
    }),
    projects: part.projects.map((id) => {
      const lesson = lessons.get(id);
      if (!lesson) throw new Error(`roadmap.ts: there is no project "${id}".`);
      placed.set(id, 'Projects');
      return ready(lesson);
    }),
  }));

  for (const id of lessons.keys()) {
    if (!placed.has(id)) throw new Error(`roadmap.ts: lesson "${id}" is in no part.`);
  }
  for (const part of built) {
    for (const mod of part.modules) {
      const modulesOf = (list: Stop[]) => {
        const names = list.flatMap((stop) =>
          stop.needs.map((need) => {
            const name = placed.get(need);
            if (!name) throw new Error(`roadmap.ts: "${stop.id}" builds on unknown "${need}".`);
            return name;
          }),
        );
        return [...new Set(names)].filter((name) => name !== mod.title);
      };
      modulesOf(mod.stops); // Checks the needs of planned work too.
      // Lessons that exist decide, because planned ones may change. A new module has no others.
      const main = mod.stops.filter((stop) => !stop.optional);
      const ready = main.filter((stop) => stop.state === 'ready');
      const lessons = ready.length > 0 ? ready : main;
      mod.buildsOn = modulesOf(lessons.slice(0, 1));
      mod.alsoUses = modulesOf(lessons).filter((name) => !mod.buildsOn.includes(name));
    }
  }
  return built;
}
