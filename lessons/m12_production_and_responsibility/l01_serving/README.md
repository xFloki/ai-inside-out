# Serving

> Module 12, Production and responsibility · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/production-and-responsibility/serving/)

How one model answers many people at once: where the waiting comes from, what static and continuous
batching do with a free slot, and how a price per hour becomes a price per token.

## What is here

| File                 | What it does                                                                        |
| -------------------- | ----------------------------------------------------------------------------------- |
| `measure.py`         | Times a real model at batch sizes 1 to 32 and writes `measurements.json`            |
| `measurements.json`  | Those timings, taken once on 4 CPU cores. The simulator reads them                  |
| `serving.py`         | The simulator: requests, static and continuous batching, the metrics and the cost   |
| `with_libraries.py`  | Measures time to first token on any server that speaks the OpenAI API format        |
| `export.py`          | Writes the page's data to `web/public/data/m12_production_and_responsibility/l01_serving/` |
| `test_serving.py`    | Hand-computed latencies and costs, no overlapping slots, waits near full capacity   |

## Run it

```bash
uv run python -m lessons.m12_production_and_responsibility.l01_serving.serving     # demo
uv run python -m lessons.m12_production_and_responsibility.l01_serving.export      # regenerate the page's data
uv run pytest lessons/m12_production_and_responsibility/l01_serving                # tests
uv run python -m lessons.m12_production_and_responsibility.l01_serving.measure     # optional: your own timings
```

`measure.py` downloads `HuggingFaceTB/SmolLM2-135M-Instruct` (Apache-2.0) and takes about a minute.
It overwrites `measurements.json`, so your numbers will differ from the ones below.

Expected output of the demo:

```text
HuggingFaceTB/SmolLM2-135M-Instruct on 4 CPU cores, no GPU
batch   ms/step   tokens/s each   tokens/s total   $ per million at $0.20/hour
    1      29.3            34.1             34.1         1.63
    2      35.9            27.9             55.7         1.00
    4      47.7            21.0             83.9         0.66
    8      58.5            17.1            136.8         0.41
   16      96.6            10.4            165.6         0.34
   32     130.8             7.6            244.6         0.23

30 requests, 2 per second, 6 slots
     static: first token 9.6 s (median), 21.3 s (p95), 42 tokens/s, slots busy 42%, done in 46.0 s
 continuous: first token 0.2 s (median), 2.7 s (p95), 76 tokens/s, slots busy 73%, done in 25.5 s

3,000 requests, 8 slots, continuous batching: the closer to full, the longer the wait
1.0 per second: slots busy  33%, first token    0.1 s (median)
1.5 per second: slots busy  62%, first token    0.2 s (median)
2.0 per second: slots busy  96%, first token   11.0 s (median)
3.0 per second: slots busy  99%, first token  237.1 s (median)
```

## How it works

A request goes through three phases: it waits in a queue, the model reads its prompt in one pass
(the prefill, which yields the first token), and then every step of the batch adds one token to its
answer. For an answer of `n` tokens:

```text
latency = queue + prefill + (n - 1) * step(batch)
```

`step_ms` interpolates the measured times. A step for 8 requests takes twice as long as a step for
one, not eight times, because the parameters are read from memory once per step. That is where the
throughput of a batch comes from.

`serve_static` admits a group and lets nobody in until the longest answer of the group has ended.
`serve_continuous` checks the slots before every step and gives a free one to the next request in
the queue. Both use the same clock, the same workload and the same speeds, so the difference
between them is only the rule.

The simulator simplifies: it prefills prompts one at a time, its steps do not slow down as the
answers get longer, and it never runs out of memory. Real servers split long prefills and manage the
KV cache in pages.

## Go deeper

- Gyeong-In Yu et al., [_Orca: A Distributed Serving System for Transformer-Based Generative Models_](https://www.usenix.org/conference/osdi22/presentation/yu) (OSDI 2022)
- Woosuk Kwon et al., [_Efficient Memory Management for Large Language Model Serving with PagedAttention_](https://arxiv.org/abs/2309.06180) (2023)
