# D00124 – The rebuild runs through to finished software without a default pause

- Status: accepted
- Date: 2026-12-23
- Version: unreleased
- Origin: user
- Supersedes: D00122
- Rules: rebuild-config-29, rebuild-config-30, rebuild-config-31, rebuild-config-38, rebuild-config-43, rebuild-config-44, rebuild-52, rebuild-53, rebuild-54

## Context
After the first real rebuild with a changed technology the user found a changelog and several notes in the inbox, but no software. The run had stopped after the architecture, because the import switched the pause on whenever the technology was free. The user expects one start of the rebuild to create the software.

## Decision
The import still asks only for the aspects to change and uses defaults for the rest (taken over from D00122), including old code not being used. The pause after the architecture is off by default in every case; who wants it sets it in `rebuild.md` or in the answers file. A pause that was asked for says first that no software exists yet. The changelog of the source is placed in the project root only when the rebuild is finished, and the open points noted by the agents end up in one file.

## Consequences
A new architecture is seen only at the end, unless the pause is switched on. The comparison, the decision records and the report still document it. A project that was prepared before this change keeps its setting in `rebuild.md`.

## Alternatives considered
- Keeping the pause with a clearer message: rejected, the user expects no further interaction after the import.
- Asking about the pause during the import: rejected, the import asks one question only.
- Leaving out the changelog of the source: rejected, it is the history of the product.
