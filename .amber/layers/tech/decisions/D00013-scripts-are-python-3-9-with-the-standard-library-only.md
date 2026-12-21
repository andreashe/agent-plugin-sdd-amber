# D00013 – Scripts are Python 3.9+ with the standard library only

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: tech-1, tech-F1, integrations-F3, linting-6

## Context
All scripts and hooks need one language that is available on macOS, Linux, WSL and Windows, with JSON, hashing, regular expressions, XML and subprocess handling built in, and without an installation step.

## Decision
All plugin logic is Python 3.9 or newer using only the standard library. No third-party packages, no installation step, no network access. YAML files are checked only if the optional `yaml` module happens to be importable; otherwise the check is reported as unverified.

## Consequences
Tests use `unittest`. The plugin never installs anything. `openapi.json` is recommended over `openapi.yaml`.

## Alternatives considered
- Node.js without dependencies – rejected: Claude Code no longer guarantees Node on the machine, and it lacks a YAML parser (section 13.2).
- Shell scripts – rejected: not portable to Windows (section 13.2).
