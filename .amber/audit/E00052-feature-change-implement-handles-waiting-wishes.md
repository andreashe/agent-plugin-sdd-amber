# E00052 – Implement handles waiting wishes

- Kind: feature-change
- Date: 2026-12-29
- Source: prompt
- Areas: implement, api, docs
- Rules: implement-36, implement-37, implement-38, implement-39, implement-40, api-82, docs-24
- Decisions: D00153, D00154
- Comparison: —
- Relates to: E00012

## Summary
Starting a build now clarifies fresh wishes and given answers beforehand, so a single command is enough.

## Business reason
Users expect the build command to include what they have just written down. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00052.R1 | Typing the build command also handles fresh wishes and given answers beforehand. | see business reason | prompt | implement-36, implement-37, api-82 |
| E00052.R2 | No extra setting exists; an inbox without news leads straight to the build. | see business reason | prompt | implement-36, implement-37 |
| E00052.R3 | A narrowed or continued build does not touch the inbox but mentions what waits there. | see business reason | prompt | implement-38 |
| E00052.R4 | Results of the preceding clarification appear in the closing report. | see business reason | prompt | implement-39 |
| E00052.R5 | One unanswered point holds back only the rules it is about. | see business reason | prompt | implement-40 |
| E00052.R6 | The documentation explains the cases in a table and the README offers the shortcut in its quick start. | see business reason | prompt | docs-24 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| implement-36 | Started without arguments and without an unfinished run, the skill runs `resolve` once before the build when something new waits for it, and then builds in the same run; there is no setting for this. |
| implement-37 | New wishes (in the requests file, in the exchange file, or as notes from a person or another system) and answered questions wait for `resolve`; findings of extraction and review, unanswered questions and a wish that an unanswered question refers to do not. While a run is unfinished, nothing is resolved first. |
| implement-38 | With an area, a feature or rule IDs as arguments, or with an unfinished run, the skill leaves the inbox alone and names the waiting wishes in its summary. |
| implement-39 | The final summary names the choices `resolve` made and the questions it left; when `resolve` could not work, nothing is built and the reason is shown. |
| implement-40 | A run starts only when validation passes, no rebuild is in progress and a test command is configured or can be chosen by the run (rule implement-29). Rules an unanswered question is about are left out and named; the start is refused when no other rule remains or when the rules or the feature were selected explicitly. |
| api-82 | The `preflight` command names the wishes and the answered questions that wait for `resolve` and reports whether `resolve` has to run before a build. |
| docs-24 | The user documentation shows in a table what `implement` does with waiting wishes in each case, and the quick start of the `README.md` shows the short way with `implement` alone. |

## Assumptions
None.
