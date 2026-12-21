# D00060 – Layer description in the README is the first sentence of the layer purpose

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: data-73

## Context
data-73 asks for a short description per area and layer in the generated README block. Areas have a description in the overview table; layers have none.

## Decision
The layer description is the first sentence of the Purpose section of the layer spec. The area description is the description column of the overview row.

## Consequences
The generated README block for layers changed wording once from the hand-written version. Layer specs must start their Purpose with a sentence that works as a one-line description.

## Alternatives considered
- A description field in amber.json: rejected, a second place to keep in sync.
- Hand-written descriptions inside the generated block: rejected, they would be overwritten.
