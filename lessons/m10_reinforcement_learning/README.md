# Module 10: Reinforcement learning

Learning from a score instead of from examples. Each lesson has runnable code here and an
interactive page on the site.

| Lesson                                                | What you build                                                         | Page                                                                                                            |
| ----------------------------------------------------- | ---------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| [l01_q_learning](l01_q_learning/)                     | An agent that learns a dungeon with a table of 160 numbers             | [Q-learning](https://xfloki.github.io/ai-inside-out/reinforcement-learning/q-learning/)                         |
| [l02_policy_gradients](l02_policy_gradients/)         | A cart that learns to balance a pole with five numbers, and its critic | [Policy gradients](https://xfloki.github.io/ai-inside-out/reinforcement-learning/policy-gradients/)             |
| [l03_search_and_self_play](l03_search_and_self_play/) | Tree search for tic-tac-toe, and a player that only ever met itself    | [Search and self-play](https://xfloki.github.io/ai-inside-out/reinforcement-learning/search-and-self-play/)     |
| [l04_write_a_reward](l04_write_a_reward/) | Reward hacking, GRPO and environments, with a reward you write yourself. | [Write a reward](https://xfloki.github.io/ai-inside-out/reinforcement-learning/write-a-reward/) |

The first three lessons are three answers to one question: how do you improve when nobody shows you the
right move? You can learn what each move is worth (values), make the moves that worked more likely
(policies), or look ahead before you move (search). The third puts them together, the way
AlphaGo did. The fourth trains a small language model with a reward you write, and shows how it cheats.

```bash
uv run pytest lessons/m10_reinforcement_learning      # every test of the module, a few seconds
```
