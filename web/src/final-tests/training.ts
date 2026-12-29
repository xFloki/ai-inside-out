/**
 * The final test "Training models": reading the curves of real runs that went wrong, then the
 * decisions around a training run. Questions with a `run` show that run of runs.json, recorded by
 * lessons/common/final_tests/export.py. What their texts claim is checked in
 * lessons/common/final_tests/test_final_tests.py, and the other numbers in final-tests.test.ts.
 */
import type { FinalQuestion } from './types';

export const training: FinalQuestion[] = [
  {
    lesson: 'm02_neural_networks/l04_training_in_practice',
    type: 'choice',
    id: 'run-flat',
    run: 'zero_init',
    question: 'The loss sits at 2.30 from step 0 and never leaves. What was changed in this run?',
    options: [
      'All weights start at zero',
      'There are only 40 training pictures',
      'The learning rate is 5 times too high',
      'The network has too many neurons',
    ],
    answer: 0,
    explain:
      'With every weight at zero, the hidden ReLU neurons output 0, and no gradient reaches any weight. Only the biases of the output can move. 2.30 is `ln 10`, the cost of giving each of the ten digits the same chance. Random starting weights let the gradient through, and make the neurons differ from each other.',
  },
  {
    lesson: 'm01_learning_from_data/l03_generalization',
    type: 'choice',
    id: 'run-gap',
    run: 'overfit',
    question:
      'The training loss goes to almost 0. The validation loss stops near 0.6 and then creeps up. What was changed in this run?',
    options: [
      'The learning rate is too low',
      'The labels are in random order',
      'There are only 40 training pictures instead of 1,000',
      'The weights start at zero',
    ],
    answer: 2,
    explain:
      'The network has learned its 40 pictures by heart: 100% right on those, about 80% on new ones. With 1,000 pictures the same network gets 97% on new ones. The growing gap between the two lines is overfitting. More data is the best cure here, and stopping early limits the damage.',
  },
  {
    lesson: 'm02_neural_networks/l04_training_in_practice',
    type: 'choice',
    id: 'run-jumps',
    run: 'lr_too_high',
    question:
      'The loss jumps up and down for 400 steps and then freezes at 2.3. What was changed in this run?',
    options: [
      'There are only 40 training pictures',
      'The learning rate is 5 times higher',
      'The learning rate is 600 times lower',
      'The validation pictures were also used for training',
    ],
    answer: 1,
    explain:
      'Every step overshoots, so the loss jumps instead of falling. In the end the jumps have thrown all 64 ReLU neurons to the side where they output 0 for every training picture. From there no gradient reaches their weights, so the run cannot recover. Lower the learning rate and start again: waiting does not help.',
  },
  {
    lesson: 'm02_neural_networks/l04_training_in_practice',
    type: 'choice',
    id: 'run-slow',
    run: 'lr_too_low',
    question:
      'Both lines fall together, almost straight, and after 600 steps the loss is still above 2.2. What do you try first?',
    options: [
      'Collect more pictures',
      'Add dropout',
      'Stop here, because the network has converged',
      'Raise the learning rate',
    ],
    answer: 3,
    explain:
      'The loss is going down steadily and has not leveled off, so the direction is right and the steps are tiny: this run used a learning rate 600 times lower than the healthy one. More data and dropout fight overfitting, and here there is almost no gap between the lines.',
  },
  {
    lesson: 'm01_learning_from_data/l03_generalization',
    type: 'choice',
    id: 'run-shuffled',
    run: 'shuffled_labels',
    question:
      'The training loss keeps falling, slowly. The validation loss climbs far above 2.3, and accuracy on new pictures stays near 10%, which is guessing. What was changed in this run?',
    options: [
      'The learning rate is too low',
      'Every training picture got the label of another, random picture',
      'The pictures come in order, all zeros first',
      'There are too many training pictures',
    ],
    answer: 1,
    explain:
      'Between a picture and a random label there is nothing to learn, so the only way down is to memorize. The network does, slowly, and becomes sure of answers that mean nothing. A real bug that does this: sorting the pictures and not the labels. Look at a few pictures next to their labels before you train.',
  },
  {
    lesson: 'm02_neural_networks/l04_training_in_practice',
    type: 'choice',
    id: 'run-saw',
    run: 'sorted_batches',
    question:
      'The loss does fall in the end, but it goes up and down in waves. The learning rate, the network and the pictures are those of the healthy run. What was changed?',
    options: [
      'The weights start at zero',
      'The labels are wrong',
      'The validation set is too small',
      'The batches are not random: all zeros come first, then all ones, and so on',
    ],
    answer: 3,
    explain:
      'While the network sees only sevens, it is pulled toward the answer “seven” and gets worse at the other digits. In the first pass it answers “seven” to almost everything. Each group pulls it in another direction. A random batch holds a bit of every digit, so its gradient points roughly where the whole training set would. Shuffle before you train.',
  },
  {
    lesson: 'm05_llms/l01_pretraining',
    type: 'number',
    id: 'how-many-epochs',
    question:
      'You train a GPT for 10,000 steps, with batches of 64 windows of 256 tokens. The training text has 40 million tokens. How many times does the model read the text, on average?',
    answer: 4.1,
    tolerance: 0.11,
    unit: 'times',
    explain:
      '10,000 × 64 × 256 = 163.84 million tokens, and 163.84 / 40 is about 4.1. It is a useful number to know before you start: the more often a model reads the same text, the more it can memorize, so watch the validation loss.',
  },
  {
    lesson: 'm05_llms/l03_fine_tuning_lora',
    type: 'number',
    id: 'adam-memory',
    question:
      'You fine-tune all of a model with 1 billion parameters, using Adam. For each parameter you keep its value, its gradient and the two running averages of Adam, at 4 bytes each. How many GB is that? (1 GB is a billion bytes.)',
    answer: 16,
    unit: 'GB',
    explain:
      'Four numbers of 4 bytes are 16 bytes per parameter. That is four times the 4 GB of the model itself, before the activations are counted. An adapter such as LoRA needs the last three only for the few numbers that it trains.',
  },
  {
    lesson: 'm05_llms/l01_pretraining',
    type: 'number',
    id: 'two-tokenizers',
    question:
      'Model A reads single characters and reports a loss of 1.5 nats per character. Model B reads tokens of 4 characters on average and reports 3.2 nats per token on the same text. What is the loss of model B per character?',
    answer: 0.8,
    tolerance: 0.005,
    unit: 'nats',
    explain:
      '3.2 / 4 = 0.8 nats per character, so B predicts this text better than A, although its number looks twice as bad. Losses can only be compared after you put them in the same unit, on the same text.',
  },
  {
    lesson: 'm01_learning_from_data/l03_generalization',
    type: 'choice',
    id: 'same-patient',
    question:
      'A model reads X-rays. There are several pictures of every patient, and the pictures were split at random into training and test. It scores 98% on the test and 74% on the patients of another hospital. What do you check first?',
    options: [
      'Whether the model is too small',
      'Whether the learning rate was too low',
      'Whether pictures of the same patient are on both sides of the split',
      'Whether the test set was too difficult',
    ],
    answer: 2,
    explain:
      'If a patient is on both sides, the model can recognize the person instead of the illness, and the test rewards it for that. Split by patient, not by picture. The other hospital may also have different machines, so test there too, but first make your own number honest.',
  },
  {
    lesson: 'm01_learning_from_data/l03_generalization',
    type: 'choice',
    id: 'which-checkpoint',
    question:
      'You saved the model after every epoch. The validation losses are 1.90, 1.40, 1.21, 1.15, 1.18, 1.26 and 1.41. The training loss fell all the way. Which model do you keep?',
    options: ['Epoch 3', 'Epoch 4', 'Epoch 6', 'Epoch 7, because its training loss is the lowest'],
    answer: 1,
    explain:
      'Validation loss is lowest at epoch 4. After that the model gets better only at the data it has already seen. Keeping the best checkpoint is called early stopping, and it costs nothing but disk space. For the number you publish, use a test set, because the validation set has now helped you choose.',
  },
  {
    lesson: 'm02_neural_networks/l04_training_in_practice',
    type: 'choice',
    id: 'dropout-gap',
    question:
      'With dropout on, the loss printed during training is higher than the validation loss for the whole run. Both are computed correctly. How can that be?',
    options: [
      'The training loss is measured with neurons switched off, and the validation loss with all of them',
      'The model has overfitted the validation set',
      'The learning rate is negative',
      'It cannot be: the training loss is always the lower one',
    ],
    answer: 0,
    explain:
      'During training the network works with a random part of itself missing. For validation dropout is switched off, so the full network answers. To compare the two fairly, measure the training loss once more with dropout off.',
  },
  {
    lesson: 'm01_learning_from_data/l03_generalization',
    type: 'choice',
    id: 'sixteen-examples',
    question:
      'Before a long run you try to train your large network on only 16 examples, with correct labels. After thousands of steps it still gets half of them wrong. What does that tell you?',
    options: [
      'Something is broken: the data, the loss, the gradients or the learning rate',
      'It needs more data, so start the long run',
      'It generalizes well, because it refuses to memorize',
      'Nothing, because 16 examples are too few to say anything',
    ],
    answer: 0,
    explain:
      'A large network should have no trouble learning 16 examples by heart. If it cannot do that, more data and more hours will not help. This test takes a minute and finds many bugs before they cost you a night.',
  },
  {
    lesson: 'm05_llms/l03_fine_tuning_lora',
    type: 'choice',
    id: 'two-thousand-tickets',
    question:
      'A company has 2,000 answered support tickets. It wants a model that writes replies in the same style. Prompting with examples came close, but not close enough. What is the sensible next step?',
    options: [
      'Pretrain a language model from scratch on the 2,000 tickets',
      'Train a new tokenizer on the tickets and swap it into an existing model',
      'Fine-tune an existing model on the tickets, for example with LoRA',
      'Raise the temperature until the style fits',
    ],
    answer: 2,
    explain:
      'A model trained on 2,000 tickets alone would hardly learn the language. An existing model already has it, and only the style is missing. Swapping the tokenizer would make almost every token id mean something else. Keep some tickets aside to check that the tuned model is really better than the prompt.',
  },
  {
    lesson: 'm05_llms/l04_learning_from_feedback',
    type: 'choice',
    id: 'examples-or-pairs',
    question:
      'You have 500 questions, each with one excellent answer written by an expert, and no comparisons between answers. Which training fits this data as it is?',
    options: [
      'DPO, because the answers are excellent',
      'A reward model, because experts are reliable',
      'Q-learning, with one state per question',
      'Supervised fine-tuning on the 500 answers',
    ],
    answer: 3,
    explain:
      'One good answer per question is a set of examples to imitate, and that is supervised fine-tuning. DPO and reward models learn from pairs: this answer is better than that one. To use them you would first have to collect a second, worse answer for every question.',
  },
  {
    lesson: 'm10_reinforcement_learning/l02_policy_gradients',
    type: 'choice',
    id: 'moving-data',
    question:
      'In a reinforcement learning run without any bug, the score climbs, collapses for a while and climbs again. In supervised learning the same optimizer gives a much calmer curve. What is different?',
    options: [
      'Reinforcement learning cannot use mini-batches',
      'The agent makes its own data, so one bad update also spoils the data of the next ones',
      'Rewards are integers, and labels are not',
      'The network of an agent has no loss',
    ],
    answer: 1,
    explain:
      'In supervised learning the examples stay the same whatever the model does. An agent that starts to play badly also starts to see bad games, and it has to learn from those. Single games are noisy hints as well. That is why these runs are repeated with several random seeds before anyone draws a conclusion.',
  },
];
