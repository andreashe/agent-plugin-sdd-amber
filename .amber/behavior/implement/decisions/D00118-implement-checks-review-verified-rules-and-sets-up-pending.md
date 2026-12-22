# D00118 – Implement checks review-verified rules and sets up pending preset tools

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: implement-26, implement-27, presets-27, presets-28

## Context

In a real run (a Go program) linting never worked: the `linting` preset was installed before the language was known, so it stored no lint command; the tools were only filled in when somebody ran `presets install` again, and its setup commands never ran. Also every `Verify: review` rule (all layer rules from presets and from resolve, and fixed requirements such as the program name) stayed `planned` forever: `implement` left them out and nobody called `rules promote --reviewed`. The audit index therefore showed finished work as planned and `status` kept proposing `implement`.

## Decision

`implement start` completes every installed language preset whose tools were never chosen, as soon as the language is known (project files or `layers/tech`), also when someone wrote other text into the tools section; it records the chosen languages in the preset's registry entry. Setup commands that did not run are kept as `setupPending`, and settings that only work after the setup (`lintOnEdit`) wait in `deferred`; `presets install` without `--run-setup` does the same. A run with pending setup gets a `tools` step before `5 docs`: the implementer runs the setup commands and makes the project lint check pass; the gate runs `lintCheckCommand` and the test checks; on success the CLI applies the deferred settings and clears the pending setup. A failing tools step is skipped after its attempts and never blocks the run (`toolsProblem` in the summary). The review loop also receives the planned `Verify: review` rules of the scope (areas of ready features and all layers) and checks them; when the run ends, those that no open finding names are promoted with `--reviewed`.

## Consequences

Linting really runs after the first implement run of a project that chose its language late; lint on edit is never switched on before the tool exists. Review-verified rules reach `implemented` through an independent check, so features become `done` and the next action stops pointing at `implement`. Without a finished review round (loop off or stopped) review rules stay planned.

## Alternatives considered

Run setup commands inside `implement start` (rejected: the project files the commands need, such as `go.mod`, often appear only in the green step, and a long network command would block the CLI). Promote review rules without a check (rejected: `implemented` must mean somebody verified it). Ask the user to run `presets install` again (rejected: the user wants no interaction).
