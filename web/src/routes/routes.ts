/**
 * Learning routes: a short way through the 78 lessons for one goal. A route only points at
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
      'Follow one sentence through a language model, from raw text to the next word, and open every part it goes through.',
    outcome:
      'You can explain every step a GPT takes to choose a word, find each step in the code, and say which knobs change what it writes.',
    need: 'School math, and enough Python to read it. Every piece runs in the browser, so there is nothing to install until you want to run the code yourself.',
    parts: [
      {
        title: 'Warm up',
        optional: true,
        note: 'Read the line under each lesson. If it already makes sense to you, skip the lesson.',
        stops: [
          {
            lesson: 'm00_start_here/l02_math_you_need',
            after: 'read a dot product, a matrix product and a slope',
            skip: 'you can say what a dot product measures and what a derivative tells you',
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
              'predict how a model will cut up a sentence, and why counting letters is hard for it',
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
            after: 'explain how “it” finds the noun it stands for',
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
        lesson: 'm05_llms/l02_base_to_chat',
        why: 'See how a model that only continues text becomes an assistant.',
      },
    ],
  },
  {
    id: 'java-to-agent',
    title: 'From Java to an agent',
    question: 'How do you give a language model tools it can use?',
    summary:
      'Start from the Java you know and end with an agent that calls your own methods, and with a clear idea of what it must never be allowed to do.',
    outcome:
      'You can call a model from Java, let it use your methods as tools, publish them as an MCP server, and limit what a fooled agent can do.',
    need: 'Everyday Java. The pages play in the browser; to run the code you need JDK 21 and Maven, but no API key: without one, a scripted stand-in plays the model. Four stops show their code in Python: you read it, you do not write it.',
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
            after: 'get answers your program can parse every time',
          },
        ],
      },
      {
        title: 'Let it act',
        stops: [
          {
            lesson: 'm06_working_with_llms/l04_tool_use',
            after: 'explain who really runs a tool, and in what order',
          },
          {
            lesson: 'm14_java_ai/l03_tools_and_agents',
            after: 'write the agent loop in Java, with your methods as tools',
          },
          {
            lesson: 'm14_java_ai/l04_mcp_server',
            after: 'offer your Java code to any client that speaks MCP',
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
    ],
  },
];

/** The stops that count: optional parts are extras. */
export function mainStops(route: RouteSpec): RouteStop[] {
  return route.parts.filter((part) => !part.optional).flatMap((part) => part.stops);
}
