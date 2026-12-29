/** Questions this lesson adds to the test at the end of module 9 (/generative-media/test/). */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'blurry-video',
    question:
      'A network trained with squared error predicts the next frame of traffic videos. Parked cars look sharp, but cars at a crossing dissolve. Why?',
    options: [
      'Moving cars have more pixels than parked ones',
      'A car at a crossing has several possible futures, and the network draws their average',
      'The network has not seen enough parked cars',
    ],
    answer: 1,
    explain:
      'The average of several sharp futures is a blur, and it has the lowest expected squared error. A model that samples one future stays sharp.',
  },
  {
    type: 'order',
    id: 'rollout-step',
    question: 'Put one step of a world model’s rollout in order.',
    items: [
      'Take the last frames, which may already be dreamed',
      'Add the action the player chose',
      'Predict the next frame',
      'Use the prediction as the newest frame of the next step',
    ],
    explain:
      'The loop closes on itself: after a few steps every input frame is one the model made up.',
  },
]);
