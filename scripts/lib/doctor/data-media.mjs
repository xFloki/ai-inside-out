// Rules for what a lesson publishes: exported data and captured media.

import { statSync } from 'node:fs';
import { exporterOf, isJava } from './java.mjs';
import { abs, exists, read, walk } from './repo.mjs';
import { error, warn } from './report.mjs';

const MB = 1024 * 1024;
const MAX_DATA_FILE = 5 * MB;
const MAX_DATA_LESSON = 15 * MB;
const MAX_GIF = 4 * MB;
const MAX_MEDIA_FILE = 8 * MB;
const MAX_MEDIA_LESSON = 24 * MB;

export function checkData(id) {
  const dir = `web/public/data/${id}`;
  const files = walk(dir);
  if (files.length === 0) return;
  if (!exporterOf(id)) {
    error(
      'export-data',
      id,
      dir,
      null,
      `There is data for this lesson but no ${isJava(id) ? 'Export class' : 'export.py'} that produces it.`,
      isJava(id)
        ? `Every data file is written by an Export class under lessons/${id}/src/main/java through aiinsideout.common.DataExport, so it can be regenerated. Never add data by hand.`
        : `Every data file is written by lessons/${id}/export.py through lessons.common.export, so it can be regenerated. Never add data by hand.`,
    );
  }
  let total = 0;
  for (const file of files) {
    const size = statSync(abs(file)).size;
    total += size;
    if (size > MAX_DATA_FILE)
      error(
        'data-budget',
        id,
        file,
        null,
        `${(size / MB).toFixed(1)} MB; the limit is 5 MB per file.`,
        'Export less: fewer steps or checkpoints, fewer digits, a smaller model, int8 weights, or split into files loaded on demand. Do not raise the budget.',
      );
    if (file.endsWith('.json')) {
      let document = null;
      try {
        document = JSON.parse(read(file));
      } catch {
        error(
          'data-format',
          id,
          file,
          null,
          'This file is not valid JSON.',
          'Regenerate it with the export script.',
        );
        continue;
      }
      const format = document?.meta?.format;
      if (format !== 'aio-data/1' && format !== 'aio-tensors/1') {
        warn(
          'data-format',
          id,
          file,
          null,
          'This JSON was not written by lessons.common.export (no meta.format).',
          'Write it with write_json() or write_tensors() so it carries its provenance. Third-party files (a tokenizer.json, a model config) are fine as they are.',
        );
      } else if (document.meta.lesson !== id) {
        error(
          'data-format',
          id,
          file,
          null,
          `meta.lesson is "${document.meta.lesson}" but the file lives in ${id}.`,
          "Pass this lesson's id to write_json()/write_tensors(); a lesson never writes into another lesson's folder.",
        );
      }
      if (format === 'aio-tensors/1') {
        const bin = `${dir}/${document.file}`;
        if (!exists(bin))
          error(
            'data-format',
            id,
            file,
            null,
            `The manifest points at ${document.file}, which does not exist.`,
            'Run the export script again and commit both files.',
          );
        else if (statSync(abs(bin)).size !== document.byteLength)
          error(
            'data-format',
            id,
            file,
            null,
            `${document.file} is ${statSync(abs(bin)).size} bytes but the manifest says ${document.byteLength}.`,
            'The .bin and its manifest are out of sync. Run the export script again and commit both.',
          );
      }
    }
  }
  if (total > MAX_DATA_LESSON)
    error(
      'data-budget',
      id,
      dir,
      null,
      `${(total / MB).toFixed(1)} MB in total; the limit is 15 MB per lesson.`,
      'Delete files the page no longer loads, or export less. Do not raise the budget.',
    );
}

export function checkMedia(id) {
  const dir = `web/public/media/${id}`;
  let total = 0;
  for (const file of walk(dir)) {
    const size = statSync(abs(file)).size;
    total += size;
    if (file.endsWith('.gif') && size > MAX_GIF)
      error(
        'media-budget',
        id,
        file,
        null,
        `${(size / MB).toFixed(1)} MB; a GIF must stay under 4 MB.`,
        'Capture at most 8 seconds at 12 fps and 720 px wide (the defaults of `pnpm capture`), or shorten the scene.',
      );
    else if (size > MAX_MEDIA_FILE)
      error(
        'media-budget',
        id,
        file,
        null,
        `${(size / MB).toFixed(1)} MB; the limit is 8 MB per media file.`,
        'Shorten the capture or lower its bitrate.',
      );
  }
  if (total > MAX_MEDIA_LESSON)
    error(
      'media-budget',
      id,
      dir,
      null,
      `${(total / MB).toFixed(1)} MB of media; the limit is 24 MB per lesson.`,
      'Keep one GIF, one MP4 and one poster per star piece.',
    );
}
