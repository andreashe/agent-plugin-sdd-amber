# D00150 – Rules that instruct a model are proven by a named place, not by a test

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: —

## Context
Many rules of the first version describe what a skill or agent is told to do. They were marked for a test, but only a paid run with a live model could test them. Searching the instruction for words would prove nothing.

## Decision
Such rules are verified by review: the evidence names the lines of the instruction or document that carry the rule. When these lines change, the proof is outdated and the rule is looked at again. Whatever a program decides keeps its test.

## Consequences
Tests need no model. That a model follows an instruction is not proven, only that it is given.

## Alternatives considered
- Tests with live models: rejected, they cost money and give changing results.
- Tests that search the instructions for words: rejected, they pass as long as a word is there.
