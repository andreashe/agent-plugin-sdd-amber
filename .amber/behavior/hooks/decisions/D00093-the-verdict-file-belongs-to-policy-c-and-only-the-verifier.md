# D00093 – The verdict file belongs to policy C and only the verifier among the plugin agents writes it

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-52, hooks-53

## Context
The verifier writes `.amber/rebuild-verdicts.json` (D00079). Policy A lists files no one may write; the agent table lets the verifier write the verdict file, and lets resolver and architect write all of `.amber/` except policy A.

## Decision
The verdict file is not script-owned (the verifier must write it), so it belongs to policy C. Among the plugin agents only `amber-verifier` writes it; resolver and architect are denied it although it lies in `.amber/`. The main conversation is not limited by policy C; during a running rebuild policy D denies its writes anyway.

## Consequences
A verdict can only come from the agent whose job it is, so the verify gate reads judgements of the right agent.

## Alternatives considered
- Policy A with an exception for the verifier – rejected: policy A means "always, for everyone".
- Leave it writable for resolver and architect – rejected: they could fake verdicts for rules they designed.
