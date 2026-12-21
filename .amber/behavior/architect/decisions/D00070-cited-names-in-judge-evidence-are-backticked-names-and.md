# D00070 – Cited names in judge evidence are backticked names and PascalCase names of any variant

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: architect-21, architect-22

## Context
architect-22 rejects a score file 'in which a cited name does not exist in the variant'. Free evidence text also contains ordinary capitalised words, technology names and IDs, so 'cited name' needs a definition that a script can check without false rejections.

## Decision
A cited name is (1) every token in backticks, split at arrows, commas, slashes, 'and' and 'via'; each piece must be a component, interface, external dependency or layer of the scored variant, or a rule, decision, scenario, criterion or comparison ID; and (2) every PascalCase identifier that is a name in any variant of the comparison: it must be a name of the scored variant. In addition each evidence must name at least one part of the scored variant. Other capitalised words are not names.

## Consequences
The rubric and the judge prompt tell the judge to put names in backticks and never to mention names of other variants in the evidence. A judge that confuses variants is caught; prose such as 'JavaScript' or 'PostgreSQL' (when not a name of a variant) never causes a rejection.

## Alternatives considered
- Every capitalised word must be a name: rejected, normal prose would be rejected.
- Only backticked tokens: rejected, a judge mixing up variants without backticks would pass.
