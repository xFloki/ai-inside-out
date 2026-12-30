/**
 * Learning routes: a short way through the course for one goal. A route only points at
 * lessons; it adds the order, the reason for each stop and what the learner can do after it.
 * Stops are lesson ids, checked at build time by `getRoutes` and in routes.test.ts.
 */

export interface RouteStop {
  lesson: string;
  /** What you can do after this stop: completes "Now you can …". */
  after: string;
  /** For optional stops: when to skip it. */
  skip?: string;
}

export interface RoutePart {
  title: string;
  /** Optional parts do not count as stops and are left out of the route's time. */
  optional?: boolean;
  note?: string;
  stops: RouteStop[];
}

export interface RouteSpec {
  /** Also the address: /routes/<id>/. */
  id: string;
  title: string;
  /** The question the route answers. */
  question: string;
  summary: string;
  /** What you can do at the end. */
  outcome: string;
  /** What to know and to have before you start. */
  need: string;
  parts: RoutePart[];
  /** Where to go afterwards. */
  next: { lesson: string; why: string }[];
}

export const routes: RouteSpec[] = [
  {
    id: 'open-a-gpt',
    title: 'Open a GPT',
    question: 'What happens between your prompt and the next word?',
    summary:
      'See what a language model does with text, from raw characters to the next word, and open every part on the way.',
    outcome:
      'You can explain every step a GPT takes to choose a word, find each step in the code, and say which knobs change what it writes.',
    need: 'School math, or the warm-up below, and enough Python to read it. Every piece runs in the browser, so there is nothing to install until you want to run the code yourself.',
    parts: [
      {
        title: 'Warm up',
        optional: true,
        note: 'Read the line under each lesson. If it already makes sense to you, skip the lesson.',
        stops: [
          {
            lesson: 'm00_start_here/l02_math_you_need',
            after: 'read a dot product, a slope and a list of probabilities',
            skip: 'you can say what a dot product, a slope and a probability tell you',
          },
          {
            lesson: 'm00_start_here/l04_math_in_depth',
            after:
              'multiply two matrices, and follow a derivative and a softmax with their formulas',
            skip: 'you can do all three, or you prefer to come back when a formula puzzles you',
          },
          {
            lesson: 'm00_start_here/l03_python_for_java',
            after: 'read the NumPy and PyTorch code of this route, coming from Java',
            skip: 'you already read NumPy and PyTorch, or you leave the code for later',
          },
          {
            lesson: 'm01_learning_from_data/l01_linear_regression',
            after: 'explain how a program learns by reducing an error',
            skip: 'loss, gradient descent and learning rate are familiar words',
          },
          {
            lesson: 'm01_learning_from_data/l02_classification',
            after: 'turn scores into probabilities and measure how wrong they are',
            skip: 'you know what cross-entropy punishes',
          },
        ],
      },
      {
        title: 'Turn text into numbers',
        stops: [
          {
            lesson: 'm03_text_to_numbers/l01_tokenization',
            after:
              'predict how a model will cut up a sentence, and say why counting letters is hard for it',
          },
          {
            lesson: 'm03_text_to_numbers/l02_word_embeddings',
            after: 'read meaning as distance and direction between lists of numbers',
          },
        ],
      },
      {
        title: 'Let the words look at each other',
        stops: [
          {
            lesson: 'm04_transformer/l01_attention_intuition',
            after: 'explain how one word collects information from the others',
          },
          {
            lesson: 'm04_transformer/l02_self_attention',
            after: 'compute attention yourself, one matrix at a time',
          },
          {
            lesson: 'm04_transformer/l03_position',
            after: 'say how a model tells “dog bites man” from “man bites dog”',
          },
        ],
      },
      {
        title: 'Put the machine together',
        stops: [
          {
            lesson: 'm04_transformer/l04_transformer_block',
            after: 'name every part of the block that a GPT repeats, and what it adds',
          },
          {
            lesson: 'm04_transformer/l05_build_a_gpt',
            after: 'open a complete GPT and follow a letter through it',
          },
          {
            lesson: 'm04_transformer/l06_generation',
            after: 'choose a temperature and a top-p on purpose',
          },
        ],
      },
    ],
    next: [
      {
        lesson: 'm13_capstones/c03_train_your_own_llm',
        why: 'Train a small one of your own, from the text to a working model.',
      },
      {
        lesson: 'm05_llms/l01_pretraining',
        why: 'See what the large ones add: the data, the scale and the computing power.',
      },
    ],
  },
  {
    id: 'java-to-agent',
    title: 'From Java to an agent',
    question: 'How do you give a language model tools it can use?',
    summary:
      'Start from the Java you know and end with an agent that calls your own methods, and with ways to limit what it can do.',
    outcome:
      'You can call a model from Java, let it use your methods as tools, publish them as an MCP server, and limit what a fooled agent can do.',
    need: 'Everyday Java. The Java stops run on JDK 21 and Maven without an API key: a scripted stand-in plays the model. Prompting, Structured output, Tool use and Agent safety use Python. You can follow them by reading; their written exercises need Python, and one downloads a 4 GB model.',
    parts: [
      {
        title: 'Talk to a model',
        stops: [
          {
            lesson: 'm14_java_ai/l01_calling_models',
            after: 'call a model with nothing but an HTTP client',
          },
          {
            lesson: 'm06_working_with_llms/l01_prompting',
            after: 'improve a prompt by measuring it instead of guessing',
          },
          {
            lesson: 'm06_working_with_llms/l02_structured_output',
            after:
              'explain how an API keeps answers in a format your program can parse, and what that does not promise',
          },
        ],
      },
      {
        title: 'Let it act',
        stops: [
          {
            lesson: 'm06_working_with_llms/l03_tool_use',
            after: 'explain who really runs a tool, and in what order',
          },
          {
            lesson: 'm14_java_ai/l03_tools_and_agents',
            after: 'write the agent loop in Java, with your methods as tools',
          },
          {
            lesson: 'm14_java_ai/l04_mcp_server',
            after: 'offer your Java methods as tools to an MCP client',
          },
        ],
      },
      {
        title: 'Keep it under control',
        stops: [
          {
            lesson: 'm08_agents/l07_agent_safety',
            after: 'limit the damage when a text gives your agent orders',
          },
        ],
      },
    ],
    next: [
      {
        lesson: 'm14_java_ai/l02_embeddings_and_rag',
        why: 'Let your program answer from your own documents.',
      },
      {
        lesson: 'm08_agents/l04_patterns',
        why: 'Decide when you need an agent, and when a fixed workflow is better.',
      },
      {
        lesson: 'm00_start_here/l03_python_for_java',
        why: 'Learn to read the NumPy and PyTorch code of the other modules, and then open the model itself.',
      },
    ],
  },
];

/** The stops that count: optional parts are extras. */
export function mainStops(route: RouteSpec): RouteStop[] {
  return route.parts.filter((part) => !part.optional).flatMap((part) => part.stops);
}
