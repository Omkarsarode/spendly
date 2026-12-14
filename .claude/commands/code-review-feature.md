---
description: Run code and security review, give one report, fix only what you approve
argument-hint: Optional feature name, spec number or files
allowed-tools: Read, Glob, Grep, Agent
---

Review the Spendly feature: $ARGUMENTS

## 1. Set the scope

If the input names a feature or spec number, find the matching spec in `.claude/specs/` and the files it lists. If it names files, use those. If there is no input, review the uncommitted changes, or the current branch against `main` if there are none. If the input matches nothing, ask and stop.

## 2. Review

1. Call `spendly-code-reviewer` with the scope and spec path.
2. When it has finished, call `spendly-security-reviewer` with the same scope and spec path.

Run them one after the other, never in parallel. Do not pass the first reviewer's findings to the second, so that each judges independently. If either fails or returns an incomplete report, say so.

## 3. Unified report

Merge the findings. Combine duplicates into one row and name both reviewers. Sort by severity.

| # | Severity | Source | File:line | Problem | Proposed fix |
|---|---|---|---|---|---|

Source is `Code`, `Security` or `Both`. Mark problems that were already there before this change. Below the table, give the count by severity and state what was reviewed.

## 4. Ask for approval

Ask which findings to resolve: all, specific numbers, or none. Then stop and wait for the answer. Do not edit any file before the user replies. If there are no findings, say so and finish.

## 5. Resolve

- Fix only the approved findings, with the smallest change that works.
- Follow `CLAUDE.md`: database logic in `database/db.py`, parameterised queries, `url_for()`, no new packages, stub routes left alone unless the feature targets them.
- If a fix needs a new package, a schema change or work outside the scope, ask first.
- After fixing, call `spendly-test-runner` to check that nothing broke.

Finish with a table of each finding number and its status (`Fixed`, `Not approved` or `Could not fix`), then the test results.
