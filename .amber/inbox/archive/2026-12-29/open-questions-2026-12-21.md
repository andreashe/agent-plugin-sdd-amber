---
source: review
date: 2026-12-21
kind: question
areas: api, hooks, integrations, rebuild
---

<!-- Header source: the allowed sources do not include "build" or "final verification"; "review" is the closest (a quality pass over the finished build). -->

## Q1 [api] Should the fixed requirement api-F4 list the subcommand `last-run`?
- Select: one
- Context: api-F4 lists the exact subcommands from the instructions and lacks `last-run`, which the skills call at their end (rule api-63, D00061). The CLI follows api-63.
- Evidence: .amber/behavior/api/spec.md
- Options:
  - a: add `last-run` to api-F4 (the instructions list gets one more name)
  - b: keep api-F4 as written; `last-run` stays an addition under api-63
- Suggested: a
- Answer: a (D00140)

## Q2 [integrations] Keep the root CLAUDE.md although `claude plugin validate . --strict` fails on it?
- Select: one
- Context: The plugin repository is also an sdd-amber project, so it needs a root CLAUDE.md. The validator warns that a CLAUDE.md at the plugin root is not loaded as plugin context, and `--strict` turns this one warning into a failure. The validator has no exclusion. All other checks pass (the icon warning was fixed).
- Evidence: .amber/behavior/integrations/spec.md
- Options:
  - a: keep CLAUDE.md; accept the single warning (section 10 wants `--strict` to pass, so this is a known deviation)
  - b: remove CLAUDE.md and keep only AGENTS.md; `--strict` passes, the plugin cannot dogfood in Claude Code
  - c: publish from a clean copy (release branch or subfolder without CLAUDE.md)
- Suggested: c
- Answer: a (D00145)

## Q3 [hooks] Who sets the exec bit on `bin/sdd-amber`?
- Select: one
- Context: Git write operations are forbidden for the build. On Linux and macOS the launcher needs the exec bit in the repository; the AgentCore Dockerfile already runs `chmod +x`.
- Evidence: bin/sdd-amber
- Options:
  - a: you run `git update-index --chmod=+x bin/sdd-amber` before the first commit
  - b: leave it; document `chmod +x` in the install notes
- Suggested: a
- Answer: a (the user runs the command; operations-4 stays planned until then)

## Q4 [integrations] Is the minimum Claude Code version `>=2.1.353` right?
- Select: one
- Context: The version was tested, but the version that introduced each used feature could not be found (verification item V7, D00045). A lower number would reach more users; a wrong one breaks installs.
- Evidence: .claude-plugin/plugin.json
- Options:
  - a: keep 2.1.353 (tested)
  - b: lower it after you test an older version
  - c: remove the `engines` entry
- Suggested: a
- Answer: a (D00145)

## Q5 [hooks] How should the hook timing targets of hooks-9 be handled?
- Select: one
- Context: hooks-9 asks for under 50 ms without a blueprint, under 300 ms for the guard and edit log, and under 1 s for stop check and session line. On this Windows machine a process spawn alone costs about 120 ms; measured: no blueprint about 150 ms, guard about 190 to 550 ms, stop about 440 ms, post-edit about 450 ms, session start about 700 ms. The rule stays planned.
- Evidence: .amber/behavior/hooks/spec.md
- Options:
  - a: relax the numbers (for example 200 ms, 700 ms, 1.5 s) and note they are for a normal laptop
  - b: keep the numbers as goals; accept that slow spawn platforms miss them
  - c: add a persistent hook process (large change)
- Suggested: a
- Answer: a (D00144)

## Q6 [rebuild] Is the approximate build order of a rebuild acceptable?
- Select: one
- Context: The overview has no dependency data, so the rebuild builds `data` first, then areas in overview order, and `api` and `integrations` last. This is a known approximation.
- Evidence: .amber/behavior/rebuild/spec.md
- Options:
  - a: accept; the user may reorder areas in `rebuild.md`
  - b: add a dependency column to the overview and sort topologically
- Suggested: a
- Answer: a (D00151)

## Q7 [integrations] How much of the AgentCore reference integration must be verified against real packages?
- Select: one
- Context: The reference integration is tested offline only. Not verified against installed packages: the SDK init message shape, `context.session_id`, minimum package versions; the Docker image was never built; the 15-minute request timeout comes from a search summary.
- Evidence: docs/integration/agentcore/README.md
- Options:
  - a: ship as a reference with the "unverified" notes
  - b: verify it yourself on an AWS account before release
- Suggested: a
- Answer: a (D00145)

## Q8 [integrations] Replace the generated placeholder icon?
- Select: one
- Context: To clear the validator's icon warning a plain amber 512x512 PNG was generated at `.claude-plugin/icon.png`. The listing icon may be fixed on the first save in the developer portal.
- Evidence: .claude-plugin/plugin.json
- Options:
  - a: replace it with real artwork before the first submission
  - b: keep the placeholder
- Suggested: a
- Answer: b (D00152)

## Q9 [api] How should the rules that have no tagged test be verified?
- Select: one
- Context: After the first promotion 434 rules are implemented. About 190 rules stay planned because no test carries their tag (mostly skill and agent prompt behavior and the docs and linting layers), and 31 `Verify: review` rules were not reviewed by hand.
- Evidence: .amber/behavior/api/spec.md
- Options:
  - a: run `/sdd-amber:review` and promote with `--reviewed` where it confirms
  - b: write prompt-level evaluation tests for the skills
  - c: leave them planned until a release needs them
- Suggested: a
- Answer: a, plus tests and named places (D00150)
