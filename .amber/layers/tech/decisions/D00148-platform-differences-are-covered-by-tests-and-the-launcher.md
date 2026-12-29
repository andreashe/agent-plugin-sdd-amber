# D00148 – Platform differences are covered by tests, and the launcher keeps its line endings

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: tech-8, tech-22, operations-8

## Context
The rule said that four platforms are tested. The suite was only run on Windows with Git Bash. Git on Windows also converts line endings on checkout, and a shell script with Windows line endings does not start.

## Decision
The supported platforms stay. What is claimed is that places where they differ have their own tests. The repository fixes the line endings of both launchers.

## Consequences
A fresh checkout on Windows works whatever the git settings are. A run of the suite on Linux and macOS is still open.

## Alternatives considered
- Ask users to change their git settings: rejected, nobody reads that before the first failure.
