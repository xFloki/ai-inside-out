/**
 * The captured film of a lesson's star piece, found on disk at build time.
 * `pnpm capture` writes `<pieceId>.png`, `.mp4` and `.gif` to
 * web/public/media/<lessonId>/. Used by pages only, never by islands.
 */
import { existsSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { mediaUrl } from '@core/paths';

export interface Film {
  /** URL of the still. */
  poster: string;
  /** URL of the MP4, when there is one. */
  src?: string;
}

const root = ['public/media', 'web/public/media']
  .map((dir) => path.resolve(process.cwd(), dir))
  .find((dir) => existsSync(dir));

/** The first captured piece of a lesson, or undefined when nothing was filmed. */
export function findFilm(lessonId: string): Film | undefined {
  const dir = root && path.join(root, lessonId);
  if (!dir || !existsSync(dir)) return undefined;
  const files = readdirSync(dir).sort();
  const poster = files.find((file) => file.endsWith('.png'));
  if (!poster) return undefined;
  const film = poster.replace(/\.png$/, '.mp4');
  return {
    poster: mediaUrl(lessonId, poster),
    src: files.includes(film) ? mediaUrl(lessonId, film) : undefined,
  };
}
