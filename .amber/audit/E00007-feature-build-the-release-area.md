# E00007 – Build the release area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: release
- Rules: release-1, release-2, release-3, release-4, release-5, release-6, release-7, release-8, release-9, release-10, release-11, release-12, release-13, release-14
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the release area of the plugin: the skill `/sdd-amber:release` determines what changed since the last release from the blueprint, proposes the next version, writes `CHANGELOG.md` and stamps the version into rules and decisions.

## Business reason
Changes must be found deterministically; reading git history or asking the model would be guesswork. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00007.R1 | Added changes are the rules whose `Since` is unreleased. | see business reason | prompt | release-1 |
| E00007.R2 | Removed changes are the rules removed by a decision whose version is unreleased. | see business reason | prompt | release-2 |
| E00007.R3 | Changed, deprecated and security changes come from the decisions whose version is unreleased, classified by the model from the decision text. | see business reason | prompt | release-3 |
| E00007.R4 | Rules that are still planned are not part of a release. | see business reason | prompt | release-4 |
| E00007.R5 | When the blueprint has validation errors, the release stops. | see business reason | prompt | release-5 |
| E00007.R6 | The proposed bump is major when a non-removed rule or fixed requirement in `api` or `integrations` was removed or replaced, or a contract file changed incompatibly. | see business reason | prompt | release-6 |
| E00007.R7 | The proposed bump is minor when new rules became implemented. | see business reason | prompt | release-7 |
| E00007.R8 | The proposed bump is patch when nothing in the blueprint is unreleased; the skill then asks what was fixed and may offer read-only git subjects as suggestions for the user to confirm or edit. | see business reason | prompt | release-8 |
| E00007.R9 | While the version is below 1.0.0, breaking changes raise the minor version, and the first release is proposed as 0.1.0. | see business reason | prompt | release-9 |
| E00007.R10 | The user can confirm or change the proposed version, or give it as the skill argument. | see business reason | prompt | release-10 |
| E00007.R11 | The new changelog section follows Keep a Changelog (Added, Changed, Deprecated, Removed, Fixed, Security), newest first, and the file is created with the standard header when it does not exist. | see business reason | prompt | release-11 |
| E00007.R12 | Entries are written in user language from the rule texts, with the rule IDs in parentheses, and rules belonging to a feature event are grouped under the feature's title. | see business reason | prompt | release-12 |
| E00007.R13 | Applying a version replaces `unreleased` in the `Since` column of the affected rules and the `Version` line of the affected decisions, regenerates the indexes and updates the project version in `amber.json`. | see business reason | prompt | release-13 |
| E00007.R14 | The release never bumps version numbers in project files unless the user confirms, and never creates a tag or a commit. | see business reason | prompt | release-14 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| release-1 | Added changes are the rules whose `Since` is unreleased. |
| release-2 | Removed changes are the rules removed by a decision whose version is unreleased. |
| release-3 | Changed, deprecated and security changes come from the decisions whose version is unreleased, classified by the model from the decision text. |
| release-4 | Rules that are still planned are not part of a release. |
| release-5 | When the blueprint has validation errors, the release stops. |
| release-6 | The proposed bump is major when a non-removed rule or fixed requirement in `api` or `integrations` was removed or replaced, or a contract file changed incompatibly. |
| release-7 | The proposed bump is minor when new rules became implemented. |
| release-8 | The proposed bump is patch when nothing in the blueprint is unreleased; the skill then asks what was fixed and may offer read-only git subjects as suggestions for the user to confirm or edit. |
| release-9 | While the version is below 1.0.0, breaking changes raise the minor version, and the first release is proposed as 0.1.0. |
| release-10 | The user can confirm or change the proposed version, or give it as the skill argument. |
| release-11 | The new changelog section follows Keep a Changelog (Added, Changed, Deprecated, Removed, Fixed, Security), newest first, and the file is created with the standard header when it does not exist. |
| release-12 | Entries are written in user language from the rule texts, with the rule IDs in parentheses, and rules belonging to a feature event are grouped under the feature's title. |
| release-13 | Applying a version replaces `unreleased` in the `Since` column of the affected rules and the `Version` line of the affected decisions, regenerates the indexes and updates the project version in `amber.json`. |
| release-14 | The release never bumps version numbers in project files unless the user confirms, and never creates a tag or a commit. |

## Assumptions
None.
