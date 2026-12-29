# Release

<!-- amber:area id=release -->

## Purpose
The skill `/sdd-amber:release` determines what changed since the last release from the blueprint, proposes the next version, writes `CHANGELOG.md` and stamps the version into rules and decisions. It serves the user who ships a version, and it never touches git.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| release-1 | Added changes are the rules whose `Since` is unreleased. | implemented | 0.1.0 | test | — |
| release-2 | Removed changes are the rules removed by a decision whose version is unreleased. | implemented | 0.1.0 | test | — |
| release-3 | Changed, deprecated and security changes come from the decisions whose version is unreleased, classified by the model from the decision text. | implemented | 0.1.0 | test | — |
| release-4 | Rules that are still planned are not part of a release. | implemented | 0.1.0 | test | — |
| release-5 | When the blueprint has validation errors, the release stops. | implemented | 0.1.0 | test | — |
| release-6 | The proposed bump is major when a non-removed rule or fixed requirement in `api` or `integrations` was removed or replaced, or a contract file changed incompatibly. | implemented | 0.1.0 | test | — |
| release-7 | The proposed bump is minor when new rules became implemented. | implemented | 0.1.0 | test | — |
| release-8 | ~~The proposed bump is patch when nothing in the blueprint is unreleased; the skill then asks what was fixed and may offer read-only git subjects as suggestions for the user to confirm or edit.~~ | removed | 0.1.0 | test | D00111 |
| release-9 | While the version is below 1.0.0, breaking changes raise the minor version, and the first release is proposed as 0.1.0. | implemented | 0.1.0 | test | — |
| release-10 | ~~The user can confirm or change the proposed version, or give it as the skill argument.~~ | removed | — | test | D00111 |
| release-11 | The new changelog section follows Keep a Changelog (Added, Changed, Deprecated, Removed, Fixed, Security), newest first, and the file is created with the standard header when it does not exist. | implemented | unreleased | test | — |
| release-12 | Entries are written in user language from the rule texts, with the rule IDs in parentheses, and rules belonging to a feature event are grouped under the feature's title. | implemented | 0.1.0 | test | — |
| release-13 | Applying a version replaces `unreleased` in the `Since` column of the affected rules and the `Version` line of the affected decisions, regenerates the indexes and updates the project version in `amber.json`. | implemented | 0.1.0 | test | — |
| release-14 | ~~The release never bumps version numbers in project files unless the user confirms, and never creates a tag or a commit.~~ | removed | 0.1.0 | test | D00111 |
| release-15 | The skill takes the proposed version or the argument without asking, and for a patch release lists the fixes from the blueprint and read-only git subjects. | implemented | 0.1.0 | test | D00111 |
| release-16 | Version numbers in project files change only with the argument `--bump-files`; the release never creates a tag or a commit. | implemented | 0.1.0 | test | D00111 |
| release-17 | The release skill can be started by the model as well as by the user. | implemented | 0.1.0 | test | D00114 |
| release-18 | A release stops and names the open requirements when a feature with rules in this release has a requirement that is not proven; features without rules in this release do not matter. | implemented | 0.2.0 | test | D00139 |
| release-19 | The user can accept named open requirements for a release with an option, which is recorded; the project setting `release.requireCoverage` (on by default) switches the stop off. No skill accepts a gap by itself. | implemented | 0.2.0 | test | D00139 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| release-F1 | ~~The skill is named `release`, is started as `/sdd-amber:release`, can be started only by the user, and accepts the optional argument `[version]`.~~ | removed | — | test | build-instructions-v2.md section 5.0 and 5.7; D00142 |
| release-F2 | The file `CHANGELOG.md` lives outside `.amber/` and is never used as a source of the blueprint. | implemented | unreleased | test | build-instructions-v2.md section 5.7 |
| release-F3 | The skill is named `release`, is started as `/sdd-amber:release`, can be started by the user and by the model, and accepts the optional arguments `[version] [--bump-files]`. | implemented | unreleased | test | build-instructions-v2.md section 5.0 and 5.7; D00114; D00142 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| release-1, release-2, release-3, release-4, release-5 | Changes must be found deterministically; reading git history or asking the model would be guesswork. | stated | D00001 |
| release-6, release-7, release-8, release-9, release-10 | A version number must tell users how risky an update is. | stated | D00007 |
| release-11, release-12, release-13, release-14 | The changelog is read by users of the software, so it speaks their language and is never a source. | stated | D00004 |
| release-F1, release-F2 | Skill name and arguments are user mandates. | stated | D00001 |
| release-15, release-16 | A release must run unattended; changing project files stays opt-in. | stated | D00111 |
| release-17 | The implement skill starts the release automatically. | stated | D00114 |
| release-18, release-19 | The user wants to rely on it that every wish is built and proven, with as little checking of their own as possible and without long runs. | stated | D00139 |
| release-F3 | A finished build run releases without another command. | derived | D00142 |

## Out of scope
Publishing, tagging, committing, and changing version numbers in project files without confirmation.

## Open points
None.
