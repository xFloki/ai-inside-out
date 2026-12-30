/** Server-side view of the routes: each stop joined with its lesson, page and time. */
import { getCourse, type CourseLesson } from '@/lib/course';
import { href } from '@core/paths';
import { mainStops, routes, type RoutePart, type RouteSpec, type RouteStop } from './routes';
import { addTimes, lessonTime, type LessonTime } from './time';

export interface BuiltStop extends RouteStop {
  title: string;
  href?: string;
  time: LessonTime;
  /** 1, 2, 3 … over the whole route. Optional stops have none. */
  number?: number;
}
export interface BuiltRoute {
  spec: RouteSpec;
  href: string;
  parts: (Omit<RoutePart, 'stops'> & { stops: BuiltStop[] })[];
  /** The stops that count, in order. */
  stops: BuiltStop[];
  time: LessonTime;
  next: { title: string; href?: string; why: string }[];
}

export function routeHref(id: string): string {
  return href(`/routes/${id}/`);
}

export async function getRoutes(): Promise<BuiltRoute[]> {
  const lessons = new Map((await getCourse()).flatMap((m) => m.lessons).map((l) => [l.spec.id, l]));
  const find = (id: string): CourseLesson => {
    const lesson = lessons.get(id);
    if (!lesson) throw new Error(`web/src/routes/routes.ts: there is no lesson "${id}".`);
    return lesson;
  };
  return routes.map((spec) => {
    const numbers = new Map(mainStops(spec).map((stop, i) => [stop, i + 1]));
    const parts = spec.parts.map((part) => ({
      ...part,
      stops: part.stops.map((stop): BuiltStop => {
        const lesson = find(stop.lesson);
        return {
          ...stop,
          title: lesson.spec.title,
          href: lesson.href,
          time: lessonTime(lesson.entry?.body),
          number: numbers.get(stop),
        };
      }),
    }));
    const stops = parts.filter((part) => !part.optional).flatMap((part) => part.stops);
    return {
      spec,
      href: routeHref(spec.id),
      parts,
      stops,
      time: addTimes(stops.map((stop) => stop.time)),
      next: spec.next.map(({ lesson, why }) => ({
        title: find(lesson).spec.title,
        href: find(lesson).href,
        why,
      })),
    };
  });
}

/** The whole course, without the optional lessons. */
export async function getCourseTime(): Promise<LessonTime> {
  const lessons = (await getCourse())
    .flatMap((m) => m.lessons)
    .filter((l) => l.href && !l.optional);
  return addTimes(lessons.map((l) => lessonTime(l.entry?.body)));
}
