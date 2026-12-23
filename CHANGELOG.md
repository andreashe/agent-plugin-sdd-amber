# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

First version, planned as 0.1.0. Nothing is released yet.

### Added

- The `.amber/` blueprint: areas, layers, rule tables with permanent IDs, `Rationale`, fixed requirements, decision records with superseding, inbox, audit trail.
- Thirteen skills: `init`, `presets`, `extract`, `resolve`, `status`, `review`, `release`, `migrate`, `rebuild-export`, `rebuild-import`, `rebuild`, `architect`, `implement`.
- The `sdd-amber` command-line program (Python 3.9+, standard library only) with launcher scripts for POSIX shells and Windows.
- Atomic requirements and an audit trail of events (`feature`, `feature-change`, `baseline`, `architecture`, `rebuild`) with computed feature status.
- Inbox as a machine interface: `inbox/status.json`, `sdd-amber inbox answer`, `--answers` files for headless skills.
- Four hooks: session line, guard (test protection, plugin agent policies, run protection), edit log with optional lint-on-edit, Stop check.
- Architecture comparison: triggers T1-T5, scripted metrics, two judge passes with swapped order, third pass on disagreement, tie-breaks, decision record.
- Rebuild state machine with deterministic gates (red proof, green, fingerprints, protected files, verification report) and a shared run engine used by `implement`.
- `progress.json` with phases, steps, durations and an estimate for runs.
- Built-in presets `docs-split` and `linting` (JavaScript, TypeScript, Python, Rust, Go).
- Migration framework with backup and dry run; an older blueprint is migrated by itself at session start or skill start.
- Rebuild hand-over through one folder: `rebuild-export` in the old project, `rebuild-import` with one question in the new one. Extra files in the import folder are read by the rebuild. The rebuild runs through to the finished software; a pause after the architecture is optional. It ends like `implement`: a review loop with automatic fixes, then a release.
- Example project `examples/club-manager` with a complete blueprint.
- Documentation for users, developers and integrators, and a reference integration for Amazon Bedrock AgentCore.
