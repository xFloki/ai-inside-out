/**
 * Base-path-safe URL helpers. Every internal link, asset URL and data fetch
 * goes through these, so the site works at "/", at "/ai-inside-out" and
 * anywhere else. The lesson doctor rejects hard-coded absolute paths.
 */

const RAW_BASE: string = import.meta.env?.BASE_URL ?? '/';

/** Base path without a trailing slash ("" at the root). */
export const BASE = RAW_BASE.replace(/\/+$/, '');

export const REPO_URL = 'https://github.com/xFloki/ai-inside-out';

/** Internal page link: href('/glossary/') -> '/ai-inside-out/glossary/'. */
export function href(path = '/'): string {
  if (/^(?:[a-z]+:)?\/\//i.test(path) || path.startsWith('#') || path.startsWith('mailto:')) {
    return path;
  }
  const [rest, hash = ''] = path.split('#');
  let p = rest.startsWith('/') ? rest : `/${rest}`;
  // Pages always end in a slash; files (with an extension) never do.
  if (!p.endsWith('/') && !/\.[a-z0-9]+$/i.test(p)) p += '/';
  return `${BASE}${p}${hash ? `#${hash}` : ''}`;
}

/** URL of a file in web/public: asset('/media/x/y.gif'). */
export function asset(path: string): string {
  const p = path.startsWith('/') ? path : `/${path}`;
  return `${BASE}${p}`;
}

/** "m04_transformer/l05_build_a_gpt" -> "/transformer/build-a-gpt/" (before the base path). */
export function lessonPath(lessonId: string): string {
  const [mod, lesson] = lessonId.split('/');
  return `/${slugPart(mod)}/${slugPart(lesson)}/`;
}

/** "m04_transformer" -> "/transformer/". */
export function modulePath(moduleId: string): string {
  return `/${slugPart(moduleId)}/`;
}

/** Drops the ordering prefix ("m04_", "l05_", "c01_") and turns "_" into "-". */
export function slugPart(part: string): string {
  return part.replace(/^[a-z]\d+_/, '').replaceAll('_', '-');
}

export function lessonHref(lessonId: string): string {
  return href(lessonPath(lessonId));
}

export function moduleHref(moduleId: string): string {
  return href(modulePath(moduleId));
}

/** URL of an exported data file: dataUrl('m01_x/l01_y', 'fit.json'). */
export function dataUrl(lessonId: string, file: string): string {
  return asset(`/data/${lessonId}/${file}`);
}

/** URL of captured media: mediaUrl('m01_x/l01_y', 'gradient-descent.gif'). */
export function mediaUrl(lessonId: string, file: string): string {
  return asset(`/media/${lessonId}/${file}`);
}

/** Link to a file or folder of the repository on GitHub. */
export function repoUrl(path = ''): string {
  if (!path) return REPO_URL;
  const kind = /\.[a-z0-9]+$/i.test(path) ? 'blob' : 'tree';
  return `${REPO_URL}/${kind}/main/${path.replace(/^\/+/, '')}`;
}
