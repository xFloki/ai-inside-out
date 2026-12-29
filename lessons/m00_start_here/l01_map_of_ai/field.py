"""The map of the field as data: four nested rings, their landmarks, and a timeline.

This lesson has no algorithm to implement, so its "code" is the content of the map itself,
kept here where it can be tested (dates in order, every link pointing at a real lesson) and
exported for the interactive page like any other lesson's data.

    uv run python -m lessons.m00_start_here.l01_map_of_ai.field
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Ring:
    """One of the nested fields. `parent` is the ring that contains it."""

    id: str
    name: str
    parent: str | None
    definition: str
    how_it_works: str
    examples: tuple[str, ...]
    modules: tuple[str, ...] = ()  # course modules that live mostly in this ring


@dataclass(frozen=True)
class Landmark:
    """A family of techniques or systems, placed in the innermost ring that contains it."""

    id: str
    name: str
    ring: str
    what: str
    lesson: str | None = None  # where the course teaches it


@dataclass(frozen=True)
class Milestone:
    """A turning point. `source` names the paper or event so that it can be checked."""

    year: int
    title: str
    what: str
    why: str
    ring: str
    source: str
    major: bool = False  # gets a star in the printout of this module
    lessons: tuple[str, ...] = field(default=())


RINGS = (
    Ring(
        id="ai",
        name="Artificial intelligence",
        parent=None,
        definition="Any technique that makes a machine do something we would call intelligent "
        "if a person did it.",
        how_it_works="The widest box includes systems with no learning at all: a person writes "
        "the rules or the search procedure, and the machine follows them quickly.",
        examples=("chess engines that search moves", "expert systems", "route planners"),
    ),
    Ring(
        id="ml",
        name="Machine learning",
        parent="ai",
        definition="Programs that get better at a task by learning from examples instead of "
        "being given the rules.",
        how_it_works="A person chooses a model with adjustable numbers and what to measure in "
        "the data. An algorithm adjusts the numbers until the model fits the examples.",
        examples=("spam filters", "credit scoring", "recommendations", "demand forecasts"),
        modules=("m01_learning_from_data", "m10_reinforcement_learning"),
    ),
    Ring(
        id="dl",
        name="Deep learning",
        parent="ml",
        definition="Machine learning with neural networks of many layers, which learn their own "
        "features from raw data.",
        how_it_works="Nobody decides what to measure. Each layer turns its input into a slightly "
        "more useful description, and all layers are trained together.",
        examples=("image recognition", "speech recognition", "machine translation", "AlphaGo"),
        modules=("m02_neural_networks", "m03_text_to_numbers", "m04_transformer"),
    ),
    Ring(
        id="genai",
        name="Generative AI",
        parent="dl",
        definition="Deep learning models that produce new content (text, images, audio, code) "
        "instead of a label or a number.",
        how_it_works="The model learns what the data looks like well enough to produce more of "
        "it: the next word of a text, or an image that matches a description.",
        examples=("chat assistants", "image generators", "code completion", "voice synthesis"),
        modules=(
            "m05_llms",
            "m06_working_with_llms",
            "m07_rag",
            "m08_agents",
            "m09_generative_media",
        ),
    ),
)

LANDMARKS = (
    Landmark(
        "search",
        "Search and planning",
        "ai",
        "Try possible futures and keep the best one. How Deep Blue played chess.",
        "m10_reinforcement_learning/l03_search_and_self_play",
    ),
    Landmark(
        "expert_systems",
        "Expert systems",
        "ai",
        "Thousands of if-then rules written down by specialists.",
    ),
    Landmark(
        "linear_models",
        "Linear models",
        "ml",
        "A weighted sum of the inputs: linear and logistic regression.",
        "m01_learning_from_data/l01_linear_regression",
    ),
    Landmark(
        "trees",
        "Trees and clustering",
        "ml",
        "Decision trees, random forests, k-means. On tables of data, tree ensembles are hard to beat.",
        "m01_learning_from_data/l04_classic_algorithms",
    ),
    Landmark(
        "rl",
        "Reinforcement learning",
        "ml",
        "Learning from reward by trial and error. With deep networks it reaches into the next box.",
        "m10_reinforcement_learning/l01_q_learning",
    ),
    Landmark(
        "neural_networks",
        "Neural networks",
        "dl",
        "Layers of simple units trained with backpropagation.",
        "m02_neural_networks/l02_mlp",
    ),
    Landmark(
        "cnn",
        "Convolutional networks",
        "dl",
        "Networks that slide small filters over an image. They started the deep learning boom.",
        "m02_neural_networks/l05_cnn",
    ),
    Landmark(
        "embeddings",
        "Embeddings",
        "dl",
        "Words, sentences and images turned into vectors, so that close in meaning is close in space.",
        "m03_text_to_numbers/l02_word_embeddings",
    ),
    Landmark(
        "transformer",
        "Transformers",
        "dl",
        "The architecture behind almost every current language model, built on attention.",
        "m04_transformer/l02_self_attention",
    ),
    Landmark(
        "llm",
        "Large language models",
        "genai",
        "Transformers trained on a large part of the written internet to predict the next piece of a text.",
        "m05_llms/l01_pretraining",
    ),
    Landmark(
        "diffusion",
        "Diffusion models",
        "genai",
        "Models that learn to remove noise, and generate images by starting from pure noise.",
        "m09_generative_media/l03_diffusion",
    ),
    Landmark(
        "rag",
        "Retrieval-augmented generation",
        "genai",
        "A system around a language model that looks things up before it answers.",
        "m07_rag/l01_rag_from_scratch",
    ),
    Landmark(
        "agents",
        "Agents",
        "genai",
        "A language model in a loop: it decides on an action, uses a tool, reads the result, repeats.",
        "m08_agents/l01_agent_loop",
    ),
)

MILESTONES = (
    Milestone(
        1943,
        "A neuron in mathematics",
        "Warren McCulloch and Walter Pitts describe a simplified neuron as a unit that adds up "
        "its inputs and fires above a threshold.",
        "Every artificial neural network since is built from descendants of this unit.",
        "ai",
        'McCulloch and Pitts, "A Logical Calculus of the Ideas Immanent in Nervous Activity" (1943)',
        lessons=("m02_neural_networks/l01_neuron",),
    ),
    Milestone(
        1950,
        "Can machines think?",
        "Alan Turing proposes judging a machine by its conversation: the imitation game.",
        "It set a goal for the field before the field had a name.",
        "ai",
        'Turing, "Computing Machinery and Intelligence" (1950)',
    ),
    Milestone(
        1956,
        "The field gets its name",
        "A summer workshop at Dartmouth College gathers the first researchers under the name "
        '"artificial intelligence".',
        "Early work was mostly logic and search: intelligence written down as rules.",
        "ai",
        "Dartmouth Summer Research Project on Artificial Intelligence (1956)",
        major=True,
    ),
    Milestone(
        1958,
        "The perceptron",
        "Frank Rosenblatt describes, and then builds, a machine that learns the weights of a "
        "single neuron from examples.",
        "The first widely known machine that learned from examples, and the start of the "
        "machine learning box.",
        "ml",
        'Rosenblatt, "The Perceptron: A Probabilistic Model for Information Storage and '
        'Organization in the Brain" (1958)',
        major=True,
        lessons=("m02_neural_networks/l01_neuron",),
    ),
    Milestone(
        1969,
        "The limits of one layer",
        "Marvin Minsky and Seymour Papert prove that a single-layer perceptron cannot learn "
        "simple patterns such as XOR.",
        "Interest and funding for neural networks faded for more than a decade.",
        "ml",
        'Minsky and Papert, "Perceptrons" (1969)',
        lessons=("m02_neural_networks/l02_mlp",),
    ),
    Milestone(
        1986,
        "Backpropagation",
        "David Rumelhart, Geoffrey Hinton and Ronald Williams show how to train networks with "
        "hidden layers by sending the error backwards.",
        "Networks of several layers became trainable. It is still how every neural network is trained.",
        "dl",
        'Rumelhart, Hinton and Williams, "Learning representations by back-propagating errors" '
        "(1986)",
        major=True,
        lessons=("m02_neural_networks/l03_backprop",),
    ),
    Milestone(
        1989,
        "A network reads handwriting",
        "Yann LeCun and colleagues train a convolutional network to read handwritten zip codes.",
        "An early network with several learned layers, trained on real mail, long before the hardware "
        "for large ones existed.",
        "dl",
        'LeCun et al., "Backpropagation Applied to Handwritten Zip Code Recognition" (1989)',
        lessons=("m02_neural_networks/l05_cnn",),
    ),
    Milestone(
        1997,
        "Deep Blue beats Kasparov",
        "IBM's chess computer defeats the world champion in a six-game match.",
        "A triumph of fast search guided by an evaluation function that people designed, not "
        "of learning.",
        "ai",
        "Deep Blue versus Garry Kasparov, rematch of May 1997",
        lessons=("m10_reinforcement_learning/l03_search_and_self_play",),
    ),
    Milestone(
        1997,
        "Long short-term memory",
        "Sepp Hochreiter and Jürgen Schmidhuber design a recurrent network that can remember "
        "across long sequences.",
        "LSTMs carried speech recognition and translation until transformers arrived.",
        "dl",
        'Hochreiter and Schmidhuber, "Long Short-Term Memory" (1997)',
        lessons=("m02_neural_networks/l06_sequences",),
    ),
    Milestone(
        2012,
        "AlexNet",
        "A deep convolutional network trained on graphics cards wins the ImageNet competition "
        "with a top-5 error of 15.3%, against 26.2% for the runner-up. Top-5 error counts how "
        "often the right label is missing from the five best guesses.",
        "The gap was too large to ignore. Within a few years most of the field had moved to "
        "deep learning.",
        "dl",
        'Krizhevsky, Sutskever and Hinton, "ImageNet Classification with Deep Convolutional '
        'Neural Networks" (2012)',
        major=True,
        lessons=("m02_neural_networks/l05_cnn",),
    ),
    Milestone(
        2013,
        "Words become vectors",
        "word2vec learns a vector for every word from raw text, and directions between vectors "
        "turn out to carry meaning.",
        "Embeddings became the standard way to feed language to a network.",
        "dl",
        'Mikolov et al., "Efficient Estimation of Word Representations in Vector Space" (2013)',
        lessons=("m03_text_to_numbers/l02_word_embeddings",),
    ),
    Milestone(
        2014,
        "Networks that generate",
        "Generative adversarial networks train a generator against a critic and produce "
        "convincing images. The same year, attention is introduced for translation.",
        "The first widely used deep generative models, and the idea the transformer is built on.",
        "genai",
        'Goodfellow et al., "Generative Adversarial Nets" (2014); Bahdanau, Cho and Bengio, '
        '"Neural Machine Translation by Jointly Learning to Align and Translate" (2014)',
        lessons=("m09_generative_media/l02_gans", "m04_transformer/l01_attention_intuition"),
    ),
    Milestone(
        2016,
        "AlphaGo",
        "DeepMind's program beats Lee Sedol, one of the strongest Go players, four games to one.",
        "Deep networks combined with search and reinforcement learning mastered a game that "
        "experts expected to hold out for another decade.",
        "dl",
        "AlphaGo versus Lee Sedol, Seoul, March 2016",
        lessons=("m10_reinforcement_learning/l03_search_and_self_play",),
    ),
    Milestone(
        2017,
        "The transformer",
        "A team at Google replaces recurrence with attention alone, so that a whole sequence "
        "is processed in parallel.",
        "The architecture scaled with data and hardware like nothing before it. Almost every "
        "current language model is a transformer.",
        "dl",
        'Vaswani et al., "Attention Is All You Need" (2017)',
        major=True,
        lessons=("m04_transformer/l02_self_attention", "m04_transformer/l04_transformer_block"),
    ),
    Milestone(
        2018,
        "Pretrain, then adapt",
        "GPT and BERT are trained on large amounts of unlabeled text and then adapted to many "
        "tasks with little extra data.",
        "One general model replaced a separate model for every task.",
        "genai",
        'Radford et al., "Improving Language Understanding by Generative Pre-Training" (2018); '
        'Devlin et al., "BERT: Pre-training of Deep Bidirectional Transformers for Language '
        'Understanding" (2018)',
        lessons=("m05_llms/l01_pretraining",),
    ),
    Milestone(
        2020,
        "Scale changes behavior",
        "GPT-3, with 175 billion parameters, performs new tasks from a few examples written in "
        "its prompt. The same year, diffusion models start to produce high-quality images "
        "and retrieval-augmented generation gets its name.",
        "The prompt became the way to program a model.",
        "genai",
        'Brown et al., "Language Models are Few-Shot Learners" (2020); Ho, Jain and Abbeel, '
        '"Denoising Diffusion Probabilistic Models" (2020); Lewis et al., "Retrieval-Augmented '
        'Generation for Knowledge-Intensive NLP Tasks" (2020)',
        lessons=(
            "m06_working_with_llms/l01_prompting",
            "m09_generative_media/l03_diffusion",
            "m07_rag/l01_rag_from_scratch",
        ),
    ),
    Milestone(
        2022,
        "Generative AI reaches everyone",
        "Stable Diffusion is released with open weights in August, and ChatGPT opens to the "
        "public on 30 November.",
        "Generating images and text went from research demos to tools used by millions of people.",
        "genai",
        "Stable Diffusion public release (Stability AI, August 2022); ChatGPT launch (OpenAI, "
        "30 November 2022)",
        major=True,
        lessons=("m05_llms/l02_base_to_chat", "m09_generative_media/l04_latent_diffusion"),
    ),
    Milestone(
        2023,
        "Models learn to use tools",
        "Language model APIs add tool calling: the model can ask the program around it to run "
        "a function and gets the result back. The ReAct pattern of reasoning and acting in a "
        "loop, published in 2022, becomes the basis of agents.",
        "A model that can act is no longer limited to what it memorized in training.",
        "genai",
        'Yao et al., "ReAct: Synergizing Reasoning and Acting in Language Models" (2022); '
        "function calling in the OpenAI API (June 2023)",
        lessons=("m06_working_with_llms/l04_tool_use", "m08_agents/l01_agent_loop"),
    ),
    Milestone(
        2024,
        "Agents get a common plug",
        "Anthropic publishes the Model Context Protocol, an open standard for connecting models "
        "to tools and data. The Nobel Prize in Physics goes to two pioneers of neural networks, "
        "and half of the Chemistry prize to AlphaFold, a network that predicts the shape of "
        "proteins.",
        "A tool written once now works with any model that speaks the protocol, and the "
        "science behind all of this is recognized far outside computing.",
        "genai",
        "Model Context Protocol announcement (Anthropic, 25 November 2024); Nobel Prize in "
        "Physics 2024 (Hopfield, Hinton); Nobel Prize in Chemistry 2024 (Baker, Hassabis, Jumper)",
        lessons=("m08_agents/l02_mcp",),
    ),
    Milestone(
        2025,
        "Agents go to work",
        "Coding agents ship as products: in May, OpenAI launches Codex and Anthropic makes "
        "Claude Code generally available. They plan, edit files, run commands and check their "
        "own results, for minutes or hours at a time. In December the Model Context Protocol "
        "moves to a foundation under the Linux Foundation.",
        "The unit of work given to a model grew from one answer to a whole task. This course "
        "was built that way.",
        "genai",
        "OpenAI Codex launch (16 May 2025); Claude Code general availability (Anthropic, May "
        "2025); Model Context Protocol donated to the Agentic AI Foundation (9 December 2025)",
        major=True,
        lessons=("m08_agents/l01_agent_loop", "m08_agents/l06_coding_and_computer_use"),
    ),
)

# Two periods when funding and interest collapsed. Historians give slightly different dates.
WINTERS = (
    {"name": "First AI winter", "start": 1974, "end": 1980},
    {"name": "Second AI winter", "start": 1987, "end": 1993},
)


def ring_path(ring_id: str) -> list[str]:
    """Ring ids from the outermost ring down to `ring_id`: ring_path("dl") == ["ai", "ml", "dl"]."""
    by_id = {ring.id: ring for ring in RINGS}
    path = []
    current: str | None = ring_id
    while current is not None:
        path.append(current)
        current = by_id[current].parent
    return path[::-1]


def main() -> None:
    for ring in RINGS:
        depth = len(ring_path(ring.id)) - 1
        print(f"{'  ' * depth}{ring.name}: {ring.definition}")
        for landmark in LANDMARKS:
            if landmark.ring == ring.id:
                print(f"{'  ' * depth}  - {landmark.name}")
    print()
    for milestone in MILESTONES:
        star = "*" if milestone.major else " "
        print(f"{milestone.year} {star} {milestone.title}")


if __name__ == "__main__":
    main()
