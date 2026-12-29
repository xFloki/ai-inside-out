/**
 * The course glossary: one plain sentence per term.
 *
 * Lessons link a word to its entry with the Term component:
 *
 *     import { Term } from '@kit/prose';
 *     The <Term id="gradient">gradient</Term> tells you which way is uphill.
 *
 * The /glossary/ page lists every entry. To add a term, add an entry below:
 * the key is the id used in `<Term id="…">` and in the page anchor
 * (kebab-case, standard ML spelling), `short` is one sentence a beginner can
 * read on its own, and `lesson` is the id of the lesson that introduces it.
 * Prose follows the curriculum's British spelling ("generalization").
 */

export interface GlossaryEntry {
  /** The term as it is printed in the glossary. */
  term: string;
  /** One plain sentence. Shown in the hover note and on the glossary page. */
  short: string;
  /** Optional second sentence or two, shown on the glossary page only. */
  long?: string;
  /** Id of the lesson that introduces the term: "m01_learning_from_data/l01_linear_regression". */
  lesson?: string;
  /** Other names and spellings for the same thing. */
  aka?: string[];
}

const M00 = 'm00_start_here';
const M01 = 'm01_learning_from_data';
const M02 = 'm02_neural_networks';
const M03 = 'm03_text_to_numbers';
const M04 = 'm04_transformer';
const M05 = 'm05_llms';
const M06 = 'm06_working_with_llms';
const M07 = 'm07_rag';
const M08 = 'm08_agents';
const M09 = 'm09_generative_media';

const entries = {
  // ── Learning from data ────────────────────────────────────
  model: {
    term: 'Model',
    short: 'A function with adjustable numbers inside it that turns an input into a prediction.',
    long: 'Training does not change the shape of the function, only the numbers (the parameters).',
    lesson: `${M01}/l01_linear_regression`,
  },
  parameter: {
    term: 'Parameter',
    short: 'A number inside a model that training adjusts; weights and biases are parameters.',
    long: 'A "7 billion parameter" model has 7 billion such numbers.',
    lesson: `${M01}/l01_linear_regression`,
  },
  weight: {
    term: 'Weight',
    short:
      'A parameter that multiplies an input, so it sets how strongly that input pushes the output.',
    lesson: `${M01}/l01_linear_regression`,
  },
  bias: {
    term: 'Bias',
    short:
      'A parameter added after the weighted sum, which shifts the output up or down whatever the input is.',
    long: 'This is a different sense from a model being biased against a group of people.',
    lesson: `${M01}/l01_linear_regression`,
    aka: ['intercept'],
  },
  feature: {
    term: 'Feature',
    short:
      'One measurable input to a model, such as the floor area of a house or the brightness of a pixel.',
    lesson: `${M01}/l01_linear_regression`,
  },
  label: {
    term: 'Label',
    short: 'The correct answer attached to a training example, which the model learns to predict.',
    lesson: `${M01}/l01_linear_regression`,
    aka: ['target'],
  },
  loss: {
    term: 'Loss',
    short:
      'A single number that says how wrong the model’s predictions are; training tries to make it smaller.',
    lesson: `${M01}/l01_linear_regression`,
    aka: ['loss function', 'cost'],
  },
  mse: {
    term: 'Mean squared error',
    short:
      'A loss for predicting numbers: the average of the squared differences between predictions and true values.',
    long: 'Squaring makes every error positive and makes one large error count for more than several small ones.',
    lesson: `${M01}/l01_linear_regression`,
    aka: ['MSE'],
  },
  gradient: {
    term: 'Gradient',
    short:
      'The slope of the loss with respect to each parameter: it says how the loss changes if that parameter is nudged up.',
    long: 'Taken together, the slopes form a vector that points in the direction in which the loss rises fastest.',
    lesson: `${M01}/l01_linear_regression`,
  },
  'gradient-descent': {
    term: 'Gradient descent',
    short:
      'Training by repeatedly moving every parameter a small step against its gradient, so that the loss goes down.',
    lesson: `${M01}/l01_linear_regression`,
  },
  'learning-rate': {
    term: 'Learning rate',
    short:
      'The size of each gradient descent step: too small and training crawls, too large and the loss blows up.',
    lesson: `${M01}/l01_linear_regression`,
    aka: ['step size'],
  },
  logit: {
    term: 'Logit',
    short:
      'A raw score a model gives to each option, any real number, before softmax turns the scores into probabilities.',
    lesson: `${M01}/l02_classification`,
  },
  softmax: {
    term: 'Softmax',
    short:
      'A function that turns a list of scores into positive numbers that sum to 1, by exponentiating each score and dividing by the total.',
    lesson: `${M01}/l02_classification`,
  },
  'cross-entropy': {
    term: 'Cross-entropy',
    short:
      'A loss for classification: the negative logarithm of the probability the model gave to the correct answer.',
    long: 'It is 0 when the model is certain and right, and grows without limit as the model becomes certain and wrong.',
    lesson: `${M01}/l02_classification`,
    aka: ['log loss', 'negative log-likelihood'],
  },
  overfitting: {
    term: 'Overfitting',
    short:
      'When a model fits the quirks and noise of its training data so closely that it does worse on data it has not seen.',
    lesson: `${M01}/l03_generalization`,
  },
  generalization: {
    term: 'Generalization',
    short: 'How well a model performs on new data that was not used to train it.',
    lesson: `${M01}/l03_generalization`,
    aka: ['generalization'],
  },
  regularization: {
    term: 'Regularization',
    short:
      'Any technique that discourages a model from fitting noise, such as penalising large weights or using dropout.',
    lesson: `${M01}/l03_generalization`,
    aka: ['regularization'],
  },
  'training-set': {
    term: 'Training set',
    short: 'The examples a model learns from: its parameters are adjusted to fit them.',
    lesson: `${M01}/l03_generalization`,
  },
  'validation-set': {
    term: 'Validation set',
    short:
      'Examples held back from training and used to compare settings and to decide when to stop training.',
    lesson: `${M01}/l03_generalization`,
    aka: ['dev set'],
  },
  'test-set': {
    term: 'Test set',
    short:
      'Examples used only at the very end, to estimate how the finished model will do on unseen data.',
    lesson: `${M01}/l03_generalization`,
  },

  // ── Math ─────────────────────────────────────────────────
  vector: {
    term: 'Vector',
    short: 'An ordered list of numbers, which you can picture as a point or an arrow in space.',
    lesson: `${M00}/l02_math_you_need`,
  },
  'dot-product': {
    term: 'Dot product',
    short:
      'One number computed from two vectors by multiplying them position by position and adding up the results.',
    long: 'It is large when the vectors point the same way, zero when they are at right angles and negative when they point in opposite directions.',
    lesson: `${M00}/l02_math_you_need`,
    aka: ['inner product'],
  },
  'cosine-similarity': {
    term: 'Cosine similarity',
    short:
      'A measure of how closely two vectors point in the same direction, from −1 (opposite) to 1 (the same), ignoring their lengths.',
    long: 'It is the dot product of the two vectors divided by the product of their lengths.',
    lesson: `${M03}/l03_sentence_embeddings`,
  },

  // ── Neural networks ───────────────────────────────────────
  neuron: {
    term: 'Neuron',
    short:
      'A unit that computes a weighted sum of its inputs plus a bias and passes the result through an activation function.',
    lesson: `${M02}/l01_neuron`,
    aka: ['unit'],
  },
  'activation-function': {
    term: 'Activation function',
    short: 'A non-linear function applied to a neuron’s weighted sum, such as ReLU or tanh.',
    long: 'Without one, any stack of layers would collapse into a single linear function.',
    lesson: `${M02}/l01_neuron`,
    aka: ['non-linearity'],
  },
  layer: {
    term: 'Layer',
    short:
      'A group of neurons that read the same input and together produce the vector the next layer reads.',
    lesson: `${M02}/l02_mlp`,
  },
  mlp: {
    term: 'MLP',
    short:
      'A multilayer perceptron: fully connected layers stacked one after another, with an activation function between them.',
    lesson: `${M02}/l02_mlp`,
    aka: ['multilayer perceptron', 'feed-forward network'],
  },
  backpropagation: {
    term: 'Backpropagation',
    short:
      'The algorithm that computes the gradient of the loss for every parameter by applying the chain rule backwards through the network.',
    lesson: `${M02}/l03_backprop`,
    aka: ['backprop'],
  },
  batch: {
    term: 'Batch',
    short: 'The group of training examples used to compute one gradient step.',
    long: 'A batch of 32 means each update averages the gradient over 32 examples.',
    lesson: `${M02}/l04_training_in_practice`,
    aka: ['mini-batch'],
  },
  epoch: {
    term: 'Epoch',
    short: 'One full pass over the training set.',
    lesson: `${M02}/l04_training_in_practice`,
  },

  // ── Text to numbers ───────────────────────────────────────
  token: {
    term: 'Token',
    short:
      'A piece of text (a word, part of a word or a single character) that a language model reads and writes as one unit, stored as an integer id.',
    lesson: `${M03}/l01_tokenization`,
  },
  tokenizer: {
    term: 'Tokenizer',
    short:
      'The program that splits text into tokens and maps each token to its integer id, and back again.',
    lesson: `${M03}/l01_tokenization`,
    aka: ['tokenizer'],
  },
  vocabulary: {
    term: 'Vocabulary',
    short:
      'The fixed list of every token a model knows; the model’s output is one score for each entry.',
    lesson: `${M03}/l01_tokenization`,
  },
  bpe: {
    term: 'BPE',
    short:
      'Byte-pair encoding: building a tokenizer’s vocabulary by repeatedly merging the most frequent adjacent pair of symbols into a new token.',
    lesson: `${M03}/l01_tokenization`,
    aka: ['byte-pair encoding'],
  },
  embedding: {
    term: 'Embedding',
    short:
      'A vector of learned numbers that represents a token, a sentence or an image, placed so that similar things end up close together.',
    lesson: `${M03}/l02_word_embeddings`,
  },

  // ── The transformer ───────────────────────────────────────
  attention: {
    term: 'Attention',
    short:
      'A mechanism that lets each token gather information from the other tokens, weighted by how relevant each one is to it.',
    lesson: `${M04}/l01_attention_intuition`,
    aka: ['self-attention'],
  },
  'query-key-value': {
    term: 'Query, key and value',
    short:
      'The three vectors each token produces in attention: a query is compared with every key to get the weights, and the weights mix the values.',
    lesson: `${M04}/l01_attention_intuition`,
    aka: ['QKV'],
  },
  transformer: {
    term: 'Transformer',
    short:
      'A neural network built from repeated blocks of attention and MLP layers; the architecture behind modern language models.',
    lesson: `${M04}/l04_transformer_block`,
  },
  'residual-stream': {
    term: 'Residual stream',
    short:
      'The running vector kept for each token, which every transformer layer reads from and adds its output to.',
    lesson: `${M04}/l04_transformer_block`,
  },
  'context-window': {
    term: 'Context window',
    short:
      'The maximum number of tokens a model can take into account at once, counting both the prompt and the reply.',
    lesson: `${M04}/l05_build_a_gpt`,
    aka: ['context length'],
  },
  temperature: {
    term: 'Temperature',
    short:
      'A number the logits are divided by before sampling: below 1 the likeliest tokens win more often, above 1 the choice becomes more random.',
    lesson: `${M04}/l06_generation`,
  },
  'top-k': {
    term: 'Top-k sampling',
    short: 'Choosing the next token only from the k most probable ones.',
    lesson: `${M04}/l06_generation`,
    aka: ['top-k'],
  },
  'top-p': {
    term: 'Top-p sampling',
    short:
      'Choosing the next token only from the smallest set of tokens whose probabilities add up to at least p.',
    lesson: `${M04}/l06_generation`,
    aka: ['top-p', 'nucleus sampling'],
  },

  // ── Large language models ─────────────────────────────────
  llm: {
    term: 'LLM',
    short:
      'A large language model: a transformer with billions of parameters trained to predict the next token on a very large amount of text.',
    lesson: `${M05}/l01_pretraining`,
    aka: ['large language model'],
  },
  pretraining: {
    term: 'Pretraining',
    short:
      'The first, expensive stage of training, in which a model learns general patterns of language by predicting the next token over a huge body of text.',
    lesson: `${M05}/l01_pretraining`,
  },
  'fine-tuning': {
    term: 'Fine-tuning',
    short:
      'Continuing to train a pretrained model on a smaller, specific dataset so that it gets better at one task or style.',
    lesson: `${M05}/l03_fine_tuning_lora`,
  },
  lora: {
    term: 'LoRA',
    short:
      'Low-rank adaptation: a cheap way to fine-tune in which the original weights stay frozen and a small pair of low-rank matrices added to them is trained instead.',
    lesson: `${M05}/l03_fine_tuning_lora`,
    aka: ['low-rank adaptation'],
  },
  quantization: {
    term: 'Quantization',
    short:
      'Storing numbers, such as the weights of a model or an embedding, with fewer bits (for example 4 instead of 16), which saves memory and time at a small cost in accuracy.',
    lesson: `${M05}/l06_efficient_inference`,
    aka: ['quantization'],
  },
  hallucination: {
    term: 'Hallucination',
    short: 'Fluent output that states something false or unsupported as if it were fact.',
    lesson: `${M05}/l07_evaluation`,
    aka: ['confabulation'],
  },

  // ── Working with LLMs, RAG, agents ────────────────────────
  prompt: {
    term: 'Prompt',
    short: 'The text given to a language model as input, which it continues or answers.',
    lesson: `${M06}/l01_prompting`,
  },
  'tool-use': {
    term: 'Tool use',
    short:
      'A model asking for a function to be run by writing a structured request; the surrounding program runs it and hands the result back to the model.',
    lesson: `${M06}/l04_tool_use`,
    aka: ['function calling'],
  },
  rag: {
    term: 'RAG',
    short:
      'Retrieval-augmented generation: looking up relevant passages first and putting them in the prompt, so the model answers from those documents rather than from memory alone.',
    lesson: `${M07}/l01_rag_from_scratch`,
    aka: ['retrieval-augmented generation'],
  },
  chunk: {
    term: 'Chunk',
    short:
      'A passage cut from a longer document, small enough to be embedded and retrieved on its own.',
    lesson: `${M07}/l02_chunking`,
  },
  'vector-database': {
    term: 'Vector database',
    short: 'A store of embeddings that can quickly return the ones nearest to a query vector.',
    lesson: `${M07}/l03_vector_search`,
    aka: ['vector store', 'vector index'],
  },
  agent: {
    term: 'Agent',
    short:
      'A program in which a model works towards a goal in a loop: it chooses an action, a tool runs it, and the model reads the result and decides what to do next.',
    lesson: `${M08}/l01_agent_loop`,
  },
  mcp: {
    term: 'MCP',
    short:
      'The Model Context Protocol: an open standard for connecting an AI application to external tools and data sources through servers that any compatible client can use.',
    lesson: `${M08}/l02_mcp`,
    aka: ['Model Context Protocol'],
  },

  // ── Generative media ──────────────────────────────────────
  diffusion: {
    term: 'Diffusion',
    short:
      'Generating data by starting from pure noise and removing a little of it at each step, using a network trained to predict the noise.',
    lesson: `${M09}/l03_diffusion`,
    aka: ['diffusion model'],
  },
} satisfies Record<string, GlossaryEntry>;

/** Every id that `<Term id="…">` accepts. */
export type GlossaryId = keyof typeof entries;

export const glossary: Record<GlossaryId, GlossaryEntry> = entries;

export const glossaryIds = Object.keys(entries) as GlossaryId[];

export function isGlossaryId(id: string): id is GlossaryId {
  return Object.hasOwn(entries, id);
}
