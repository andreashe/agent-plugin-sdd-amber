# Copy

<!-- amber:layer id=copy -->

## Purpose
Language, tone and wording of everything people read: skill texts, messages, documentation. The plugin is written in English.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| copy-1 | All files, code, comments, documentation and messages of the plugin are in English. | implemented | unreleased | review | — |
| copy-2 | An error message states what is wrong and which command or step comes next. | implemented | unreleased | review | — |
| copy-3 | Every skill ends with a short summary of what changed and a concrete next command the user can type. | implemented | unreleased | review | — |
| copy-4 | The managed rulebook text uses imperative sentences with the most important rules first and explains no history. | implemented | unreleased | review | — |
| copy-5 | Documentation uses short sentences, concrete examples and no marketing language. | implemented | unreleased | review | — |
| copy-6 | The terms blueprint, area, layer, rule, fixed requirement, decision, inbox, event and requirement are used consistently, and the word 'integration' is used only for control by other systems. | implemented | unreleased | review | — |
| copy-7 | A skill's description says what it does and when to use it in at most 300 characters. | implemented | unreleased | test | — |

## Current tools (replaceable)
None; wording is checked by review.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| copy-1, copy-2, copy-3, copy-4, copy-5, copy-6, copy-7 | The plugin's users and its models read the same texts, so the wording must be short, unambiguous and consistent. | stated | D00012 |

## Out of scope
Translations into other languages.

## Open points
None.
