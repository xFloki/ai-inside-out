/**
 * The roadmap: the course in four parts, with what is being built and what may come next.
 *
 * Lessons, their order inside a module and what each one builds on come from the course itself
 * (curriculum.ts and the `prerequisites` of each page). This file adds only the four parts, the
 * order of the modules in them, and the work that is not in the course yet.
 *
 * When a new lesson joins the course, its entry here is matched by `id` and shows as a normal
 * lesson, with the title and page of the course. The entry keeps only its place (`after`).
 */

export type Wave = 'now' | 'next' | 'later';

export interface PlannedItem {
  /** The lesson id once it is known, or a short name of our own. */
  id: string;
  title: string;
  wave: Wave;
  /** A lesson of its own, or something added to a page that exists. */
  form: 'lesson' | 'section' | 'exercise' | 'page' | 'guided lab';
  why: string;
  /** Lesson ids it builds on. */
  needs: string[];
  /** Where it goes: after this lesson, first (START), or at the end of the module without it. */
  after?: string;
}

export const START = 'start';

export interface RoadmapModule {
  /** A module of the course, or the id of a new one. */
  id: string;
  /** Only for a module that is not in the course yet. */
  title?: string;
  tagline?: string;
  planned?: PlannedItem[];
  /** Lessons better read in another place than their number says. */
  move?: { lesson: string; after: string }[];
}

export interface RoadmapPart {
  id: string;
  title: string;
  /** What you can do at the end of the part. */
  goal: string;
  /** What to have done before, in words. */
  before: string;
  modules: RoadmapModule[];
  /** Capstones that fit at the end of this part. They live in the module "Capstones". */
  projects: string[];
}

export const WAVES: Record<Wave, { label: string; text: string }> = {
  now: { label: 'In progress', text: 'Being made or tested now, not open yet.' },
  next: { label: 'Next', text: 'Planned after that. It may change.' },
  later: { label: 'Later', text: 'An idea: more advanced, or still moving fast.' },
};

const L = {
  regression: 'm01_learning_from_data/l01_linear_regression',
  classification: 'm01_learning_from_data/l02_classification',
  generalization: 'm01_learning_from_data/l03_generalization',
  practice: 'm02_neural_networks/l04_training_in_practice',
  sentences: 'm03_text_to_numbers/l03_sentence_embeddings',
  variants: 'm04_transformer/l07_modern_variants',
  pretraining: 'm05_llms/l01_pretraining',
  lora: 'm05_llms/l03_fine_tuning_lora',
  feedback: 'm05_llms/l04_learning_from_feedback',
  reasoning: 'm05_llms/l05_reasoning',
  inference: 'm05_llms/l06_efficient_inference',
  evaluation: 'm05_llms/l07_evaluation',
  interpretability: 'm05_llms/l08_interpretability',
  prompting: 'm06_working_with_llms/l01_prompting',
  context: 'm06_working_with_llms/l03_context_engineering',
  tools: 'm06_working_with_llms/l04_tool_use',
  rag: 'm07_rag/l01_rag_from_scratch',
  vectors: 'm07_rag/l03_vector_search',
  mcp: 'm08_agents/l02_mcp',
  harness: 'm08_agents/l09_harness_and_loops',
  audio: 'm09_generative_media/l06_audio',
  policy: 'm10_reinforcement_learning/l02_policy_gradients',
  search: 'm10_reinforcement_learning/l03_search_and_self_play',
  frontier: 'm11_beyond_transformers/l03_frontier_tour',
  security: 'm12_production_and_responsibility/l03_security',
  limits: 'm12_production_and_responsibility/l04_limits_and_safety',
  java: 'm14_java_ai/l01_calling_models',
} as const;

export const parts: RoadmapPart[] = [
  {
    id: 'foundations',
    title: 'Foundations',
    goal: 'You can say how a program learns from examples, and tell a good result from a lucky one.',
    before: 'School math and a little Python.',
    modules: [
      {
        id: 'm00_start_here',
        planned: [
          {
            id: 'python-for-java',
            title: 'The Python of this course, for Java programmers',
            wave: 'now',
            form: 'page',
            why: 'Every module but one shows its code in Python, and no page gathers its shortcuts in one place.',
            needs: [],
          },
        ],
      },
      {
        id: 'm01_learning_from_data',
        planned: [
          {
            id: 'lab-line-fit',
            title: 'Program gradient descent',
            wave: 'now',
            form: 'guided lab',
            why: 'Write it in five steps in the browser, and watch your own code draw the line.',
            needs: [L.regression],
            after: L.regression,
          },
          {
            id: 'lab-bank-statement',
            title: 'Teach your bank statement to sort itself',
            wave: 'now',
            form: 'guided lab',
            why: 'Five short functions that learn from a few answers and ask only about what they do not know.',
            needs: [L.classification],
            after: L.classification,
          },
          {
            id: 'm01_learning_from_data/l05_judging_a_detector',
            title: 'Judging a detector',
            wave: 'now',
            form: 'lesson',
            why: 'When 5% of cases are bad, always saying “all fine” is right 95% of the time. False alarms, missed cases, and where to put the limit.',
            needs: [L.classification, L.generalization],
            after: L.generalization,
          },
          {
            id: 'a-real-table',
            title: 'Preparing a real table',
            wave: 'next',
            form: 'lesson',
            why: 'Gaps, categories, dates and repeated customers: where results that look good and are not come from.',
            needs: [L.generalization],
          },
        ],
      },
      {
        id: 'm02_neural_networks',
        planned: [
          {
            id: 'failing-runs',
            title: 'Training runs that fail',
            wave: 'next',
            form: 'section',
            why: 'Recognize a bad curve, know what to change, and when to stop.',
            needs: [L.practice],
            after: L.practice,
          },
        ],
      },
    ],
    projects: [],
  },
  {
    id: 'inside',
    title: 'Inside a language model',
    goal: 'You can follow a prompt through a GPT to the next word, and explain how it was trained to do that.',
    before: 'From Foundations: the math, linear regression and classification.',
    modules: [
      {
        id: 'm03_text_to_numbers',
        planned: [
          {
            id: 'few-labels',
            title: 'Sorting text with a few labels',
            wave: 'next',
            form: 'exercise',
            why: 'Often the cheapest thing to try before you call a large model.',
            needs: [L.classification, L.sentences],
            after: L.sentences,
          },
        ],
      },
      {
        id: 'm04_transformer',
        planned: [
          {
            id: 'sparse-attention',
            title: 'Sparse attention and today’s parts',
            wave: 'next',
            form: 'section',
            why: 'How some models read very long texts by paying full attention to only part of them.',
            needs: [L.variants],
            after: L.variants,
          },
        ],
      },
      {
        id: 'm05_llms',
        planned: [
          {
            id: 'm05_llms/l09_scaling',
            title: 'Scaling up',
            wave: 'now',
            form: 'lesson',
            why: 'Why models get better with more data and computing power, and how far you can predict it.',
            needs: [L.pretraining],
            after: L.pretraining,
          },
          {
            id: 'speculative-decoding',
            title: 'Faster, with the same answer',
            wave: 'later',
            form: 'lesson',
            why: 'A cheap helper guesses the next words and the large model checks them.',
            needs: [L.inference],
            after: L.inference,
          },
          {
            id: 'i-dont-know',
            title: 'When to answer “I don’t know”',
            wave: 'later',
            form: 'lesson',
            why: 'Someone has to decide which answers go to a person first.',
            needs: [L.evaluation],
            after: L.evaluation,
          },
          {
            id: 'steering',
            title: 'Pushing a model from the inside',
            wave: 'later',
            form: 'exercise',
            why: 'From looking at what a model represents to changing it.',
            needs: [L.interpretability],
            after: L.interpretability,
          },
        ],
      },
    ],
    projects: ['m13_capstones/c03_train_your_own_llm', 'm13_capstones/c04_semantic_image_search'],
  },
  {
    id: 'build',
    title: 'Building with models',
    goal: 'You can build a tool on top of a model, give it documents and actions, and check that it works.',
    before:
      'You can start here. RAG needs the math and sentence embeddings, and a few later lessons look inside the model.',
    modules: [
      // Context engineering counts the tokens of tool results, so tool use comes first.
      { id: 'm06_working_with_llms', move: [{ lesson: L.context, after: L.tools }] },
      {
        id: 'm07_rag',
        planned: [
          {
            id: 'm07_rag/l07_text_from_files',
            title: 'Text from files',
            wave: 'now',
            form: 'lesson',
            why: 'Real documents are PDFs and tables, rarely clean text, and when this step fails, nothing warns you.',
            needs: [L.rag],
            after: L.rag,
          },
          {
            id: 'filters',
            title: 'Permissions and filters in search',
            wave: 'next',
            form: 'exercise',
            why: 'Filter after the search and you can end up with no results and no error.',
            needs: [L.vectors],
            after: L.vectors,
          },
        ],
      },
      {
        id: 'm08_agents',
        planned: [
          {
            id: 'many-tools',
            title: 'Many tools at once',
            wave: 'next',
            form: 'lesson',
            why: 'Several MCP servers fill the context. Search for the right tool, or let the model write code that calls them.',
            needs: [L.tools, L.mcp],
            after: L.mcp,
          },
        ],
      },
      {
        id: 'm15_ai_engineering',
        title: 'AI engineering day to day',
        tagline: 'The decisions you make every week when a model is part of your product.',
        planned: [
          {
            id: 'm15_ai_engineering/l01_choosing_a_model',
            title: 'Choosing a model',
            wave: 'now',
            form: 'lesson',
            why: 'Quality, cost, speed, license, and what to do when the model is retired.',
            needs: [L.prompting, L.evaluation],
          },
          {
            id: 'm15_ai_engineering/l02_prompt_rag_or_fine_tune',
            title: 'Prompt, RAG or fine-tune',
            wave: 'now',
            form: 'lesson',
            why: 'The course explains the three techniques, but not when to use each one.',
            needs: [L.prompting, L.rag, L.lora],
          },
          {
            id: 'm15_ai_engineering/l03_changing_without_breaking',
            title: 'Changing without breaking',
            wave: 'now',
            form: 'lesson',
            why: 'Read the failures, name them, turn them into tests, and stop a bad change before it ships.',
            needs: [L.prompting, L.evaluation],
          },
          {
            id: 'asking-a-database',
            title: 'Asking a SQL database',
            wave: 'next',
            form: 'lesson',
            why: 'A model can write a valid query and still give you a false number.',
            needs: [L.tools],
          },
        ],
      },
      {
        id: 'm12_production_and_responsibility',
        planned: [
          {
            id: 'memorized-data',
            title: 'What a model memorizes and can give away',
            wave: 'later',
            form: 'section',
            why: 'It matters if you fine-tune on emails or customer data.',
            needs: [L.security],
            after: L.security,
          },
          {
            id: 'trusting-thoughts',
            title: 'Can you trust what it says it thinks?',
            wave: 'later',
            form: 'lesson',
            why: 'In a 2026 study, six open models reacted differently inside to a test and to real use, and rarely said so.',
            needs: [L.reasoning, L.limits],
          },
        ],
      },
      {
        id: 'm14_java_ai',
        planned: [
          {
            id: 'robust-calls',
            title: 'Calls that fail',
            wave: 'next',
            form: 'section',
            why: 'It already teaches retries. Deadlines, parallel calls and batches are missing.',
            needs: [L.java],
            after: L.java,
          },
        ],
      },
    ],
    projects: [
      'm13_capstones/c01_chat_with_your_documents',
      'm13_capstones/c02_research_agent',
      'm13_capstones/c05_secret_word',
    ],
  },
  {
    id: 'beyond',
    title: 'Other ways to learn and create',
    goal: 'You can explain how machines make images and sound, learn by trial and error, and what may come after the transformer.',
    before:
      'Neural networks, from Foundations. Vision, audio and the last module also need the transformer.',
    modules: [
      {
        id: 'm09_generative_media',
        planned: [
          {
            id: 'live-voice',
            title: 'Voice that listens while it talks',
            wave: 'later',
            form: 'section',
            why: 'Google, OpenAI and NVIDIA all released models like this in 2026.',
            needs: [L.audio],
            after: L.audio,
          },
        ],
      },
      {
        id: 'm10_reinforcement_learning',
        planned: [
          {
            id: 'lab-ghost-driver',
            title: 'Teach a ghost to drive like you',
            wave: 'now',
            form: 'guided lab',
            why: 'Drive one lap, and your code trains a car that copies you. Then it meets something you never showed it.',
            needs: [L.classification],
            after: START,
          },
          {
            id: 'm10_reinforcement_learning/l04_write_a_reward',
            title: 'Write a reward',
            wave: 'now',
            form: 'lesson',
            why: 'Pay a small language model with one line of Python and watch it find the loophole.',
            needs: [L.policy, L.feedback],
            after: L.search,
          },
        ],
      },
      {
        id: 'm11_beyond_transformers',
        planned: [
          {
            id: 'looped-layers',
            title: 'Models that repeat their layers to think longer',
            wave: 'later',
            form: 'section',
            why: 'New this winter. Labs report gains; when others repeated the test on a community version, the gain could have been chance (December 2026).',
            needs: [L.reasoning, L.frontier],
            after: L.frontier,
          },
        ],
      },
    ],
    projects: [],
  },
];
