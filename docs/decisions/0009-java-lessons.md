# 0009. Java lessons are pure Java, in one Maven reactor

Status: accepted · Date: 2026-12-29 · Decided by: FH (integrator), with the B22 thread

## Context

The project owner is a Java programmer and asked during the night for a part of the course about AI from
Java. Everything else in the repository is Python: the lesson layout, the export helper, the tests
and the lesson doctor all assumed it. Two layouts were on the table. One kept the Python shape for
every lesson and put a self-contained Maven project in a `java/` subfolder, with a Python
`export.py` copying a trace that Java wrote. The other made Java lessons first-class.

## Decision

- Module 14 (`m14_java_ai`) is a Maven reactor: `lessons/m14_java_ai/pom.xml` is the parent, each
  lesson is a module, and `common/` holds what every Java lesson uses. Java 21, JUnit, versions
  only in the parent.
- A lesson is marked `"language": "java"` in `curriculum.json`. Such a lesson has no Python. The
  doctor applies `java-structure` in place of the Python structure rules, and the gate runs
  `mvn test` in place of pytest.
- Java writes the page's data itself, through `aiinsideout.common.DataExport`, in the same
  `aio-data/1` format and with the same rounding as `lessons/common/export.py`. The page, its
  pieces, the browser check and capture are the same as for any other lesson.
- The Java package is the lesson id (`aiinsideout.m14_java_ai.l01_calling_models`), underscores
  included, so the id still names everything.

## Consequences

- A Java programmer opens one folder in their IDE and runs `mvn test`; nothing in a Java lesson
  needs Python.
- The gate needs a JDK and Maven. CI installs them; locally the Maven step is skipped, loudly,
  when Maven is missing, so the Python course can still be checked without a JDK.
- Two export helpers must stay in step. `DataExportTest` pins the exact bytes of the format.

## Revisit when

A second language arrives (then `language` becomes a real dispatch table, not an if), or the two
export helpers drift.
