# 0008. American spelling everywhere

Status: accepted · Date: 2026-12-29 · Decided by: FH

## Context

The plan was drafted in British English ("tokenisation", "colour") while lesson ids, identifiers,
libraries and papers use American spelling (`l01_tokenization`, `tokenizer`, `normalize`,
`color`). Mixed spelling inside one sentence ("the tokeniser calls `tokenizer.encode`") reads as
an error, and twenty authors would each pick differently.

## Decision

American spelling in all prose, UI text, comments and identifiers. The lesson doctor reports
British forms of the common ML words (`spelling` rule): a warning in a draft, an error in a
finished lesson.

## Consequences

Prose matches code and literature. The rule list is a curated set of stems, so it has no false
positives on words such as "precise" or "supervised", and it does not catch every British form.

## Revisit when

The course is translated (then each language has its own guide).
