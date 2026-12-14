---
description: Write tests for a Spendly feature from its spec, then run them
argument-hint: Spec number or feature name, e.g. 04 or profile
allowed-tools: Read, Glob, Agent
---

Test the Spendly feature: $ARGUMENTS

You coordinate two subagents. Do not write, run or edit tests yourself.

## 1. Find the spec

Find the one file in `.claude/specs/` that matches the input. If there is no input, no match or more than one match, list the specs, ask which one and stop.

## 2. Write the tests

Call `spendly-test-writer` with the spec path.

## 3. Run the tests

Call `spendly-test-runner` with the spec path and the test file the writer reported.

## Handoff rules

- Run the agents one after the other, never in parallel.
- Call the runner only after the writer has finished and its test file exists. If it wrote no file, stop and report why.
- Pass the writer only the spec path. Do not describe the implementation to it.
- Give the runner the writer's list of which spec requirement each test covers.
- Do not send failures back to the writer. The runner fixes broken tests itself and leaves real failures failing.
- Never edit application code. Report the failures and let the user decide what to fix.
- If either agent fails or returns an incomplete report, say so. Do not fill the gap with guesses.

## 4. Final output

Show a summary table, one row per spec requirement:

| Spec requirement | Test | Result | Notes |
|---|---|---|---|

Result is `Pass`, `Fail`, `Skipped` or `Not tested`.

Below the table, give:
- totals: passed, failed, skipped, not tested
- each failure with its likely cause and `file:line`
- any test the runner edited, and why
- parts of the spec too vague to test
