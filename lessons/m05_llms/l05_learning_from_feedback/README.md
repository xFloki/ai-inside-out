# Learning from feedback

> Module 5, Large language models · lesson 5 · [open the interactive page](https://xfloki.github.io/ai-inside-out/llms/learning-from-feedback/)

How a model learns from "this answer is better than that one" or from a program that checks the
answer, when nobody can write the right answer down: DPO from scratch on a toy policy, next to
the reward-model route of RLHF and to reinforcement learning with a verifiable reward.

## What is here

| File                            | What it does                                                                                              |
| ------------------------------- | --------------------------------------------------------------------------------------------------------- |
| `learning_from_feedback.py`     | The toy policy (six replies, one logit each), the DPO loss, its gradient by hand, and the training loop   |
| `rewards.py`                    | A Bradley-Terry reward model fitted to the same pairs (RLHF), and REINFORCE with a reward a program checks |
| `with_torch.py`                 | The DPO loss as training libraries write it: token log-probabilities summed per reply, gradient by autograd |
| `export.py`                     | Writes the data the page shows to `web/public/data/m05_llms/l05_learning_from_feedback/`                  |
| `test_learning_from_feedback.py` | Hand-computed values, the gradient against finite differences and autograd, the behavior of each method   |

## Run it

```bash
uv run python -m lessons.m05_llms.l05_learning_from_feedback.learning_from_feedback   # DPO demo
uv run python -m lessons.m05_llms.l05_learning_from_feedback.rewards                  # RLHF and a checked reward
uv run python -m lessons.m05_llms.l05_learning_from_feedback.with_torch               # the PyTorch version
uv run python -m lessons.m05_llms.l05_learning_from_feedback.export                   # regenerate the page's data
uv run pytest lessons/m05_llms/l05_learning_from_feedback                             # tests
```

Everything runs in a few seconds on a CPU and needs no download.

Expected output of the DPO demo:

```text
A customer writes: "My order arrived broken."
Preference pairs (winner > loser), beta = 1.0, lr = 0.5:
  helpful > rude
  helpful > curt
  wordy > rude
  helpful > invented

reply        before   step 1  step 20  step 200
rude         20.6%    18.4%     4.9%     0.4%
curt         34.0%    32.3%    14.2%     2.3%
wordy        20.6%    22.2%    29.4%    24.5%
helpful      12.5%    15.3%    45.0%    71.2%
invented      7.6%     7.2%     3.2%     0.5%
off_topic     4.6%     4.7%     3.4%     1.1%

step   0: loss 0.693   KL from reference 0.000
step   1: loss 0.576   KL from reference 0.005
step  20: loss 0.109   KL from reference 0.446
step 200: loss 0.011   KL from reference 1.170

A reply of 3 tokens with probabilities [0.5, 0.2, 0.1] has log-probability -4.605
```

Expected output of `rewards`:

```text
1. A reward model fitted to the preference pairs (Bradley-Terry):
   rude       reward -1.07
   curt       reward -0.57
   wordy      reward +0.72
   helpful    reward +1.49
   invented   reward -0.57
   off_topic  reward +0.00
   Then the best policy for that reward, for three strengths of the KL leash:
   beta 4.0 : 15.9%  29.7%  24.8%  18.3%   6.6%   4.6%
   beta 1.0 :  5.3%  14.5%  31.7%  41.8%   3.2%   3.5%
   beta 0.25:  0.0%   0.1%   6.9%  92.9%   0.0%   0.1%

2. A reward that a program checks. Prompt: 17 + 25 = ?
   step   0: P("42") = 12.5%   most likely: "43"
   step  10: P("42") = 18.7%   most likely: "43"
   step  50: P("42") = 83.6%   most likely: "42"
   step 100: P("42") = 95.0%   most likely: "42"
   step 300: P("42") = 98.9%   most likely: "42"
```

## How it works

The "model" is the smallest thing that has the right shape: one prompt, six candidate replies
and one logit per reply. A softmax over the logits is the policy π, and a frozen copy of the
starting logits is the reference π_ref. The six replies are hand-written (illustrative); every
number computed on them is real.

**DPO** takes a pair, a winner $y_w$ and a loser $y_l$, and asks how much more the policy favors
the winner over the loser than the reference did:

$$
h = \big(\log \pi(y_w) - \log \pi_\text{ref}(y_w)\big) - \big(\log \pi(y_l) - \log \pi_\text{ref}(y_l)\big),
\qquad \mathcal{L} = -\log \sigma(\beta h)
$$

Before training $h = 0$ and the loss is $\ln 2 = 0.693$. For a softmax over logits the gradient
is $-\beta\,(1 - \sigma(\beta h))$ on the winner's logit and the opposite on the loser's: the
normalization terms cancel, so replies outside the pair only move because the probabilities
must sum to 1. The push fades as $\beta h$ grows, so by the end of a run a
large β leaves the policy closer to the reference. It never reaches zero: more steps, more drift.

**RLHF** does it in two stages: `fit_reward_model` learns one reward per reply from the same
pairs, then the policy moves toward high reward under a KL penalty, which for this toy has the
closed form $\pi \propto \pi_\text{ref}\,\exp(r/\beta)$. DPO is that same objective with the
reward model removed. The numbers differ here (71.2% against 41.8% for "Fixes it") because the
reward model has a small penalty on its rewards. With `l2=0` and the same 200 steps, both routes give
71.2%.

**A verifiable reward** needs no annotator. `train_policy_gradient` samples answers to
"17 + 25 = ?", a program checks them, and REINFORCE makes rewarded answers more likely. If the
right answer starts so unlikely that it is never sampled, nothing is learned: the test
`test_policy_gradient_learns_nothing_when_the_right_answer_is_never_sampled` shows it.

## Go deeper

- Rafailov et al., _Direct Preference Optimization: Your Language Model is Secretly a Reward Model_ (2023), [arXiv:2305.18290](https://arxiv.org/abs/2305.18290). The derivation of the loss in this lesson.
- Ouyang et al., _Training language models to follow instructions with human feedback_ (2022), [arXiv:2203.02155](https://arxiv.org/abs/2203.02155). The RLHF recipe (reward model, then PPO) at scale.
- Christiano et al., _Deep Reinforcement Learning from Human Preferences_ (2017), [arXiv:1706.03741](https://arxiv.org/abs/1706.03741). Fitting a reward to comparisons between pairs.
- DeepSeek-AI, _DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning_ (2025), [arXiv:2501.12948](https://arxiv.org/abs/2501.12948). Reinforcement learning with a rule-based reward that checks the final answer.
