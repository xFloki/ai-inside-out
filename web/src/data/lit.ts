import type { FlatKind } from '@/components/landing/plates';
import { PLATE_NAMES } from '@/components/landing/plates';

/**
 * Which plates of the opened model each lesson is about, for the small drawing in its header.
 * Name one to three: what the lesson explains, not everything it touches. A lesson that is not
 * listed lights the whole model.
 */
const LIT: Record<string, readonly FlatKind[]> = {
  'm00_start_here/l02_math_you_need': ['vector', 'grad', 'prob'],
  'm00_start_here/l04_math_in_depth': ['param', 'grad', 'prob'],
  'm00_start_here/l03_python_for_java': ['vector', 'grad'],
  'm01_learning_from_data/l01_linear_regression': ['param', 'grad'],
  'm01_learning_from_data/l02_classification': ['prob', 'grad'],
  'm01_learning_from_data/l03_generalization': ['param', 'grad'],
  'm01_learning_from_data/l05_classic_algorithms': ['param', 'prob'],
  'm01_learning_from_data/l04_judging_a_detector': ['prob'],
  'm02_neural_networks/l01_neuron': ['param'],
  'm02_neural_networks/l02_mlp': ['vector', 'param'],
  'm02_neural_networks/l03_backprop': ['param', 'grad'],
  'm02_neural_networks/l04_training_in_practice': ['param', 'grad'],
  'm02_neural_networks/l05_cnn': ['vector', 'param'],
  'm02_neural_networks/l06_sequences': ['token', 'vector'],
  'm03_text_to_numbers/l01_tokenization': ['token'],
  'm03_text_to_numbers/l02_word_embeddings': ['token', 'vector'],
  'm03_text_to_numbers/l03_sentence_embeddings': ['token', 'vector'],
  'm03_text_to_numbers/l04_embeddings_in_practice': ['vector'],
  'm04_transformer/l01_attention_intuition': ['attention'],
  'm04_transformer/l02_self_attention': ['vector', 'attention'],
  'm04_transformer/l03_position': ['vector', 'attention'],
  'm04_transformer/l04_transformer_block': ['vector', 'attention', 'param'],
  'm04_transformer/l06_generation': ['token', 'prob'],
  'm04_transformer/l08_modern_variants': ['attention', 'param'],
  'm04_transformer/l09_read_a_model': ['param'],
  'm05_llms/l01_pretraining': ['token', 'prob', 'grad'],
  'm05_llms/l03_base_to_chat': ['token', 'prob'],
  'm05_llms/l04_fine_tuning_lora': ['param', 'grad'],
  'm05_llms/l05_learning_from_feedback': ['prob', 'grad'],
  'm05_llms/l06_reasoning': ['token', 'prob'],
  'm05_llms/l07_efficient_inference': ['attention', 'param'],
  'm05_llms/l08_evaluation': ['prob'],
  'm05_llms/l09_interpretability': ['vector'],
  'm05_llms/l10_learning_from_the_prompt': ['token', 'attention'],
  'm05_llms/l02_scaling': ['grad', 'param'],
  'm06_working_with_llms/l01_prompting': ['token', 'prob'],
  'm06_working_with_llms/l02_structured_output': ['token', 'prob'],
  'm06_working_with_llms/l04_context_engineering': ['token'],
  'm06_working_with_llms/l03_tool_use': ['token', 'tool'],
  'm06_working_with_llms/l05_prompting_claude': ['token', 'prob'],
  'm06_working_with_llms/l06_asking_a_database': ['tool', 'token'],
  'm07_rag/l01_rag_from_scratch': ['token', 'vector'],
  'm07_rag/l03_chunking': ['token', 'vector'],
  'm07_rag/l04_vector_search': ['vector'],
  'm07_rag/l05_hybrid_and_rerank': ['token', 'vector'],
  'm07_rag/l06_advanced_rag': ['vector', 'tool'],
  'm07_rag/l07_evaluating_rag': ['prob'],
  'm07_rag/l02_text_from_files': ['token'],
  'm07_rag/l08_vector_database_in_use': ['vector'],
  'm07_rag/l09_knowing_when_not_to_answer': ['prob'],
  'm07_rag/l10_graph_rag': ['vector', 'token'],
  'm08_agents/l01_agent_loop': ['tool'],
  'm08_agents/l02_mcp': ['tool'],
  'm08_agents/l03_memory': ['token', 'tool'],
  'm08_agents/l04_patterns': ['tool'],
  'm08_agents/l05_multi_agent': ['tool'],
  'm08_agents/l06_coding_and_computer_use': ['tool'],
  'm08_agents/l07_agent_safety': ['tool'],
  'm08_agents/l08_agent_graphs': ['tool'],
  'm08_agents/l09_harness_and_loops': ['tool'],
  'm08_agents/l10_many_tools_and_remote_servers': ['tool'],
  'm09_generative_media/l01_autoencoders_vae': ['vector', 'grad'],
  'm09_generative_media/l02_gans': ['param', 'grad'],
  'm09_generative_media/l03_diffusion': ['prob', 'grad'],
  'm09_generative_media/l04_latent_diffusion': ['vector', 'prob'],
  'm09_generative_media/l05_vision_language': ['token', 'vector'],
  'm09_generative_media/l06_audio': ['token', 'vector'],
  'm09_generative_media/l07_video_and_world_models': ['token', 'prob'],
  'm10_reinforcement_learning/l01_q_learning': ['prob', 'tool'],
  'm10_reinforcement_learning/l02_policy_gradients': ['prob', 'grad'],
  'm10_reinforcement_learning/l03_search_and_self_play': ['prob', 'tool'],
  'm10_reinforcement_learning/l04_write_a_reward': ['prob', 'grad'],
  'm11_beyond_transformers/l01_state_space_and_hybrids': ['vector', 'param'],
  'm11_beyond_transformers/l02_text_diffusion': ['token', 'prob'],
  'm12_production_and_responsibility/l01_serving': ['token', 'prob'],
  'm12_production_and_responsibility/l02_observability_and_guardrails': ['prob', 'tool'],
  'm12_production_and_responsibility/l03_security': ['token', 'tool'],
  'm12_production_and_responsibility/l04_limits_and_safety': ['vector', 'prob'],
  'm13_capstones/c01_chat_with_your_documents': ['token', 'vector'],
  'm13_capstones/c02_research_agent': ['tool'],
  'm13_capstones/c04_semantic_image_search': ['vector'],
  'm13_capstones/c05_secret_word': ['token', 'tool'],
  'm14_java_ai/l01_calling_models': ['token', 'prob'],
  'm14_java_ai/l02_embeddings_and_rag': ['token', 'vector'],
  'm14_java_ai/l03_tools_and_agents': ['tool'],
  'm14_java_ai/l04_mcp_server': ['tool'],
  'm14_java_ai/l05_local_inference': ['param', 'prob'],
  'm15_ai_engineering/l01_choosing_a_model': ['prob'],
  'm15_ai_engineering/l02_prompt_rag_or_fine_tune': ['param', 'token', 'vector'],
  'm15_ai_engineering/l03_changing_without_breaking': ['prob'],
  'm15_ai_engineering/l04_a_loop_that_runs_without_you': ['tool'],
  'm15_ai_engineering/l05_calls_that_hold': ['tool'],
  'm15_ai_engineering/l06_from_laptop_to_production': ['tool'],
};

const ALL = Object.keys(PLATE_NAMES) as FlatKind[];

export function litPlates(lessonId: string): readonly FlatKind[] {
  return LIT[lessonId] ?? ALL;
}

/** The plate a lesson is mostly about, where it is not the first of its list. */
const MAIN: Record<string, FlatKind> = {
  'm01_learning_from_data/l01_linear_regression': 'grad',
  'm01_learning_from_data/l03_generalization': 'grad',
  'm02_neural_networks/l02_mlp': 'param',
  'm02_neural_networks/l03_backprop': 'grad',
  'm02_neural_networks/l04_training_in_practice': 'grad',
  'm02_neural_networks/l05_cnn': 'param',
  'm02_neural_networks/l06_sequences': 'vector',
  'm03_text_to_numbers/l02_word_embeddings': 'vector',
  'm03_text_to_numbers/l03_sentence_embeddings': 'vector',
  'm04_transformer/l02_self_attention': 'attention',
  'm04_transformer/l04_transformer_block': 'attention',
  'm04_transformer/l06_generation': 'prob',
  'm05_llms/l01_pretraining': 'grad',
  'm06_working_with_llms/l02_structured_output': 'prob',
  'm06_working_with_llms/l03_tool_use': 'tool',
  'm07_rag/l01_rag_from_scratch': 'vector',
  'm07_rag/l05_hybrid_and_rerank': 'vector',
  'm08_agents/l03_memory': 'tool',
  'm09_generative_media/l02_gans': 'grad',
  'm09_generative_media/l05_vision_language': 'vector',
  'm10_reinforcement_learning/l03_search_and_self_play': 'tool',
  'm12_production_and_responsibility/l02_observability_and_guardrails': 'tool',
  'm12_production_and_responsibility/l03_security': 'tool',
  'm12_production_and_responsibility/l04_limits_and_safety': 'prob',
  'm13_capstones/c01_chat_with_your_documents': 'vector',
  'm13_capstones/c05_secret_word': 'tool',
  'm14_java_ai/l02_embeddings_and_rag': 'vector',
};

/** One plate for a lesson's lamp in the course tree. None if it is about the whole model. */
export function mainPlate(lessonId: string): FlatKind | undefined {
  return MAIN[lessonId] ?? LIT[lessonId]?.[0];
}

/** "Weights and loss", for the line under the drawing. */
export function litLabel(kinds: readonly FlatKind[]): string {
  if (kinds.length === ALL.length) return 'The whole model';
  const names = kinds.map((kind) => PLATE_NAMES[kind].toLowerCase());
  const text = new Intl.ListFormat('en-US').format(names);
  return text[0].toUpperCase() + text.slice(1);
}
