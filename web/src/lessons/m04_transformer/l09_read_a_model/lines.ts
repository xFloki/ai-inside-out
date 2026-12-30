/** What each line of a configuration file decides. Types and texts of the "config reader" piece. */
export const LESSON = 'm04_transformer/l09_read_a_model';

export type Part = 'token table' | 'positions' | 'attention' | 'mlp' | 'norms' | 'output table';

export interface ModelFile {
  id: string;
  repo: string;
  released: string;
  config: Record<string, string | number | boolean>;
  parts: Partial<Record<Part, number>>;
  total: number;
  in_file: number;
  left_over: { numbers: number; reason: string };
  used_per_token: number;
  cache_bytes_per_token: number;
}

export interface Qwen4Group {
  id: string;
  label: string;
  numbers: number;
  largest: { name: string; shape: number[]; count: number };
}

export interface Qwen4File {
  repo: string;
  released: string;
  config: Record<string, number>;
  groups: Qwen4Group[];
  total: number;
}

/** GPT-2's own names, translated to the ones every model uses now. */
const OLD_NAMES: Record<string, string> = {
  n_embd: 'hidden_size',
  n_layer: 'num_hidden_layers',
  n_head: 'num_attention_heads',
  n_positions: 'max_position_embeddings',
  activation_function: 'hidden_act',
  layer_norm_epsilon: 'rms_norm_eps',
};

export const modernName = (key: string) => OLD_NAMES[key] ?? key;

const n = (v: unknown) => Number(v).toLocaleString('en-US');

/** The parts of the drawing that a line has a say in. */
export function partsOf(key: string, config: ModelFile['config']): Part[] {
  const gpt2 = config.model_type === 'gpt2';
  switch (modernName(key)) {
    case 'vocab_size':
      return ['token table', 'output table'];
    case 'hidden_size':
    case 'torch_dtype':
      return ['token table', 'positions', 'attention', 'mlp', 'norms', 'output table'];
    case 'num_hidden_layers':
      return ['attention', 'mlp', 'norms'];
    case 'num_attention_heads':
    case 'num_key_value_heads':
    case 'attention_bias':
      return ['attention'];
    case 'head_dim':
      // Qwen3 normalizes queries and keys, so the head width sizes two norms as well.
      return String(config.model_type).startsWith('qwen3') ? ['attention', 'norms'] : ['attention'];
    case 'mlp_bias':
      return ['mlp'];
    case 'intermediate_size':
      return 'num_experts' in config ? [] : ['mlp'];
    case 'hidden_act':
    case 'num_experts':
    case 'num_experts_per_tok':
    case 'moe_intermediate_size':
      return ['mlp'];
    case 'rms_norm_eps':
      return ['norms'];
    case 'rope_theta':
    case 'no_rope_layer_interval':
      return ['attention'];
    case 'max_position_embeddings':
      return gpt2 ? ['positions'] : ['attention'];
    case 'tie_word_embeddings':
      return ['output table'];
    default:
      return [];
  }
}

/** One or two sentences on what the line decides, with the numbers of this model. */
export function explain(key: string, c: ModelFile['config']): string {
  const v = c[key];
  const gpt2 = c.model_type === 'gpt2';
  const heads = Number(c.num_attention_heads ?? c.n_head);
  const width = Number(c.hidden_size ?? c.n_embd);
  switch (modernName(key)) {
    case 'model_type':
      return 'The family. It picks the program that runs the weights, and with it every choice that has no line here.';
    case 'vocab_size':
      return `The tokenizer knows ${n(v)} tokens, so the token table has ${n(v)} rows.`;
    case 'hidden_size':
      return `Every token is a vector of ${n(v)} numbers on its way through the blocks. Almost every matrix has one side of this size.`;
    case 'num_hidden_layers':
      return `${n(v)} transformer blocks, one after another, all of the same shape.`;
    case 'num_attention_heads':
      return `${n(v)} query heads look at the text side by side in every block.`;
    case 'num_key_value_heads':
      return `Grouped-query attention: ${n(heads)} query heads share ${n(v)} key heads and ${n(v)} value heads. The KV cache is ${n(heads / Number(v))} times smaller than with one key head each.`;
    case 'head_dim':
      return `Each head works with ${n(v)} numbers. Together the query heads have ${n(heads * Number(v))}, ${heads * Number(v) === width ? 'exactly the width of the stream' : `more than the ${n(width)} of the stream`}. In this family it also sizes two small norms, for queries and keys.`;
    case 'attention_bias':
      return `No bias vectors beside the matrices for queries, keys, values and output. GPT-2 had them.`;
    case 'mlp_bias':
      return 'No bias vectors in the MLP either, so its matrices are all there is to count.';
    case 'intermediate_size':
      if ('num_experts' in c)
        return `The width of an ordinary MLP, ${n(v)}. No block of this model has one: all ${n(c.num_hidden_layers)} have experts, so nothing uses this line.`;
      return `The MLP is ${n(v)} numbers wide inside, ${(Number(v) / width).toFixed(1)} times the stream, and it needs three matrices of that size.`;
    case 'hidden_act':
      return gpt2
        ? 'The bend in the middle of the MLP. GELU, in a plain MLP with two matrices.'
        : 'SiLU is the bend. In these families it sits in the gate of a SwiGLU, an MLP with three matrices. The line itself does not say so.';
    case 'num_experts':
      return `The MLP of every block is ${n(v)} small MLPs, the experts. All of them have to be in memory.`;
    case 'num_experts_per_tok':
      return `A router sends each token to ${n(v)} of the ${n(c.num_experts)} experts. The rest do not work on it.`;
    case 'moe_intermediate_size':
      return `Each expert is ${n(v)} numbers wide inside, narrower than the stream.`;
    case 'rms_norm_eps':
      return gpt2
        ? 'A tiny number that keeps LayerNorm from dividing by zero. LayerNorm has a scale and a bias per dimension.'
        : 'A tiny number that keeps the norm from dividing by zero. Its name tells you more: this model uses RMSNorm.';
    case 'rope_theta':
      return `Rotary positions: queries and keys are turned by an angle that depends on the place. ${n(v)} sets how slowly the slowest pair turns. There is nothing to learn, so it adds no parameters.`;
    case 'no_rope_layer_interval':
      return `A habit of this family: every ${n(v)}th block leaves the rotation out. Few models have this line.`;
    case 'max_position_embeddings':
      return gpt2
        ? `At most ${n(v)} tokens. The model learned one vector for each place, so there is no place ${n(Number(v) + 1)}.`
        : `The longest text the file promises: ${n(v)} tokens. It adds no parameters, but the KV cache grows with every token.`;
    case 'tie_word_embeddings':
      return v
        ? 'Tied: the token table is used a second time, at the end, to score the next token. The output table is free.'
        : 'Not tied: the end of the model has an output table of its own, as large as the token table.';
    case 'torch_dtype':
      return 'Each number is stored in 2 bytes, so the size in gigabytes is twice the number of billions.';
    default:
      return '';
  }
}

/** What each group of Qwen4's weights is, told with the numbers of its own configuration. */
export function describe(
  group: string,
  c: Record<string, number>,
): { text: string; lines: string[] } {
  const blocks = c.num_hidden_layers;
  const sparse = blocks / c.full_attention_interval;
  switch (group) {
    case 'experts':
      return {
        text: `${n(c.num_experts)} experts in each of ${n(blocks)} blocks, three matrices each. A token visits ${n(c.num_experts_per_tok)} per block. The file stacks all the experts of a block, and two of their three matrices, into one tensor.`,
        lines: ['num_experts', 'num_experts_per_tok', 'moe_intermediate_size'],
      };
    case 'ngram':
      return {
        text: `Looked up, not multiplied: the last two or three tokens pick a few rows. There are ${n(c.heads_per_ngram)} tables for pairs and ${n(c.heads_per_ngram)} for triples, each of about ${n(c.ngram_vocab_size_base / 1e6)} million rows of 128 numbers. They are read once, near the start of the model, so they do not have to sit on the graphics card.`,
        lines: ['ngram_size', 'heads_per_ngram', 'ngram_vocab_size_base'],
      };
    case 'tables':
      return {
        text: `One row of ${n(c.hidden_size)} numbers per token, at the start and again at the end.`,
        lines: ['vocab_size', 'hidden_size'],
      };
    case 'linear':
      return {
        text: `In ${n(blocks - sparse)} of the ${n(blocks)} blocks, attention keeps a state of fixed size in place of a growing cache.`,
        lines: ['full_attention_interval'],
      };
    case 'sparse':
      return {
        text: `The other ${n(sparse)} blocks have keys and values, ${n(c.num_attention_heads)} query heads for ${n(c.num_key_value_heads)} key heads, and look at a selection of the text.`,
        lines: [
          'full_attention_interval',
          'num_attention_heads',
          'num_key_value_heads',
          'head_dim',
        ],
      };
    case 'mtp':
      return {
        text: 'A small extra block that guesses tokens ahead. The model checks them all in one go, so it writes faster and the answers do not depend on the guesses.',
        lines: ['mtp_num_hidden_layers'],
      };
    case 'vision':
      return { text: 'A separate transformer that turns an image into tokens.', lines: [] };
    default:
      return {
        text: `One expert that every token visits, the routers, the norms, and matrices that mix ${n(c.hc_count)} copies of the stream.`,
        lines: ['hc_count'],
      };
  }
}
