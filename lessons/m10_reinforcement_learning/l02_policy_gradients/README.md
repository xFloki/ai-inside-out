# Policy gradients

Module 10, lesson 2 · [Read it on the site](https://xfloki.github.io/ai-inside-out/reinforcement-learning/policy-gradients/)

A cart learns to keep a pole upright with a policy of five numbers. You build three training
methods, each fixing a weakness of the one before: REINFORCE, REINFORCE with a baseline, and
actor-critic.

## What is here

| File                       | What it does                                                                              |
| -------------------------- | ----------------------------------------------------------------------------------------- |
| `cart_pole.py`             | The physics of the cart and the pole, with the constants of Gymnasium's CartPole.         |
| `policy_gradients.py`      | The policy, its gradient, the critic and the three training methods. Start here.          |
| `with_pytorch.py`          | The same update as a PyTorch loss, and a deeper policy.                                   |
| `demo.py`                  | Prints the run below.                                                                     |
| `export.py`                | Trains 60 agents and writes `policies.json` and `curves.json` for the interactive page.   |
| `test_policy_gradients.py` | The physics by hand, gradients against finite differences, agreement with PyTorch.        |

## Run it

From the repository root:

```bash
uv run python -m lessons.m10_reinforcement_learning.l02_policy_gradients.demo     # three agents learn
uv run python -m lessons.m10_reinforcement_learning.l02_policy_gradients.export   # regenerate the page's data
uv run pytest lessons/m10_reinforcement_learning/l02_policy_gradients             # tests
```

On a laptop CPU the demo takes about ten seconds and the export about half a minute on four cores.
Nothing is downloaded.

Expected output of the demo:

```text
Average moves survived (500 is a perfect game)
     games   REINFORCE    baseline  actor-critic
    1-50            23          24            92
   51-100           30         118           173
  101-150           90         344           324
  151-200          126         271           454
  201-250          113         377           495
  251-300          143         357           500
  301-350          160         407           500
  351-400          134         486           500

The five numbers of the actor-critic policy after 400 games:
       position    1.64
          speed   -3.44
          angle   26.26
  angular speed   21.20
       constant    0.03
```

## How it works

The policy is one neuron with a sigmoid: it reads four measurements and gives the probability of
pushing right. All three methods use the same nudge, "make this action more likely", and differ in
what they multiply it by:

| Method       | The nudge is scaled by                                          | Agents that master it (of 20) |
| ------------ | --------------------------------------------------------------- | ----------------------------- |
| REINFORCE    | all the reward that came after the move                         | 0                             |
| + baseline   | that reward, minus what the critic expected                     | 6                             |
| actor-critic | reward + value of the next state − value of this one, every move | 20                            |

An agent masters the task when its last 50 games of 400 average at least 475 of the 500 moves. The
policy learning rate is the best of three tried for each method, by the average over all 400 games:
0.001 (tried 0.0005 to 0.002), 0.002 (0.001 to 0.003) and 0.03 (0.01 to 0.1). It is one small task: do not read it as a general ranking.

The five numbers can be read. The weights of the angle and the angular speed are large and
positive: when the pole leans to the right, push right.

## Go deeper

- Ronald Williams, _Simple Statistical Gradient-Following Algorithms for Connectionist
  Reinforcement Learning_ (1992), [doi:10.1007/BF00992696](https://link.springer.com/doi/10.1007/BF00992696).
- Richard Sutton and Andrew Barto, _Reinforcement Learning: An Introduction_, second edition (2018),
  [PDF](https://www.andrew.cmu.edu/course/10-703/textbook/BartoSutton.pdf). Chapter 13.
- John Schulman and others, _Proximal Policy Optimization Algorithms_ (2017),
  [arXiv:1707.06347](https://arxiv.org/abs/1707.06347).
- Andrej Karpathy, _Deep Reinforcement Learning: Pong from Pixels_ (2016),
  [gist with the code](https://gist.github.com/karpathy/a4166c7fe253700972fcbc77e4ea32c5).
