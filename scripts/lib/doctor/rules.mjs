// Every rule of the lesson doctor, and the limits that its texts quote.

export const WORDS_MIN = 900;
export const WORDS_MAX = 1800;
/** <Optional> sections are counted apart from the page. */
export const OPTIONAL_MAX = 2;
export const OPTIONAL_WORDS_MAX = 300;

export const RULES = {
  curriculum:
    'curriculum.json, the only copy of the course map, is complete: unique ids, texts, order, star 0 to 2',
  'unknown-lesson': 'every lesson folder and page is a lesson id from curriculum.json',
  'python-structure': 'a lesson folder has __init__.py, README.md and at least one test_*.py',
  'java-structure':
    'a Java lesson is a Maven module with pom.xml, README.md, code and a *Test.java, and no target/',
  'python-names': 'no file or folder shadows a standard-library module',
  'python-imports': 'a lesson imports only itself, lessons.common and third-party packages',
  'export-data': 'data on disk comes from an export.py, and an export.py has data on disk',
  'data-format': 'data files were written by lessons.common.export',
  'data-budget': 'at most 5 MB per data file and 15 MB per lesson',
  'media-budget': 'GIFs under 4 MB, other media under 8 MB, 24 MB per lesson',
  readme: 'the lesson README has a title, a link to the page and a "Run it" section',
  'star-media': 'a finished star lesson has captured media and its README embeds the GIF',
  frontmatter: 'the page frontmatter has exactly the agreed fields with valid values',
  sections: 'the page has the anatomy headings, in order',
  'has-piece': 'the page has at least one interactive piece',
  'hands-on': 'a finished page has a hands-on exercise and questions for the module test',
  'code-from-repo': 'every CodeFromRepo points at an existing file and region',
  'word-count': `a finished page has ${WORDS_MIN} to ${WORDS_MAX} words of prose`,
  optional: `at most ${OPTIONAL_MAX} <Optional> sections a page, of ${OPTIONAL_WORDS_MAX} words each`,
  'lesson-links': 'lesson ids mentioned on a page exist, and links go to pages that are built',
  'page-python': 'a finished page has its Python folder, tests and README',
  'raw-color': 'lesson components use design tokens, never raw color values',
  'unknown-token': 'every var(--token) used by a lesson exists in the design tokens',
  'base-path': 'links, assets and fetches go through the base-path helpers',
  'cross-imports': 'lesson web code imports only itself, its module _shared, the kit and lib/core',
  'svelte-runes': 'Svelte components use runes, not Svelte 4 syntax',
  'remote-url': 'lesson code loads nothing from other hosts at runtime',
  'wall-clock': 'scenes are a function of time or step, not of timers',
  'scaffold-todo': 'no TODO(scaffold) placeholders are left in a finished lesson',
  spelling: 'prose uses American spelling, like the code and the papers (tokenization, color)',
  voice: 'prose avoids hype words, exclamation marks and emoji (docs/WRITING.md)',
  ownership: 'the branch only changed files its block owns',
};
