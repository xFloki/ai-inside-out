---
name: fix-failing-test
description: Find and fix the bug behind a failing test. Use when tests fail, when asked to fix a bug, or when a change broke the test suite.
---

# Fix a failing test

1. **Reproduce.** Run the whole test suite before changing anything. Note which tests fail and with what message.
2. **Read.** Open the code the failing tests exercise. Read each failed assertion: its two sides tell you what the code returned and what it should have returned.
3. **Fix the code, not the test.** Make the smallest edit that explains every failure. Never edit a test to make it pass.
4. **Rerun everything.** A fix that turns one test green can turn another red, so run the whole suite again, not only the test you were looking at.
5. **Repeat** from step 2 while anything fails. Stop when every test passes, and say what the bug was in one sentence.
