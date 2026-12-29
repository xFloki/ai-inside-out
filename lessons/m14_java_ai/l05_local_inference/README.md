# A model inside the JVM

> Module 14, AI for Java programmers · lesson 5 · [open the interactive page](https://xfloki.github.io/ai-inside-out/java-ai/local-inference/)

What happens when a model runs locally. Load a small GPT in plain Java, write with it, and see what a runtime does to make it fast.

## What is here

| File | What it does |
|---|---|
| `src/main/java/…/ModelFile.java` | Reads the course's GPT: 826,368 bytes, an index and a vocabulary |
| `src/main/java/…/Gpt.java` | The forward pass with a KV cache, one token at a time; counts its multiplications |
| `src/main/java/…/Matrix.java` | A matrix times a vector, as a plain loop and with the Vector API |
| `src/main/java/…/Writer.java` | Logits to probabilities to text |
| `src/main/java/…/Demo.java` | Writes 120 characters |
| `src/main/java/…/Benchmark.java` | Times the plain loop, the KV cache and the Vector API |
| `src/main/java/…/WithJlama.java` | A chat model with half a billion weights, with Jlama and LangChain4j |
| `src/main/java/…/Export.java` | Writes the data the page shows to `web/public/data/m14_java_ai/l05_local_inference/` |
| `src/test/java/…` | The logits against Python's, the multiplications by hand, the page's data and the exercise |

## Run it

You need JDK 21 and Maven 3.9. From the repository root:

```bash
mvn -q -f lessons/m14_java_ai/pom.xml -pl l05_local_inference -am compile exec:java                                              # demo
mvn -q -f lessons/m14_java_ai/pom.xml -pl l05_local_inference -am compile exec:java -Dexec.mainClass=aiinsideout.m14_java_ai.l05_local_inference.Export     # regenerate the page's data
mvn -q -f lessons/m14_java_ai/pom.xml -pl l05_local_inference -am test                                                           # tests
```

Expected output of the demo:

```text
826,368 weights, 4 blocks

ROMEO:
Then chose dears of your soul with Capulet.

RATCLIFF:
Why, where now?

BALTHASAR:
'Tis good my lord, sir: if you were f
```

The benchmark and Jlama need flags for the JVM. Maven runs them in its own process, so they go into
`MAVEN_OPTS`. `--enable-preview` is only for Jlama's optional native library, below. Jlama downloads 309 MB
from Hugging Face the first time:

```bash
MAVEN_OPTS="--add-modules jdk.incubator.vector" \
  mvn -q -f lessons/m14_java_ai/pom.xml -pl l05_local_inference -am compile exec:java -Dexec.mainClass=aiinsideout.m14_java_ai.l05_local_inference.Benchmark
MAVEN_OPTS="--enable-preview --add-modules jdk.incubator.vector" \
  mvn -q -f lessons/m14_java_ai/pom.xml -pl l05_local_inference -am compile exec:java -Dexec.mainClass=aiinsideout.m14_java_ai.l05_local_inference.WithJlama
```

To use Jlama's faster C code, add the dependency `com.github.tjake:jlama-native:0.8.4` with the
classifier of your platform, for example `linux-x86_64`. On JDK 21 it needs `--enable-preview`:
without that flag Jlama reports no error and runs its slower Java code.

## How it works

`ModelFile` reads the files that lesson `m04_transformer/l05_build_a_gpt` exports for the browser.
Each array is stored as signed bytes with one scale, and becomes a `float[]`.

A `Gpt.Session` reads one token at a time. The token picks a row of the embedding, its position picks
another, and four blocks add to the sum. In each block the session keeps the key and the value of
the new token, so attention can compare the next query with all earlier keys. That is the KV cache.
Without it, the program would read the whole text again for every character: 27 times the
multiplications over 48 characters, with the same result.

With the cache, one token costs about one multiplication per weight. Almost all of them happen in
`Matrix.times`. `Plain` adds one product after the other. `Lanes` uses the Vector API to add 4, 8
or 16 at a time, depending on the processor. On our machine (4 virtual processors, JDK 21,
2026-12-29) one 512 × 128 matrix went from 22.9 to 4.9 microseconds, and the whole program from
1,775 to 3,812 characters per second.

The tests compare the logits with the ones Python computed before and after the training.

## Go deeper

- OpenJDK, [*JEP 448: Vector API (Sixth Incubator)*](https://openjdk.org/jeps/448).
- Jake Luciani, [*Jlama*](https://github.com/tjake/Jlama), source code.
