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
 * American spelling ("generalization"), like the rest of the course.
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
const M10 = 'm10_reinforcement_learning';
const M12 = 'm12_production_and_responsibility';
const M15 = 'm15_ai_engineering';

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
    lesson: `${M02}/l01_neuron`,
  },
  bias: {
    term: 'Bias',
    short:
      'A parameter added after the weighted sum, which shifts the output up or down whatever the input is.',
    long: 'This is a different sense from a model being biased against a group of people.',
    lesson: `${M02}/l01_neuron`,
    aka: ['intercept'],
  },
  feature: {
    term: 'Feature',
    short:
      'One measurable input to a model, such as the floor area of a house or the brightness of a pixel.',
    lesson: `${M01}/l03_generalization`,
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
    lesson: `${M00}/l02_math_you_need`,
  },
  'cross-entropy': {
    term: 'Cross-entropy',
    short:
      'A loss for classification: the negative logarithm of the probability the model gave to the correct answer.',
    long: 'It is 0 when the model is certain and right, and grows without limit as the model becomes certain and wrong.',
    lesson: `${M01}/l02_classification`,
    aka: ['log loss', 'negative log-likelihood'],
  },
  recall: {
    term: 'Recall',
    short: 'Of all the cases a detector should find, the share that it does find.',
    long: 'It does not change when those cases become rarer. Also called sensitivity or the true positive rate.',
    lesson: `${M01}/l04_judging_a_detector`,
    aka: ['sensitivity', 'true positive rate'],
  },
  precision: {
    term: 'Precision',
    short: 'Of all the alarms a detector raises, the share that is right.',
    long: 'It falls when the cases to find become rarer, even if the detector itself does not change.',
    lesson: `${M01}/l04_judging_a_detector`,
    aka: ['positive predictive value'],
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
  },
  regularization: {
    term: 'Regularization',
    short:
      'Any technique that discourages a model from fitting noise, such as penalizing large weights or using dropout.',
    lesson: `${M01}/l03_generalization`,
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
    lesson: `${M03}/l02_word_embeddings`,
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
    lesson: `${M02}/l05_cnn`,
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
      'The running vector kept for each token, which every transformer block reads from and adds its output to.',
    lesson: `${M04}/l04_transformer_block`,
  },
  'context-window': {
    term: 'Context window',
    short:
      'The maximum number of tokens a model can take into account at once, counting both the prompt and the reply.',
    lesson: `${M06}/l04_context_engineering`,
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
    lesson: `${M05}/l04_fine_tuning_lora`,
  },
  lora: {
    term: 'LoRA',
    short:
      'Low-rank adaptation: a cheap way to fine-tune in which the original weights stay frozen and a small pair of low-rank matrices added to them is trained instead.',
    lesson: `${M05}/l04_fine_tuning_lora`,
    aka: ['low-rank adaptation'],
  },
  quantization: {
    term: 'Quantization',
    short:
      'Storing numbers, such as the weights of a model or an embedding, with fewer bits (for example 4 instead of 16), which saves memory and time at a small cost in accuracy.',
    lesson: `${M05}/l07_efficient_inference`,
  },
  hallucination: {
    term: 'Hallucination',
    short: 'Fluent output that states something false or unsupported as if it were fact.',
    lesson: `${M05}/l08_evaluation`,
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
    lesson: `${M06}/l03_tool_use`,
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
    lesson: `${M07}/l03_chunking`,
  },
  'vector-database': {
    term: 'Vector database',
    short: 'A store of embeddings that can quickly return the ones nearest to a query vector.',
    lesson: `${M07}/l04_vector_search`,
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

  // ── Training and network types ──
  optimizer: {
    term: 'Optimizer',
    short:
      'The rule that turns gradients into parameter updates, such as plain gradient descent, momentum or Adam.',
    lesson: `${M02}/l04_training_in_practice`,
  },
  momentum: {
    term: 'Momentum',
    short:
      'An update rule that keeps a running average of past gradients, so steps speed up in a steady direction and zigzags cancel out.',
    lesson: `${M02}/l04_training_in_practice`,
  },
  adam: {
    term: 'Adam',
    short:
      'An optimizer that combines momentum with a separate step size for every parameter, scaled by how large its recent gradients were.',
    lesson: `${M02}/l04_training_in_practice`,
    aka: ['AdamW'],
  },
  dropout: {
    term: 'Dropout',
    short:
      'Switching off a random share of activations at every training step, so that the network cannot lean on any single one.',
    lesson: `${M02}/l04_training_in_practice`,
  },
  initialization: {
    term: 'Initialization',
    short:
      'How the weights are set before training starts, scaled so that signals neither die out nor blow up from layer to layer.',
    lesson: `${M02}/l04_training_in_practice`,
  },
  'vanishing-gradient': {
    term: 'Vanishing gradient',
    short:
      'Gradients that shrink as they pass back through many layers or time steps, until the early ones barely learn.',
    lesson: `${M02}/l06_sequences`,
  },
  convolution: {
    term: 'Convolution',
    short:
      'Sliding one small set of weights over an image and taking a dot product at every position, so the same pattern is found anywhere.',
    lesson: `${M02}/l05_cnn`,
  },
  filter: {
    term: 'Filter',
    short:
      'The small grid of weights that a convolution slides over its input; each one learns to respond to one pattern.',
    lesson: `${M02}/l05_cnn`,
    aka: ['kernel'],
  },
  'feature-map': {
    term: 'Feature map',
    short:
      'The grid of responses that one filter gives across an image: high where its pattern is present.',
    lesson: `${M02}/l05_cnn`,
  },
  pooling: {
    term: 'Pooling',
    short:
      'Shrinking a feature map by keeping one number, often the largest, from each small patch.',
    lesson: `${M02}/l05_cnn`,
  },
  cnn: {
    term: 'CNN',
    short:
      'A convolutional neural network: layers of learned filters that turn pixels into edges, then shapes, then objects.',
    lesson: `${M02}/l05_cnn`,
    aka: ['convolutional neural network'],
  },
  rnn: {
    term: 'RNN',
    short:
      'A recurrent neural network: it reads a sequence one element at a time and carries a hidden state from each step to the next.',
    lesson: `${M02}/l06_sequences`,
    aka: ['recurrent neural network'],
  },
  'hidden-state': {
    term: 'Hidden state',
    short: 'The vector that a network keeps as its running summary of what it has read so far.',
    lesson: `${M02}/l06_sequences`,
  },
  lstm: {
    term: 'LSTM',
    short:
      'A recurrent network with gates that decide what to keep, forget and output, so it can remember over longer stretches than a plain RNN.',
    lesson: `${M02}/l06_sequences`,
    aka: ['long short-term memory'],
  },
  gru: {
    term: 'GRU',
    short: 'A simpler relative of the LSTM with two gates and a single state.',
    lesson: `${M02}/l06_sequences`,
    aka: ['gated recurrent unit'],
  },

  // ── Transformers and models ──
  'causal-mask': {
    term: 'Causal mask',
    short:
      'The rule that lets each position attend only to itself and earlier positions, so a model cannot look at the answer it has to predict.',
    lesson: `${M04}/l02_self_attention`,
  },
  'attention-head': {
    term: 'Attention head',
    short:
      'One independent attention calculation with its own weights; a layer runs several side by side, and each can look for something different.',
    lesson: `${M04}/l02_self_attention`,
    aka: ['multi-head attention'],
  },
  'positional-encoding': {
    term: 'Positional encoding',
    short:
      'Information added to a model so that it knows the order of tokens, which attention alone ignores.',
    lesson: `${M04}/l03_position`,
  },
  rope: {
    term: 'RoPE',
    short:
      'Rotary position embedding: turning query and key vectors by an angle that depends on position, so their dot product depends on how far apart two tokens are.',
    lesson: `${M04}/l03_position`,
    aka: ['rotary position embedding'],
  },
  'layer-norm': {
    term: 'Layer normalization',
    short:
      'Rescaling each vector to a standard size before a layer uses it, which keeps deep networks trainable.',
    lesson: `${M04}/l04_transformer_block`,
    aka: ['LayerNorm'],
  },
  'kv-cache': {
    term: 'KV cache',
    short:
      'The stored keys and values of tokens already read, so that generating the next token does not process the whole text again.',
    lesson: `${M04}/l07_kv_cache`,
  },
  'mixture-of-experts': {
    term: 'Mixture of experts',
    short:
      'A layer split into several sub-networks of which only a few run for each token, so a model can be large without every token paying for all of it.',
    lesson: `${M04}/l08_modern_variants`,
    aka: ['MoE'],
  },
  'instruction-tuning': {
    term: 'Instruction tuning',
    short:
      'Training a pretrained model on examples of requests with good answers, so that it responds instead of only continuing the text.',
    lesson: `${M05}/l03_base_to_chat`,
    aka: ['supervised fine-tuning', 'SFT'],
  },
  rlhf: {
    term: 'RLHF',
    short:
      'Reinforcement learning from human feedback: training a model towards the answers people prefer, usually through a reward model that learned those preferences.',
    lesson: `${M05}/l05_learning_from_feedback`,
    aka: ['reinforcement learning from human feedback'],
  },
  dpo: {
    term: 'DPO',
    short:
      'Direct preference optimization: learning from pairs of better and worse answers directly, without a separate reward model.',
    lesson: `${M05}/l05_learning_from_feedback`,
    aka: ['direct preference optimization'],
  },
  perplexity: {
    term: 'Perplexity',
    short:
      'The exponential of the average cross-entropy: roughly, how many tokens the model is hesitating between at each step.',
    lesson: `${M05}/l07_efficient_inference`,
  },
  distillation: {
    term: 'Distillation',
    short: 'Training a small model to imitate the outputs of a larger one.',
    lesson: `${M05}/l07_efficient_inference`,
  },
  'speculative-decoding': {
    term: 'Speculative decoding',
    short:
      'Letting a small model draft several tokens that the large model then checks in one pass, which gives the same output faster.',
    lesson: `${M05}/l07_efficient_inference`,
  },
  eval: {
    term: 'Eval',
    short:
      'A repeatable test of a model or an application: a set of inputs, a way to score the outputs, and a number to compare over time.',
    lesson: `${M05}/l08_evaluation`,
    aka: ['evaluation'],
  },
  benchmark: {
    term: 'Benchmark',
    short: 'A public set of tasks with an agreed score, used to compare models with each other.',
    lesson: `${M05}/l08_evaluation`,
  },
  'model-card': {
    term: 'Model card',
    short:
      'The page its makers publish with a model: what it is for, what it is not for, its license, its size and how it was tested.',
    lesson: `${M15}/l01_choosing_a_model`,
  },
  cascade: {
    term: 'Cascade',
    short:
      'Asking a small, cheap model first and passing on to a larger one only the requests the small one is unsure about.',
    lesson: `${M15}/l01_choosing_a_model`,
    aka: ['model cascade'],
  },

  // ── Prompting and context ──
  'system-prompt': {
    term: 'System prompt',
    short:
      'The instructions an application gives a model before the conversation starts: its role, its rules and its tone.',
    lesson: `${M06}/l01_prompting`,
  },
  'few-shot': {
    term: 'Few-shot prompting',
    short: 'Showing the model a few worked examples inside the prompt, so it copies the pattern.',
    lesson: `${M06}/l01_prompting`,
    aka: ['in-context learning'],
  },
  'chain-of-thought': {
    term: 'Chain of thought',
    short:
      'Intermediate steps written before the final answer, which often makes a multi-step answer more accurate.',
    lesson: `${M05}/l06_reasoning`,
    aka: ['CoT'],
  },
  'structured-output': {
    term: 'Structured output',
    short:
      'An answer that follows a fixed format, such as JSON that matches a schema, so that a program can read it.',
    lesson: `${M06}/l02_structured_output`,
  },
  'context-engineering': {
    term: 'Context engineering',
    short: 'Choosing what goes into the context window at each step, and what stays out.',
    lesson: `${M06}/l04_context_engineering`,
  },
  'prompt-caching': {
    term: 'Prompt caching',
    short:
      'Reusing the work done on an unchanged beginning of a prompt, which makes repeated calls cheaper and faster.',
    lesson: `${M06}/l04_context_engineering`,
  },

  // ── Retrieval ──
  'sentence-embedding': {
    term: 'Sentence embedding',
    short:
      'One vector for a whole sentence or passage, placed so that texts with similar meanings are close together.',
    lesson: `${M03}/l03_sentence_embeddings`,
  },
  'nearest-neighbors': {
    term: 'Nearest neighbors',
    short:
      'The stored vectors closest to a query vector. An exact search compares them all; an approximate one checks only a promising part.',
    lesson: `${M07}/l04_vector_search`,
    aka: ['k-NN', 'ANN'],
  },
  'dense-retrieval': {
    term: 'Dense retrieval',
    short:
      'Finding passages by comparing embeddings, so a match can share the meaning of the query without sharing its words.',
    lesson: `${M07}/l01_rag_from_scratch`,
    aka: ['semantic search'],
  },
  bm25: {
    term: 'BM25',
    short:
      'A keyword score that rewards passages containing the query words, more so when a word is rare, with a correction for length.',
    lesson: `${M07}/l05_hybrid_and_rerank`,
  },
  idf: {
    term: 'IDF',
    short:
      'Inverse document frequency: a weight that is high for words found in few documents and low for words found in most.',
    lesson: `${M07}/l05_hybrid_and_rerank`,
    aka: ['inverse document frequency'],
  },
  'hybrid-search': {
    term: 'Hybrid search',
    short: 'Running a keyword search and an embedding search together and merging their rankings.',
    lesson: `${M07}/l05_hybrid_and_rerank`,
  },
  rrf: {
    term: 'Reciprocal rank fusion',
    short:
      'Merging several rankings by giving each result points for its position in every list, whatever the original scores were.',
    lesson: `${M07}/l05_hybrid_and_rerank`,
    aka: ['RRF'],
  },
  reranker: {
    term: 'Reranker',
    short:
      'A slower, more careful model that reads the query and each candidate passage together and puts a short list in a better order.',
    lesson: `${M07}/l05_hybrid_and_rerank`,
    aka: ['cross-encoder'],
  },
  'late-interaction': {
    term: 'Late interaction',
    short:
      'Keeping one vector per token and matching query tokens to passage tokens at search time, a middle ground between embeddings and a reranker.',
    lesson: `${M07}/l05_hybrid_and_rerank`,
    aka: ['ColBERT'],
  },
  coverage: {
    term: 'Coverage',
    short: 'Of all the questions, the share that a system answers instead of passing on.',
    long: 'It is read together with the error rate of the answers given: a stricter threshold usually lowers both.',
    lesson: `${M07}/l09_knowing_when_not_to_answer`,
  },
  'recall-at-k': {
    term: 'Recall@k',
    short: 'The share of the relevant passages that appear among the first k results.',
    long: 'For an approximate index it is measured against exact search: the share of the true k nearest vectors that the index also returns.',
    lesson: `${M07}/l03_chunking`,
  },
  mrr: {
    term: 'Mean reciprocal rank',
    short:
      'The average, over many queries, of one divided by the position of the first right result.',
    lesson: `${M07}/l03_chunking`,
    aka: ['MRR'],
  },
  hnsw: {
    term: 'HNSW',
    short:
      'A vector index built as layers of linked neighbors: the search takes long hops on top and short ones below.',
    lesson: `${M07}/l04_vector_search`,
    aka: ['hierarchical navigable small world'],
  },
  ivf: {
    term: 'IVF',
    short:
      'A vector index that groups vectors into clusters and searches only the few clusters nearest to the query.',
    lesson: `${M07}/l04_vector_search`,
    aka: ['inverted file index'],
  },
  'product-quantization': {
    term: 'Product quantization',
    short:
      'Compressing vectors by cutting each into pieces and storing, for every piece, only the number of its nearest pattern.',
    lesson: `${M07}/l04_vector_search`,
    aka: ['PQ'],
  },
  'k-means': {
    term: 'k-means',
    short:
      'Grouping points into k clusters by repeating two steps: assign each point to its nearest center, then move each center to the mean of its points.',
    lesson: `${M01}/l05_classic_algorithms`,
  },

  hyde: {
    term: 'HyDE',
    short:
      'Asking a model to write a made-up answer and searching with that text, because it looks more like the documents than the question does.',
    aka: ['hypothetical document embeddings'],
    lesson: `${M07}/l06_advanced_rag`,
  },

  // ── Agents ──
  harness: {
    term: 'Harness',
    short:
      'The program around a model that turns it into an agent: it runs the loop and the tools, manages the context and enforces the limits.',
    lesson: `${M08}/l09_harness_and_loops`,
    aka: ['agent harness', 'scaffold'],
  },
  'agent-loop': {
    term: 'Agent loop',
    short:
      'The cycle an agent repeats: the model picks an action, the program runs it, and the result goes back into the context.',
    lesson: `${M08}/l01_agent_loop`,
  },
  'agent-graph': {
    term: 'Agent graph',
    short:
      'An agent program drawn as nodes that do work and edges that say what may run next, with a shared state passed along.',
    lesson: `${M08}/l08_agent_graphs`,
  },
  subagent: {
    term: 'Subagent',
    short:
      'An agent started by another agent for one part of the work, with its own context window; it hands back only its result.',
    lesson: `${M08}/l05_multi_agent`,
  },
  'prompt-injection': {
    term: 'Prompt injection',
    short:
      "Text in a web page, a document or a message that tries to make a model follow the attacker's instructions instead of the user's.",
    lesson: `${M08}/l07_agent_safety`,
  },
  guardrail: {
    term: 'Guardrail',
    short: 'A check outside the model that blocks or corrects an input, an output or an action.',
    lesson: `${M12}/l02_observability_and_guardrails`,
  },

  // ── Generative media ──
  'latent-space': {
    term: 'Latent space',
    short:
      'The space of compressed vectors a model works in, where nearby points stand for similar things.',
    lesson: `${M09}/l01_autoencoders_vae`,
  },
  autoencoder: {
    term: 'Autoencoder',
    short:
      'A network that squeezes its input into a small vector and learns to rebuild the input from it.',
    lesson: `${M09}/l01_autoencoders_vae`,
    aka: ['VAE'],
  },
  gan: {
    term: 'GAN',
    short:
      'Two networks trained against each other: one makes fakes, the other tries to tell them from real data.',
    lesson: `${M09}/l02_gans`,
    aka: ['generative adversarial network'],
  },
  'classifier-free-guidance': {
    term: 'Classifier-free guidance',
    short:
      'Making an image follow its prompt more closely by exaggerating the difference between the prediction with the prompt and the one without it.',
    lesson: `${M09}/l04_latent_diffusion`,
    aka: ['CFG'],
  },
  latency: {
    term: 'Latency',
    short: 'How long one request takes, from the question to the last word of the answer.',
    lesson: `${M12}/l01_serving`,
  },
  throughput: {
    term: 'Throughput',
    short:
      'How much work a server finishes per second, summed over everyone: for a language model, tokens per second.',
    lesson: `${M12}/l01_serving`,
  },
  'time-to-first-token': {
    term: 'Time to first token',
    short:
      'How long a person waits before the answer starts to appear: the time in the queue plus the time to read the prompt.',
    lesson: `${M12}/l01_serving`,
    aka: ['TTFT'],
  },
  prefill: {
    term: 'Prefill',
    short:
      'The first pass of a model over a prompt: it reads all its tokens at once, fills the KV cache and produces the first token of the answer.',
    lesson: `${M12}/l01_serving`,
  },
  'continuous-batching': {
    term: 'Continuous batching',
    short:
      'Letting requests join and leave a running batch between two tokens, so that a freed place is used at once.',
    lesson: `${M12}/l01_serving`,
    aka: ['iteration-level scheduling', 'in-flight batching'],
  },
  trace: {
    term: 'Trace',
    short: 'The record of everything one request did: a tree of timed spans.',
    lesson: `${M12}/l02_observability_and_guardrails`,
  },
  span: {
    term: 'Span',
    short:
      'One timed operation inside a trace: a model call, a search, a tool. It has a start, an end, a parent and attributes.',
    lesson: `${M12}/l02_observability_and_guardrails`,
  },
  jailbreak: {
    term: 'Jailbreak',
    short:
      'A message from the user that gets a model to do what its instructions or its training say it should refuse.',
    lesson: `${M12}/l03_security`,
  },
  'data-poisoning': {
    term: 'Data poisoning',
    short:
      'Planting examples in training data, or documents in an index, so that the system later behaves as the attacker wants.',
    lesson: `${M12}/l03_security`,
  },
  'red-teaming': {
    term: 'Red teaming',
    short:
      'Attacking your own system on purpose, in a systematic way, to find what breaks before someone else does.',
    lesson: `${M12}/l03_security`,
  },
  alignment: {
    term: 'Alignment',
    short:
      'Getting a system to pursue what people actually want from it, also in situations nobody wrote down.',
    lesson: `${M12}/l04_limits_and_safety`,
  },
  // ── Reinforcement learning ──
  'reinforcement-learning': {
    term: 'Reinforcement learning',
    short: 'Learning by acting: nobody shows the right move, and all that comes back is a score.',
    aka: ['RL'],
    lesson: `${M10}/l01_q_learning`,
  },
  reward: {
    term: 'Reward',
    short:
      'The number a learner gets back after an action; training tries to collect as much of it as possible.',
    lesson: `${M10}/l01_q_learning`,
  },
  discount: {
    term: 'Discount',
    short:
      'A factor, usually a little below 1, that makes a reward count for less the later it comes.',
    aka: ['gamma', 'discount factor'],
    lesson: `${M10}/l01_q_learning`,
  },
  'q-value': {
    term: 'Q-value',
    short:
      'The total discounted reward to expect from taking one action in one state and playing well afterwards.',
    aka: ['action value'],
    lesson: `${M10}/l01_q_learning`,
  },
  'epsilon-greedy': {
    term: 'Epsilon-greedy',
    short:
      'Taking a random action with a small probability, and the best-looking one the rest of the time, so that nothing goes untried.',
    lesson: `${M10}/l01_q_learning`,
  },
  policy: {
    term: 'Policy',
    short: 'The rule by which an agent acts: from what it sees to a probability for each action.',
    lesson: `${M10}/l02_policy_gradients`,
  },
  advantage: {
    term: 'Advantage',
    short: 'How much better an action turned out than what was to be expected in that situation.',
    lesson: `${M10}/l02_policy_gradients`,
  },
  grpo: {
    term: 'GRPO',
    short:
      'Group relative policy optimization: a language model writes several answers to one question, and each becomes more or less likely depending on how it scored against the others.',
    lesson: `${M10}/l04_write_a_reward`,
  },
  'reward-hacking': {
    term: 'Reward hacking',
    short:
      'Collecting the reward by a route that its author did not intend, without doing what the reward was meant to measure.',
    aka: ['specification gaming'],
    lesson: `${M10}/l04_write_a_reward`,
  },
  environment: {
    term: 'Environment',
    short:
      'What an agent acts in: it starts an episode, answers every action with what the agent sees next, and pays the reward.',
    lesson: `${M10}/l04_write_a_reward`,
  },
  'monte-carlo-tree-search': {
    term: 'Monte Carlo tree search',
    short:
      'A way to choose a move by simulating many games from here, and spending more of them on the moves that look promising.',
    aka: ['MCTS'],
    lesson: `${M10}/l03_search_and_self_play`,
  },
  rollout: {
    term: 'Rollout',
    short:
      'Running forward from a state, one step after another, to see where it ends. In a game: playing a position to the end, often with random moves, to estimate how good it is. In a world model: feeding each prediction back in as the next input.',
    lesson: `${M10}/l03_search_and_self_play`,
  },
  'self-play': {
    term: 'Self-play',
    short:
      'Learning a game by playing against yourself, so the opponent is always about as strong as you are.',
    lesson: `${M10}/l03_search_and_self_play`,
  },

  // ── AI engineering ───────────────────────────────────────
  'software-regression': {
    term: 'Regression (in software)',
    short: 'Something that worked before a change and does not work after it.',
    lesson: 'm15_ai_engineering/l03_changing_without_breaking',
  },
  'rate-limit': {
    term: 'Rate limit',
    short:
      'The most requests or tokens a service accepts from you in a period. Above it, it refuses, usually with status 429.',
    lesson: 'm15_ai_engineering/l05_calls_that_hold',
  },
  'exponential-backoff': {
    term: 'Exponential backoff',
    short:
      'Doubling the longest wait after every failed try, so that a service in trouble gets fewer and fewer calls.',
    lesson: 'm15_ai_engineering/l05_calls_that_hold',
  },
  'batch-api': {
    term: 'Batch API',
    short:
      'A way to hand over many requests at once and collect the answers later, within a day, at a lower price.',
    lesson: 'm15_ai_engineering/l05_calls_that_hold',
  },
  'canary-release': {
    term: 'Canary release',
    short:
      'Giving a new version to a small share of the users first, and watching it, while the rest keep the old one.',
    lesson: 'm15_ai_engineering/l03_changing_without_breaking',
  },
  'continuous-integration': {
    term: 'Continuous integration',
    short:
      'A service that runs your checks on every proposed change, and can refuse the ones that fail.',
    aka: ['CI'],
    lesson: 'm15_ai_engineering/l03_changing_without_breaking',
  },
} satisfies Record<string, GlossaryEntry>;

/** Every id that `<Term id="…">` accepts. */
export type GlossaryId = keyof typeof entries;

export const glossary: Record<GlossaryId, GlossaryEntry> = entries;

export const glossaryIds = Object.keys(entries) as GlossaryId[];

export function isGlossaryId(id: string): id is GlossaryId {
  return Object.hasOwn(entries, id);
}
