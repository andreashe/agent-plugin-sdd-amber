# D00015 – Supported platforms: macOS, Linux, WSL, Windows with Git Bash

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: tech-8, tech-F3

## Context
Claude Code runs hooks in Git Bash on Windows if it is installed, and the plugin's launcher and hooks are shell scripts.

## Decision
macOS, Linux and WSL are fully supported. Native Windows with Git for Windows (Git Bash) is a first-class target and is tested. Native Windows without Git Bash is not supported: the hooks do nothing there and the troubleshooting documentation explains the requirement.

## Consequences
Tests run on all three platforms, including paths with spaces and non-ASCII characters. Hooks never break a session where the environment is unsupported.

## Alternatives considered
- Support native Windows without Git Bash – rejected: not supported; hooks must simply stay harmless (section 0.3).
