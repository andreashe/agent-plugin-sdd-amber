# D00079 – Verification failures, repair steps and the verdict file

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: rebuild-30, rebuild-31, rebuild-32, rebuild-33

## Context
A failed verification is a failed attempt followed by a repair by the implementer; the progress file must show the repair as an extra step. The verifier's file format was not specified, and a verifier that skips items must not lead to a pass.

## Decision
`.amber/rebuild-verdicts.json` has the schema `sdd-amber/rebuild-verdicts` (`items` with `id`, `verdict`, `reason`, `evidence`). A verdict is required for every review item of the checklist and every fixed requirement of the build-order areas. A missing file or missing verdicts fail the gate without a repair (the verifier runs again). A `failed` result inserts a `5 repair` step (`repair: true`) before the verification, which runs again after the repair gate (tests still green, hashes unchanged). Open test-doubt items are unverified; blocked areas fail. The report has no inbox header so that its first line is `Result: <result>`.

## Consequences
Every verification attempt counts towards `rebuild.maxAttempts`; the step total grows by one per repair.

## Alternatives considered
- Treating a missing verdict as unverified: rejected, it would let a lazy verifier produce passed-with-unverified.
