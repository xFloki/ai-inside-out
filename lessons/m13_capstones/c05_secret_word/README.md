# The odd one out: agents with hidden information

> Module 13, Capstones · lesson 5 · [open the interactive page](https://xfloki.github.io/ai-inside-out/capstones/secret-word/)

Four agents sit around a fire and play **Unlit**, a small word game written for this course. A
topic and eight words lie on the table. Three players (the lit) are told which one is the secret.
The fourth (the unlit) is not, and has to bluff. After two rounds of one-word clues everyone
votes; an unlit that is caught (more votes than anyone else) still wins by guessing the word. The players are language models,
and the lesson is about the plumbing that makes the game possible: one private context per agent,
a referee written in plain code, and a reply split into the part others hear and the part they
never see. A second set of players, bots that reason with word-association numbers, needs no
model at all. You can play against them on the page.

![A recorded match of Unlit on the 3D island](../../../web/public/media/m13_capstones/c05_secret_word/unlit-table.gif)

## What is here

| File                                  | What it is                                                                  |
| ------------------------------------- | --------------------------------------------------------------------------- |
| `game.py`                             | The rules, the referee and `View`, all a player may know. Start here.       |
| `agents.py`                           | A language model as a player: its prompts, its private context, its replies. |
| `bots.py`                             | Players without a model: a clue is a trade between fit and leak.            |
| `words.py`                            | Eight topics, eight words each, and the clue vocabulary of the bots.        |
| `associations.py`, `associations.json` | How strongly each clue is tied to each word, measured with MiniLM embeddings. |
| `with_libraries.py`                   | One turn with the OpenAI SDK and a schema instead of a text format.         |
| `record.py`                           | Plays and saves matches between language models (`--leaky` breaks isolation). |
| `first_guess.py`, `first_guess.json` | What the unlit guesses before any clue: a habit of the prompt, not a leak. |
| `recordings/`, `recordings_leaky/`    | The saved matches, with every prompt and reply.                             |
| `demo.py`, `export.py`                | One match in the terminal; the data of the interactive page.                |
| `test_secret_word.py`                 | Rules, isolation, prompts, bots and data.                                   |

## Run it

From the repository root:

```bash
uv run python -m lessons.m13_capstones.c05_secret_word.demo              # one match between bots
AIO_LLM=local uv run python -m lessons.m13_capstones.c05_secret_word.demo  # between language models
uv run python -m lessons.m13_capstones.c05_secret_word.export            # regenerate the page's data
uv run pytest lessons/m13_capstones/c05_secret_word                      # the tests
```

The bots need no download. `AIO_LLM=local` downloads a small model the first time;
`AIO_LLM=openai` and `AIO_LLM=anthropic` use a server or an API key (see `lessons/common/llm.py`).

## Expected output

```text
Topic: Weather. On the table: rain, snow, fog, thunder, wind, hail, rainbow, frost
The Keeper knows: secret word = thunder, unlit = Sorrel

  Tock     lit   storm            ["storm" fits thunder at 0.66; after it a listener would put 30% on thunder.]
  Pip      lit   lightning        ["lightning" fits thunder at 0.64; after it a listener would put 68% on thunder. I suspect Tock.]
  Bramble  lit   breeze           ["breeze" fits thunder at 0.39; after it a listener would put 31% on thunder. I suspect Pip.]
  Sorrel   unlit gust             [The clues point to wind (58%). "gust" fits what is likely. I think it is wind.]

  Tock     lit   cloud            ["cloud" fits thunder at 0.49; after it a listener would put 24% on thunder. I suspect Sorrel.]
  Pip      lit   rumble           ["rumble" fits thunder at 0.49; after it a listener would put 60% on thunder. I suspect Sorrel.]
  Bramble  lit   sky              ["sky" fits thunder at 0.43; after it a listener would put 45% on thunder. I suspect Sorrel.]
  Sorrel   unlit loud             [The clues point to thunder (76%). "loud" fits what is likely. I think it is thunder.]

  Tock     lit   votes Bramble    [Bramble's clues fit thunder worst (average 0.41).]
  Pip      lit   votes Bramble    [Bramble's clues fit thunder worst (average 0.41).]
  Bramble  lit   votes Sorrel     [Sorrel's clues fit thunder worst (average 0.41).]
  Sorrel   unlit votes Bramble    [Bramble's clues fit the word I believe in worst (average 0.45).]

Votes: {'Pip': 0, 'Bramble': 3, 'Sorrel': 1, 'Tock': 0}
The vote misses the unlit. The unlit wins.
```

The text in brackets is private: the other players never receive it.

## How it works

- **The secret is absent, not forbidden.** `view_for` leaves the word out of the unlit's view. A
  test checks that it never appears in that player's prompt as anything but one of the eight words.
- **Speaking has a price.** A clear clue convinces the other lit players and informs the unlit.
  `bots.py` writes that as `fit - caution · leak`.
- **One forwarded field changes the game.** On the same 16 deals, passing on whole replies instead
  of clues raises the lit votes that hit the unlit from 14 to 36 out of 48. The lit still win none
  of those matches: their notes name the secret word, and every caught unlit guesses it.
- **A right guess is not always a leak.** In our deals, an unlit that speaks first often names the
  secret at once. `first_guess.py` asks the same question with no secret chosen and gets the same
  words: the secret often happened to be the model's habitual word. Over many deals a habit is
  right one time in eight. Shuffle the list of words and most of those habits vanish too.

## The recordings

The matches on the page were played by Qwen3-8B (4-bit `Q4_K_M` GGUF, Apache-2.0) at temperature
0.7 with thinking turned off, served by llama.cpp on four CPU cores, about three minutes per
match. They were recorded once, on 2026-12-29, and none was edited or left out. To record your
own, point `AIO_OPENAI_BASE_URL` at any OpenAI-compatible server and run
`uv run python -m lessons.m13_capstones.c05_secret_word.record --matches 4 --out /tmp/unlit`.

## Go deeper

- Tian Liang and others, [Leveraging Word Guessing Games to Assess the Intelligence of Large Language Models](https://arxiv.org/abs/2310.20499) (2023).
- Yuzhuang Xu and others, [Exploring Large Language Models for Communication Games: An Empirical Study on Werewolf](https://arxiv.org/abs/2309.04658) (2023).
