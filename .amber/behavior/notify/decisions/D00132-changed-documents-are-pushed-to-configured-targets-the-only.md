# D00132 – Changed documents are pushed to configured targets, the only network use of the program

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: api-3, api-70, api-72, api-F9, api-F10, tech-2, tech-6, tech-20, tech-21, data-58, data-95, notify-1, notify-2, notify-3, notify-5, notify-6, notify-7, notify-9, notify-11

## Context
Other systems had to poll files or call the command line to notice a change. The user wants the generated documents pushed to several targets, each with its own switch, document list and environment condition, and named the four kinds of target and the message wrapper. Until now the program had no network access at all.

## Decision
A new module `notify` delivers changed documents after each command and hook. It compares the content with what each target received last instead of hooking into every writer. It is the only module that may open a network connection. The commands `notify send`, `notify status` and `notify session` are added. The user prescribed the solution, so no architecture comparison was made.

## Consequences
Replaces the bans on network use (api-3, tech-2), the module list (tech-6), the command list (api-F9) and the settings key order (data-58). A receiver sees the latest state, not every intermediate state. A delivery can arrive twice, so receivers must tolerate repeats.

## Alternatives considered
- Separate scripts per target, started by the integrator - rejected: one program with subcommands is a mandate (tech-F2), and every integrator would have to detect changes again.
- Sending from each place that writes a document - rejected: about ten places, easily forgotten.
- A background process that watches the files - rejected: hosted agents end processes, and hooks have none to rely on.
