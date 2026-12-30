/**
 * The whole course, in learning order.
 *
 * This manifest is the single source for the course map, module pages and
 * "planned" placeholders. A lesson becomes available when its MDX exists in
 * src/content/lessons/<id>.mdx with a status other than "draft"; nobody edits
 * this file to publish a lesson.
 *
 * Source: docs/PLAN.md section 7 (curriculum) and section 8 (blocks).
 */

export interface LessonSpec {
  /** Full lesson id: "m04_transformer/l05_build_a_gpt". */
  id: string;
  title: string;
  /** What the learner understands afterwards. */
  understand: string;
  /** The runnable code that comes with the lesson. */
  code: string;
  /** The interactive piece. */
  piece: string;
  /** 0 = regular piece, 1 = star piece (captured to video), 2 = the flagship. */
  star: 0 | 1 | 2;
  /** The block (thread) that owns the lesson. */
  block: string;
  /** Nice to know: no other lesson needs it, and every page that lists it says so. */
  optional: boolean;
}

export interface ModuleSpec {
  /** Module id: "m04_transformer". */
  id: string;
  title: string;
  /** One line that says why the module exists. */
  tagline: string;
  lessons: LessonSpec[];
}

/**
 * Lessons that are nice to know. The same ones have `"optional": true` in curriculum.json (the
 * lesson doctor compares them).
 */
const OPTIONAL = new Set<string>([
  'm00_start_here/l04_math_in_depth',
  'm06_working_with_llms/l06_asking_a_database',
  'm07_rag/l10_graph_rag',
  'm08_agents/l10_many_tools_and_remote_servers',
]);

type Row = [
  slug: string,
  title: string,
  block: string,
  star: 0 | 1 | 2,
  understand: string,
  code: string,
  piece: string,
];

function mod(id: string, title: string, tagline: string, rows: Row[]): ModuleSpec {
  return {
    id,
    title,
    tagline,
    lessons: rows.map(([slug, lessonTitle, block, star, understand, code, piece]) => ({
      id: `${id}/${slug}`,
      title: lessonTitle,
      block,
      optional: OPTIONAL.has(`${id}/${slug}`),
      star,
      understand,
      code,
      piece,
    })),
  };
}

export const curriculum: ModuleSpec[] = [
  mod('m00_start_here', 'Start here', 'A map of the field and the math you will actually use.', [
    [
      'l01_map_of_ai',
      'A map of AI',
      'B07',
      0,
      'How AI, machine learning, deep learning and generative AI nest, and the turning points from the perceptron to agents.',
      'None.',
      'A zoomable map and timeline of the field.',
    ],
    [
      'l02_math_you_need',
      'The math you need',
      'B07',
      0,
      'Three ideas and almost no formulas: a list of numbers can stand for a thing, a slope says which way is down, and probabilities share out one whole.',
      'A dot product, a slope and sampling, each in a few lines.',
      'Drag two arrows and see how much they agree, walk a ball down a valley, and draw words with given chances.',
    ],
    [
      'l03_python_for_java',
      'Python for Java readers',
      'B04',
      0,
      'The Python of this course for someone who writes Java: slices, broadcasting, matrix products, comprehensions, modules and backward.',
      'Each idiom next to the loops it replaces.',
      'Pick an expression, see which cells it takes or pairs, and read the same thing as Java loops.',
    ],
    [
      'l04_math_in_depth',
      'The math in depth',
      'B07',
      1,
      'Matrices and what they do to space, derivatives with their formula, and softmax. For when a later lesson leans on them.',
      'Matrix products, numerical derivatives, a gradient and softmax in NumPy.',
      'A matrix playground: drag its two columns and watch the whole plane move.',
    ],
  ]),

  mod(
    'm01_learning_from_data',
    'Learning from data',
    'Classic machine learning: models, loss and generalization.',
    [
      [
        'l01_linear_regression',
        'Linear regression',
        'FW',
        1,
        'A model is a function with knobs, loss measures its error, and gradient descent turns the knobs.',
        'Regression and gradient descent in NumPy.',
        'Drag points, watch the fit, follow the ball down the loss surface, and push the learning rate until it diverges.',
      ],
      [
        'l02_classification',
        'Classification',
        'B07',
        0,
        'Logistic regression, decision boundaries and cross-entropy.',
        'Logistic regression from scratch on 2D data.',
        'A decision boundary that moves as the model trains.',
      ],
      [
        'l03_generalization',
        'Generalization',
        'B07',
        1,
        'Overfitting, train/validation/test splits, bias and variance, regularization.',
        'Polynomial fits with a validation curve.',
        'Degree and regularization sliders with train and validation error side by side.',
      ],
      [
        'l04_judging_a_detector',
        'Judging a detector',
        'B19',
        0,
        'When the thing you look for is rare: precision, recall, and a threshold set by what each mistake costs.',
        'A confusion matrix, a threshold sweep and a cost per mistake in NumPy.',
        'Drag a threshold across two groups, price each mistake, and make one group rarer.',
      ],
      [
        'l05_classic_algorithms',
        'Classic algorithms',
        'B19',
        0,
        'k-NN, decision trees and ensembles, k-means, PCA, and when classic ML still wins.',
        'k-means and a decision tree from scratch, the rest with scikit-learn.',
        'k-means stepping through its updates, and a tree splitting the plane.',
      ],
    ],
  ),

  mod(
    'm02_neural_networks',
    'Neural networks',
    'From one neuron to networks that see and remember.',
    [
      [
        'l01_neuron',
        'The neuron',
        'B01',
        0,
        'A weighted sum plus an activation, and why non-linearity matters.',
        'A neuron and its activations in NumPy.',
        'One neuron with draggable weights.',
      ],
      [
        'l02_mlp',
        'Multilayer perceptrons',
        'B01',
        1,
        'Layers compose simple features into complex ones.',
        'MLP forward pass and training in NumPy.',
        'A playground that trains an MLP live on 2D datasets and shows the shape each neuron learned.',
      ],
      [
        'l03_backprop',
        'Backpropagation',
        'B01',
        1,
        'The chain rule on a computation graph, and how autograd automates it.',
        'A tiny autograd engine: scalars first, then tensors.',
        'A computation graph with values flowing forward and gradients flowing back, step by step.',
      ],
      [
        'l04_training_in_practice',
        'Training in practice',
        'B08',
        1,
        'SGD, momentum, Adam, initialization, normalization, dropout, schedules and batch size.',
        'Optimizers from scratch.',
        'An optimizer race on loss surfaces.',
      ],
      [
        'l05_cnn',
        'Convolutional networks',
        'B08',
        1,
        'Convolution, filters, pooling and feature hierarchies.',
        'A small CNN on MNIST in PyTorch, with exported weights.',
        'Draw a digit and watch every feature map react; the model runs in your browser.',
      ],
      [
        'l06_sequences',
        'Sequences',
        'B08',
        0,
        'RNN, LSTM and GRU, vanishing gradients, seq2seq, and why attention appeared.',
        'A character-level RNN.',
        'The hidden state unrolled over time, with the gradient fading over distance.',
      ],
    ],
  ),

  mod(
    'm03_text_to_numbers',
    'Text to numbers',
    'How language becomes tokens and vectors a model can compute with.',
    [
      [
        'l01_tokenization',
        'Tokenization',
        'B02',
        1,
        'Characters, words and subwords; byte-pair encoding; why token counts matter.',
        'A BPE trainer and encoder from scratch, compared with real tokenizers.',
        'BPE merges animated on a corpus, plus a live tokenizer playground.',
      ],
      [
        'l02_word_embeddings',
        'Word embeddings',
        'B02',
        1,
        'Meaning as direction and distance; word2vec.',
        'Skip-gram with negative sampling on a small corpus.',
        'A 2D map of real word vectors with neighbors and analogies.',
      ],
      [
        'l03_sentence_embeddings',
        'Sentence embeddings',
        'B02',
        0,
        'Sentence vectors, cosine similarity and semantic search.',
        'Embed and search with all-MiniLM-L6-v2.',
        'Type a sentence and see its nearest neighbors.',
      ],
      [
        'l04_embeddings_in_practice',
        'Embeddings in practice',
        'B02',
        0,
        'Choosing models and dimensions, Matryoshka truncation, quantization, multimodal embeddings.',
        'Measure recall as dimensions and precision are cut.',
        'A quality against size trade-off explorer.',
      ],
    ],
  ),

  mod(
    'm04_transformer',
    'The transformer',
    'The center of the course: attention, the block, and a GPT you can open.',
    [
      [
        'l01_attention_intuition',
        'Attention, intuitively',
        'B03',
        1,
        'Each token asks a question and collects answers from the others: query, key, value.',
        'Attention in 15 lines of NumPy.',
        'Hover a token and see what it attends to, on real GPT-2 traces.',
      ],
      [
        'l02_self_attention',
        'Self-attention',
        'B03',
        1,
        'The full computation, masking and multiple heads.',
        'Multi-head attention from scratch.',
        'A step-through of the matrices with small numbers.',
      ],
      [
        'l03_position',
        'Position',
        'B03',
        0,
        'Why order needs encoding: sinusoidal, learned and rotary (RoPE).',
        'All three position encodings.',
        'A rotation view of RoPE and the sinusoidal pattern.',
      ],
      [
        'l04_transformer_block',
        'The transformer block',
        'B03',
        0,
        'The residual stream, normalization and the MLP; encoder, decoder and encoder–decoder families.',
        'A transformer block in PyTorch.',
        'The residual stream as a river that each layer writes into.',
      ],
      [
        'l05_build_a_gpt',
        'Build a GPT',
        'B04',
        2,
        'The whole model end to end, and what training changes inside it.',
        'A character-level GPT (about 0.8 M parameters) trained on Tiny Shakespeare on a CPU.',
        'The same model running in your browser with every activation, attention map and logit inspectable, and a slider through training from noise to language.',
      ],
      [
        'l06_generation',
        'Generation',
        'B04',
        1,
        'From logits to text: temperature, top-k, top-p, repetition penalty, beam search.',
        'Samplers from scratch.',
        'A sampling playground on the live model with the probability bars reshaping.',
      ],
      [
        'l07_kv_cache',
        'The KV cache',
        'B10',
        0,
        'Why the first word of an answer is slow and the rest is fast, and what may be reused from a text already read.',
        'A cache for the trained mini GPT, and a real chat timed with and without one.',
        'Edit a text and see which stored keys and values survive.',
      ],
      [
        'l08_modern_variants',
        'Modern variants',
        'B17',
        0,
        'Grouped-query and latent attention, mixture of experts, flash and linear attention, long context.',
        'Grouped-query attention, latent size and a router, from scratch.',
        'The cache against one graphics card.',
      ],
      [
        'l09_read_a_model',
        'Reading a real model',
        'B23',
        0,
        'The configuration file of a published model, line by line: every part, every weight, all the memory.',
        'Count the weights of real models from their configuration alone.',
        'A configuration file next to the network it describes.',
      ],
    ],
  ),

  mod(
    'm05_llms',
    'Large language models',
    'From a trained network to an assistant you can talk to.',
    [
      [
        'l01_pretraining',
        'Pretraining',
        'B09',
        0,
        'Data, the next-token objective, scale and compute.',
        'Anatomy of the training loop on the mini GPT, with loss curves.',
        'A loss curve linked to sample quality.',
      ],
      [
        'l02_scaling',
        'Scaling up',
        'B09',
        0,
        'Scaling laws, where the training text comes from, and training on thousands of GPUs.',
        'Seven model sizes at four compute budgets; data parallelism checked against one batch.',
        'Where the best model size moves as the budget grows.',
      ],
      [
        'l03_base_to_chat',
        'From base model to chat',
        'B09',
        1,
        'Instruction tuning, chat templates, special tokens and system prompts.',
        'Apply real chat templates.',
        'A conversation turning into the exact token stream the model sees.',
      ],
      [
        'l04_fine_tuning_lora',
        'Fine-tuning and LoRA',
        'B09',
        1,
        'Full fine-tuning against LoRA and QLoRA.',
        'LoRA from scratch on a small model.',
        'A low-rank update with a rank slider.',
      ],
      [
        'l05_learning_from_feedback',
        'Learning from feedback',
        'B09',
        0,
        'RLHF, DPO and reinforcement learning with verifiable rewards.',
        'The DPO loss on a toy model.',
        'Preference pairs pulling a distribution.',
      ],
      [
        'l06_reasoning',
        'Reasoning',
        'B10',
        0,
        'Chain of thought, reasoning models and test-time compute.',
        'Self-consistency and budget experiments on a small model.',
        'Accuracy against thinking budget.',
      ],
      [
        'l07_efficient_inference',
        'Efficient inference',
        'B10',
        1,
        'Quantization, distillation, speculative decoding, local runtimes and models in the browser.',
        'Quantize weights by hand and measure the error.',
        'A quantization explorer: bits slider, weight histogram, output drift.',
      ],
      [
        'l08_evaluation',
        'Evaluation',
        'B10',
        0,
        'Benchmarks, custom evals, LLM-as-judge, calibration and hallucination.',
        'A small eval harness.',
        'An explorer of eval results.',
      ],
      [
        'l09_interpretability',
        'Interpretability',
        'B10',
        1,
        'Logit lens, probing, sparse autoencoders and circuits.',
        'Logit lens on GPT-2; a tiny sparse autoencoder on GPT-2 activations.',
        'The logit lens through the layers.',
      ],
      [
        'l10_learning_from_the_prompt',
        'Learning from the prompt',
        'B23',
        0,
        'In-context learning, and the attention heads that copy a pattern forward.',
        'Two-layer attention that learns to copy; switching off heads of GPT-2.',
        'A copying circuit appearing during training.',
      ],
    ],
  ),

  mod(
    'm06_working_with_llms',
    'Working with LLMs',
    'Prompts, structure, context and tools: the craft of using a model.',
    [
      [
        'l01_prompting',
        'Prompting',
        'B11',
        0,
        'Instructions, examples, roles and structure, and what really changes the output.',
        'Prompt experiments with measured results.',
        'Prompt variations side by side.',
      ],
      [
        'l02_structured_output',
        'Structured output',
        'B11',
        1,
        'JSON schemas and constrained decoding.',
        'Grammar-constrained sampling from scratch.',
        'Tokens being masked by the grammar.',
      ],
      [
        'l03_tool_use',
        'Tool use',
        'B06',
        0,
        'Function calling as a loop of structured messages.',
        'A tool-calling loop from scratch.',
        'The message flow between model and tools.',
      ],
      [
        'l04_context_engineering',
        'Context engineering',
        'B11',
        1,
        'The context window as a budget: caching, compaction and cost.',
        'A context budgeter and cost calculator.',
        'A context window filling and compacting.',
      ],
      [
        'l05_prompting_claude',
        'Prompting Claude',
        'B11',
        0,
        'Prompting a current Claude model: clear instructions, XML tags, examples, system prompts and thinking, and how to test a prompt instead of guessing.',
        'A prompt test bench that scores prompt variants on a small eval set.',
        'A prompt built up layer by layer, with the measured effect of each layer.',
      ],
      [
        'l06_asking_a_database',
        'Asking a database',
        'B17',
        0,
        'How a model turns a question into SQL, why a query that runs can still be wrong, and how to check it.',
        'A question-to-SQL loop on a small SQLite database, with read-only access.',
        'A question, the query a model wrote for it and the rows it returned, next to the right ones.',
      ],
    ],
  ),

  mod(
    'm07_rag',
    'Retrieval-augmented generation',
    'Giving a model knowledge it was never trained on.',
    [
      [
        'l01_rag_from_scratch',
        'RAG from scratch',
        'B05',
        1,
        'Chunk, embed, retrieve, generate.',
        'A complete RAG pipeline in about 100 lines.',
        'Ask a question and follow it through the pipeline over a real corpus.',
      ],
      [
        'l02_text_from_files',
        'Text from files',
        'B05',
        0,
        'What a PDF really contains, and how to get clean text out of it before you cut it into chunks.',
        'Text extraction and repair on a small PDF.',
        'One page as it is drawn, as it is extracted and as it is repaired.',
      ],
      [
        'l03_chunking',
        'Chunking',
        'B05',
        0,
        'Size, overlap and structure-aware splitting.',
        'Chunkers compared with retrieval metrics.',
        'Chunk sliders on a document.',
      ],
      [
        'l04_vector_search',
        'Vector search',
        'B05',
        1,
        'Brute force, IVF, HNSW and product quantization.',
        'HNSW from scratch.',
        'An HNSW search hopping through the graph.',
      ],
      [
        'l05_hybrid_and_rerank',
        'Hybrid search and reranking',
        'B05',
        0,
        'BM25, fusion, cross-encoders and late interaction.',
        'BM25 from scratch, reciprocal rank fusion, a reranker.',
        'A ranking that changes across methods.',
      ],
      [
        'l06_advanced_rag',
        'Advanced RAG',
        'B13',
        0,
        'Query rewriting, HyDE, multi-hop, contextual retrieval, GraphRAG and agentic RAG.',
        'Three patterns implemented and compared.',
        'A pattern selector on the pipeline diagram.',
      ],
      [
        'l07_evaluating_rag',
        'Evaluating RAG',
        'B13',
        0,
        'Recall@k, MRR, faithfulness and groundedness.',
        'An evaluation harness.',
        'A metric dashboard on real runs.',
      ],
      [
        'l08_vector_database_in_use',
        'A vector database in use',
        'B05',
        0,
        'What changes when documents have owners and dates and the index changes every day: filters, updates and deletions.',
        'Filters before and after an HNSW search, and an index that is updated in place.',
        'Search with a filter and watch where the right answers get lost.',
      ],
      [
        'l09_knowing_when_not_to_answer',
        'Knowing when not to answer',
        'B19',
        0,
        'How to let a system say "I do not know", and what each saved mistake costs in answers you lose.',
        'Several signals of doubt, compared by errors against coverage.',
        'Move a cutoff and trade wrong answers for questions left open.',
      ],
      [
        'l10_graph_rag',
        'GraphRAG',
        'B13',
        0,
        'An index of things and how they relate, the questions it helps with, and what it costs to build.',
        'A small knowledge graph, measured against hybrid search on the same questions.',
        'One question followed through the graph and through hybrid search.',
      ],
    ],
  ),

  mod(
    'm08_agents',
    'Agents',
    'A model, some tools and a loop: how agents work and where they break.',
    [
      [
        'l01_agent_loop',
        'The agent loop',
        'B06',
        1,
        'An agent is a model, tools and a loop.',
        'A ReAct-style agent in about 100 lines.',
        'A trace player (think, act, observe) over recorded runs.',
      ],
      [
        'l02_mcp',
        'Model Context Protocol',
        'B06',
        1,
        'MCP: servers, clients, tools and resources.',
        'A minimal MCP server and client.',
        'Protocol messages as an animated sequence diagram.',
      ],
      [
        'l03_memory',
        'Memory',
        'B06',
        0,
        'Short and long-term memory, memory files and compaction.',
        'A memory layer added to the agent.',
        'What stays in context over a long task.',
      ],
      [
        'l04_patterns',
        'Agent patterns',
        'B14',
        0,
        'Chaining, routing, parallelization, orchestrator–workers and evaluator–optimizer.',
        'Each pattern in a few lines.',
        'A pattern gallery of animated flow diagrams.',
      ],
      [
        'l05_multi_agent',
        'Multi-agent systems',
        'B14',
        0,
        'Subagents, orchestration, agent-to-agent protocols, and when more agents help or hurt.',
        'An orchestrator with workers.',
        'Messages between agents over time.',
      ],
      [
        'l06_coding_and_computer_use',
        'Coding agents and computer use',
        'B14',
        0,
        'Coding agents, computer use and skills.',
        'A tiny coding agent in a sandbox.',
        'A replay of an agent fixing a bug.',
      ],
      [
        'l07_agent_safety',
        'Agent safety',
        'B14',
        1,
        'Prompt injection, sandboxing, permissions, human approval and evaluating agents.',
        'An injection attempt and defenses on a simulated tool.',
        'An injection demo with defenses you can switch on and off.',
      ],
      [
        'l08_agent_graphs',
        'Agent graphs',
        'B14',
        1,
        'Agents as graphs: nodes, edges, shared state, branches, cycles and checkpoints.',
        'A small graph runtime from scratch, with state and conditional edges.',
        'A graph that lights up node by node as a recorded run moves through it.',
      ],
      [
        'l09_harness_and_loops',
        'Harnesses and loops',
        'B14',
        0,
        'The harness around the model: instructions, tools, permissions, checks and feedback loops, and the evals that say whether the agent got better.',
        'A tiny harness with a check-and-retry loop, and an eval suite scored over many runs.',
        'A loop of attempt, check and feedback, with the pass rate over rounds.',
      ],
      [
        'l10_many_tools_and_remote_servers',
        'Many tools and remote servers',
        'B06',
        0,
        'What happens to an agent with a hundred tools, how to find the right one, and how a remote MCP server knows who is asking.',
        'Tool search over a large catalog, and a remote MCP server that checks a token.',
        'Add tools to an agent and watch the prompt grow and the choice get worse.',
      ],
    ],
  ),

  mod(
    'm09_generative_media',
    'Generative media',
    'Images, audio and video: latent spaces and diffusion.',
    [
      [
        'l01_autoencoders_vae',
        'Autoencoders and VAEs',
        'B12',
        1,
        'Latent spaces.',
        'A VAE on MNIST with a 2D latent space.',
        'Move through the latent space while the decoder runs in your browser.',
      ],
      [
        'l02_gans',
        'GANs',
        'B12',
        0,
        'Generator against discriminator, and why training is unstable.',
        'A GAN on 2D data.',
        'The two-player game over time.',
      ],
      [
        'l03_diffusion',
        'Diffusion',
        'B12',
        1,
        'Add noise, then learn to remove it.',
        'DDPM on 2D points.',
        'Noise turning into a shape, with a schedule slider.',
      ],
      [
        'l04_latent_diffusion',
        'Latent diffusion and guidance',
        'B12',
        0,
        'Latent diffusion, classifier-free guidance, flow matching and diffusion transformers.',
        'Guidance and flow matching on the 2D model.',
        'The guidance scale bending the trajectories.',
      ],
      [
        'l05_vision_language',
        'Vision and language',
        'B15',
        0,
        'ViT patches, CLIP and vision-language models.',
        'CLIP zero-shot classification.',
        'An image cut into patch tokens, and an image–text similarity matrix.',
      ],
      [
        'l06_audio',
        'Audio',
        'B15',
        0,
        'Spectrograms, speech recognition (Whisper) and speech synthesis.',
        'A spectrogram from scratch; Whisper tiny.',
        'A live spectrogram.',
      ],
      [
        'l07_video_and_world_models',
        'Video and world models',
        'B15',
        0,
        'Video generation and world models, at overview level.',
        'Next-frame prediction on a toy world.',
        'Predicted against real rollout.',
      ],
    ],
  ),

  mod(
    'm10_reinforcement_learning',
    'Reinforcement learning',
    'Learning from reward instead of labeled answers.',
    [
      [
        'l01_q_learning',
        'Q-learning',
        'B16',
        1,
        'States, actions, rewards and exploration.',
        'Q-learning on a gridworld.',
        'An agent learning, with Q-values as a heat map.',
      ],
      [
        'l02_policy_gradients',
        'Policy gradients',
        'B16',
        0,
        'REINFORCE and actor–critic.',
        'REINFORCE on a small control task.',
        'A policy improving over episodes.',
      ],
      [
        'l03_search_and_self_play',
        'Search and self-play',
        'B16',
        0,
        'Monte Carlo tree search and self-play, from AlphaGo to RL for language models.',
        'MCTS for tic-tac-toe.',
        'The search tree growing.',
      ],
      [
        'l04_write_a_reward',
        'Write a reward',
        'B16',
        1,
        'Why a model does what you reward and not what you meant, and how GRPO trains on a reward that is a program.',
        'GRPO on a tiny language model, and rewards that it exploits.',
        'A reward you write, and the model that learns to cheat it.',
      ],
    ],
  ),

  mod(
    'm11_beyond_transformers',
    'Beyond transformers',
    'The other bets: state-space models, text diffusion and the frontier.',
    [
      [
        'l01_state_space_and_hybrids',
        'State-space models and hybrids',
        'B17',
        0,
        'A model that reads with a memory of fixed size, what it forgets, and why hybrids keep a few attention layers.',
        'A minimal selective state-space layer.',
        'Memory use against sequence length.',
      ],
      [
        'l02_text_diffusion',
        'Text diffusion',
        'B17',
        1,
        'A model that starts from a line of blanks and fills them in any order, several at a time.',
        'A masked-diffusion sampler on characters.',
        'A sentence appearing out of masks, next to left-to-right generation.',
      ],
      [
        'l03_frontier_tour',
        'A tour of the frontier',
        'B17',
        0,
        'Small recursive reasoning models, JEPA and graph neural networks: what each one bets on.',
        'A tiny recursive model on a puzzle.',
        'A comparison map of the bets.',
      ],
    ],
  ),

  mod(
    'm12_production_and_responsibility',
    'Production and responsibility',
    'Running models for real users, safely.',
    [
      [
        'l01_serving',
        'Serving',
        'B18',
        0,
        'Latency, throughput, batching, streaming and cost.',
        'A load simulation.',
        'A cost and latency calculator.',
      ],
      [
        'l02_observability_and_guardrails',
        'Observability and guardrails',
        'B18',
        0,
        'Tracing, production evals and guardrails.',
        'A tracing wrapper and a guardrail.',
        'A trace waterfall.',
      ],
      [
        'l03_security',
        'Security',
        'B18',
        0,
        'Jailbreaks, injection, poisoning and privacy.',
        'A red-team harness on a toy app.',
        'An attack-surface map.',
      ],
      [
        'l04_limits_and_safety',
        'Limits and safety',
        'B18',
        0,
        'Bias, limits, alignment and safety as open problems.',
        'Measuring a bias in embeddings.',
        'Bias directions in an embedding space.',
      ],
    ],
  ),

  mod('m13_capstones', 'Capstones', 'Projects that put the pieces together.', [
    [
      'c01_chat_with_your_documents',
      'Chat with your documents',
      'B13',
      0,
      'A local RAG app, end to end.',
      'The full application.',
      'The app itself.',
    ],
    [
      'c02_research_agent',
      'A research agent',
      'B20',
      0,
      'An agent with tools and MCP.',
      'The full agent.',
      'A replay of a research run.',
    ],
    [
      'c03_train_your_own_llm',
      'Train your own LLM',
      'B19',
      0,
      'From data to a working model, with BPE, evaluation and sampling.',
      'The full training pipeline.',
      'Your model writing.',
    ],
    [
      'c04_semantic_image_search',
      'Semantic image search',
      'B19',
      0,
      'CLIP-based search over a folder of images.',
      'The full search tool.',
      'Search results for free-text queries.',
    ],
    [
      'c05_secret_word',
      'The odd one out: agents with hidden information',
      'B21',
      1,
      'Several agents share a secret word and one does not: deduction, bluffing and voting between language models.',
      'A game engine, agents with private information and recorded matches.',
      'The match replayed in a small 3D world: who said what, who suspects whom, who gets voted out.',
    ],
  ]),

  mod(
    'm14_java_ai',
    'AI for Java programmers',
    'The same ideas from the JVM: calling models, RAG, tools, agents and local inference in Java.',
    [
      [
        'l01_calling_models',
        'Calling a model from Java',
        'B22',
        0,
        'A model API is an HTTP call with a list of messages: build it with java.net.http, stream the answer, then use an SDK.',
        'A chat client on java.net.http with streaming, and the same call through an SDK.',
        'A request and its streamed response, event by event.',
      ],
      [
        'l02_embeddings_and_rag',
        'Embeddings and RAG in Java',
        'B22',
        0,
        'Vectors, cosine similarity and retrieval in plain Java, then with the libraries Java teams use.',
        'An in-memory vector index and a complete RAG pipeline in Java.',
        'A question followed through retrieval, with the scores Java computed.',
      ],
      [
        'l03_tools_and_agents',
        'Tools and agents in Java',
        'B22',
        1,
        'Tool calling as a loop of typed messages: records for arguments, a registry of tools and an agent loop.',
        'A tool-calling agent in Java with records, annotations and a loop.',
        'The messages between the JVM and the model as a sequence that plays step by step.',
      ],
      [
        'l04_mcp_server',
        'An MCP server in Java',
        'B22',
        0,
        'What an MCP server is on the wire, and how to expose Java code as tools an MCP client can call.',
        'A minimal MCP server in Java and a client that calls it.',
        'Protocol messages between client and server.',
      ],
      [
        'l05_local_inference',
        'A model inside the JVM',
        'B22',
        0,
        'Running a small model inside the JVM: tensors, a forward pass and what a runtime does for you.',
        'A forward pass in plain Java, then the same model on a JVM inference runtime.',
        'The numbers flowing through the forward pass Java ran.',
      ],
    ],
  ),

  mod(
    'm15_ai_engineering',
    'AI engineering day to day',
    'The decisions around a model: which one, how to teach it your facts, how to change it safely, and how to keep it running.',
    [
      [
        'l01_choosing_a_model',
        'Choosing a model',
        'B11',
        0,
        'Compare models on your own task: right answers against time, memory and price.',
        'The same task run on several small open models, with time and memory.',
        'Models on a map of quality against cost, with your own limits.',
      ],
      [
        'l02_prompt_rag_or_fine_tune',
        'Prompt, RAG or fine-tune',
        'B09',
        0,
        'Three ways to make a model do your job, and what each one can and cannot fix.',
        'The same questions answered with a prompt, with retrieval and after fine-tuning.',
        'One question answered three ways, and what happens when a fact changes.',
      ],
      [
        'l03_changing_without_breaking',
        'Changing without breaking',
        'B06',
        0,
        'Change a prompt or a model and know what got worse before your users do.',
        'A regression gate over recorded answers, and a gradual release.',
        'Two versions compared case by case: a better average that breaks one kind of message.',
      ],
      [
        'l04_a_loop_that_runs_without_you',
        'A loop that runs without you',
        'B06',
        0,
        'How to let an agent work while nobody watches: what starts it, how it checks itself, when it asks, and how you switch it off.',
        'A loop that repairs a broken parser, checks itself and leaves the change for a person.',
        'One night of alarms: set the limits and see what the loop fixes, hands over or gets wrong.',
      ],
      [
        'l05_calls_that_hold',
        'Calls that hold',
        'B10',
        0,
        'What to do when a model is slow, busy or down, and how to know and limit what each task costs.',
        'Retries with a deadline, a pacer and a spending cap, and a simulated service that refuses calls.',
        'Forty calls against a busy service, a spending cap on 22 recorded agent tasks, and the bill of a night.',
      ],
      [
        'l06_from_laptop_to_production',
        'From laptop to production',
        'B14',
        0,
        'How a program that calls a model is tested, packaged, released and watched.',
        'Tests without a model, a container, a pipeline and live traces.',
        'Follow one change from an edit to real users, and break it at each gate.',
      ],
    ],
  ),
];

export const allLessons: LessonSpec[] = curriculum.flatMap((m) => m.lessons);

/** How many lessons the course has, without the optional ones. */
export const lessonCount = allLessons.filter((lesson) => !lesson.optional).length;

export function findModule(moduleId: string): ModuleSpec | undefined {
  return curriculum.find((m) => m.id === moduleId);
}

export function findLesson(lessonId: string): LessonSpec | undefined {
  return allLessons.find((l) => l.id === lessonId);
}

/** Two-digit module number shown in the course map: "m04_transformer" -> "04". */
export function moduleNumber(moduleId: string): string {
  return moduleId.slice(1, 3);
}

/** Position of a lesson inside its module, starting at 1. */
export function lessonNumber(lessonId: string): number {
  const m = findModule(lessonId.split('/')[0]);
  return m ? m.lessons.findIndex((l) => l.id === lessonId) + 1 : 0;
}
