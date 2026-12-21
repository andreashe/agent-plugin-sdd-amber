# D00029 – Check results are pass, fail or unverified; unverified is never pass

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: api-8, api-9, api-F2, rebuild-F2

## Context
Some checks cannot be performed (no adapter configured, YAML not readable, command not trusted). Reporting them as passed would be dishonest; reporting them as failed would make a rebuild impossible for projects without adapters.

## Decision
Every check has one of three results: pass (exit code 0), fail (exit code 1) or unverified (exit code 3). A check that could not be performed is never reported as passed. Exit code 2 means the command could not run at all.

## Consequences
A rebuild result can be `passed-with-unverified`, listing items for a human to sign off.

## Alternatives considered
- Count unverified as passed – rejected: dishonest (section 13.2).
- Count unverified as failed – rejected: a rebuild could never finish for projects without adapters.
