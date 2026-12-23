# D00129 – The resolver decides everything itself, extraction never leads to a question

- Status: accepted
- Date: 2026-12-23
- Version: unreleased
- Origin: user
- Supersedes: D00110
- Rules: resolve-51, resolve-52, resolve-53, resolve-54, resolve-55, resolve-56, resolve-12, resolve-13, resolve-14, resolve-49

## Context

After an extraction with session history of a small calculator, `resolve` wrote twelve questions: one bundle asking to accept what the code does, and eleven about details for which it already had a sensible suggestion. The user does not want this. What neither history nor code explains may stay as it is, a spec need not be perfect, and single points can be changed later through the inbox.

## Decision

Findings from an extraction never cause a question. The user's own past instruction wins over the code, otherwise today's behavior is taken over, an evident defect gets the conventional correct behavior, and meaningless details are left out. A rule that differs from the software is `planned` in a feature event. For all other inbox content the resolver decides as well; structural choices it cannot rank go to the architecture comparison. Only a fact or literal text that nobody but the user can know, without a usable stand-in, is still asked. The project settings `confirmFeatures` and `requireReasons` keep working for features, because the user switches them on.

## Consequences

One `extract` and one `resolve` give a finished blueprint. A wrong choice is possible; it is visible in a decision of origin AI and in the summary and is corrected by a note. The question format, the numbering, the answer command and the limit per round stay for the remaining cases.

## Alternatives considered

- Keep the bundle question and drop only the individual ones (rejected: it still needs an answer for something that already exists).
- Take the suggested answers automatically after writing the questions (rejected: a detour with the same result).
- Forbid questions completely (rejected: a missing literal text would be invented).
