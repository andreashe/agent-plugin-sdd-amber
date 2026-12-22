# D00119 – One write lock per blueprint for all sdd-amber processes

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-94

## Context

Several processes change the same blueprint files at the same time: parallel resolver and extract agents call `decision new`, `inbox add` and `audit new`; hooks write the edit log and `inbox/status.json`; every changing command refreshes `status.json`. Atomic writes prevent torn files but not lost updates: two processes can read the same highest decision number and both write it. On Windows replacing a file that another process has open fails for a moment.

## Decision

Every `sdd-amber` process takes one operating-system lock (`msvcrt` on Windows, `fcntl` elsewhere) on a file in the system temporary folder named after the blueprint's real path (the project gets no extra file) for each read-modify-write of blueprint files. Short changing commands hold it for the whole command; long commands that run project commands (`rules promote`, `implement`/`rebuild` `start`/`next`/`advance`, `presets install`, `arch metrics`, `golden`) take it only around their writes. ID allocation (decisions, inbox notes), index regeneration, run state, `status.json`, `inbox/status.json`, the change and error logs and the per-session edit log are written under the lock. The lock is re-entrant inside a process and released by the operating system when the process ends; waiting is bounded (hooks wait 10 seconds and skip a derived file instead of failing). Atomic writes retry for up to two seconds when Windows reports the target as in use.

## Consequences

Parallel agents can call the CLI safely, which allows more parallel work. A crashed process never leaves a stale lock. Commands may wait a moment for each other.

## Alternatives considered

A lock file created exclusively with the process ID (rejected: a crashed process leaves it behind and stale detection is guesswork). One lock per file (rejected: commands change several files together, for example a decision and the indexes).
