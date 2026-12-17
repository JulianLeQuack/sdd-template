# Project Constitution

## Core Principles

### I. Spec first
Non-trivial changes start with a human-approved spec containing testable acceptance criteria. Typos, dependency bumps and small obvious bug fixes are exempt.

### II. Test first
Every acceptance criterion maps to at least one automated test. Bug fixes include a regression test that failed before the fix.

### III. Simplicity
Choose the simplest design that satisfies the spec. No speculative abstractions, features or dependencies.

### IV. Explicit boundaries
Validate external input, handle failure paths, and never swallow errors. Secrets never enter the repository or logs.

### V. Small changes
One feature or fix per PR. Unrelated refactoring goes in its own PR.

## Quality Gates
A PR is mergeable only when `make check` passes (format, lint and types, tests), blocking review findings are resolved, and a human has approved it.

## Governance
This constitution overrides other practices. Changes to it require a dedicated, human-approved PR.

**Version**: 1.0.0 | **Ratified**: 2026-12-17 | **Last Amended**: 2026-12-17
