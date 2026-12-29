# Working with this blueprint
<!-- amber:managed:start version=1 -->
## Hard rules
- NEVER run `git commit`, `git push` or any other git write operation (add, tag, stash, checkout, reset, clone, fetch, pull). Read-only git (status, diff, log, ls-files) is allowed. The user commits.
- NEVER put an uncertain point into a spec. Write it as a note into `.amber/inbox/`; only `/sdd-amber:resolve` processes the inbox.
- NEVER delete or rewrite a decision record. Supersede it with a new one.
- NEVER set a rule to `implemented` by editing the table. Run `sdd-amber rules promote <rule-id …>`.

## Precedence
- `spec.md` is the current truth. `decisions/` hold history and reasons. Everything else comes after.
- `CHANGELOG.md`, `docs/` and the source code are outputs. Never use them as a source for the blueprint.

## Before any change (routing)
1. Read `behavior/overview.md`. Pick the affected area(s).
2. Read only those `spec.md` files and the decision index entries named by the affected rules. Never load the whole blueprint.

## When the full workflow applies
| Change | Do |
|---|---|
| Rule or fixed requirement in `behavior/` added, replaced or removed | Full workflow below |
| Bug fix where code violates an existing rule | One tagged test (red), then the fix (green); no rule change |
| Layer rule added or changed | Rule in the layer spec (`Verify: review`) and a decision if a choice was made; no red tests |
| Refactoring, renaming, formatting, comments, docs, tests only | No workflow; end your answer with `Blueprint unchanged: <reason>` |

## Feature workflow
1. Write the new rules into `spec.md` with status `planned` (`Since: —`), plus their `Rationale` entries.
2. Record the request: `sdd-amber audit new --kind feature` (`feature-change` with `--relates` for a change to an earlier feature). Write a fresh neutral summary and atomic requirements (one verifiable expectation each, new wording). NEVER copy the user's own wording.
3. Write the tests (red), each tagged with its rule ID. Then write the code (green).
4. Run `sdd-amber rules promote <rule-id …>`. Never end a turn with finished work that is still `planned`.
5. Update `docs/` per `layers/docs` if behavior changed.
- To build planned rules from the inbox use `/sdd-amber:implement`.

## Rules, decisions, mandates
- A rule changes behavior: mark the old rule `removed` (struck through), add a new rule with a new ID, link both in a decision. Never edit it in place. Wording-only fixes may edit in place.
- Rule IDs are `<area>-<n>`, fixed requirements `<area>-F<n>`. Never reuse or renumber an ID.
- Every choice between alternatives needs a decision: `sdd-amber decision new --area <id> --title "<title>"`. Never pick a decision ID yourself. Then fill in Context, Decision, Consequences, Alternatives.
- When the user gives a literal instruction (a format, command line or value), record it as a fixed requirement with its source. Keep literal material under `attachments/`.
- Every rule needs its business reason in the `Rationale` section of its spec when one is known (basis `stated` or `derived`). Never drop a reason and never invent one; write `not stated`.
- Generated files (`decisions/index.md`, `audit/**`, `status.json`) are written only by `sdd-amber`. Run `sdd-amber index` after changes.

## Architecture triggers
Before writing rules or code, check `layers/tech`. If one applies, start `/sdd-amber:architect <topic>` without asking, then continue with the winner's decision.
| ID | Trigger |
|---|---|
| T1 | Supersedes or contradicts a non-superseded `layers/tech` decision |
| T2 | New external dependency of architectural weight (framework, storage, broker, service, runtime, language) |
| T3 | Touches the code of 3 or more areas at once |
| T4 | Persisted data or a contract changes incompatibly |
| T5 | New top-level module or layer, or changed communication between modules |
No comparison when the user prescribed the solution (record it as a decision with `Origin: user`).

## Tests and the litmus test
- Tag every test with its rule ID in square brackets in the test name, e.g. `test("[fees-3] half fee from July", …)` (pattern: `testRuleTagPattern` in `amber.json`).
- Litmus test for every spec sentence: would it still be true if the code were rewritten from scratch, even in another language? If not, it is implementation and does not belong in a spec. OK: "A child pays 30 EUR per year." Not OK: "`calculateFee()` uses a dictionary lookup."

## What this folder is
`.amber/` is the blueprint of this project: the what and the why, in plain language, separate from the code. It lets the software be maintained and rebuilt from its rules and tests. Read `.amber/inbox/requests.md` to see where new wishes go.
<!-- amber:managed:end -->

## Areas and layers
<!-- amber:generated:start -->
Areas (`behavior/<area>/spec.md`):
- `init` – Sets up the blueprint in a project, the reference blocks and the project settings.
- `presets` – Lists and installs standard practices (presets) into empty layers.
- `extract` – Recovers candidate rules from an existing project, session history and code, into the inbox.
- `resolve` – Processes the inbox: decides open points itself, applies clarified features and answers, writes rules and decisions.
- `status` – Shows where things stand: rules, tests, features, inbox, trust, runs.
- `review` – Quality review of code against the blueprint by a fresh agent with hard checks first.
- `release` – Chooses the next version and writes the changelog from the blueprint.
- `migrate` – Upgrades the blueprint format and the shipped rulebook after plugin updates.
- `rebuild-config` – Exports a blueprint into one folder and imports it into a new project, ready for a rebuild.
- `rebuild` – Rebuilds the software from the blueprint through a state machine with deterministic gates.
- `architect` – Compares up to three architecture variants with scripted checks and a scored rubric.
- `implement` – Builds the planned rules of ready features per area without asking questions.
- `hooks` – The four hooks and the launcher: session line, guard, edit log and lint, stop check.
- `data` – The blueprint's file formats, the format version and the rules for keeping them consistent.
- `api` – The command-line contract, machine interface, JSON documents and the hook input and output contract.
- `integrations` – External things the plugin uses: Claude Code mechanics, read-only git, Python, project commands.
- `notify` – Sends the generated documents to other systems when they change.
Layers (`layers/<layer>/spec.md`):
- `design` – Not applicable in the visual sense: the plugin has no graphical interface.
- `tech` – The language, structure and platform choices of the plugin and the reasons for them.
- `copy` – Language, tone and wording of everything people read: skill texts, messages, documentation.
- `operations` – How the plugin is distributed, versioned and tested for release.
- `docs` – Rules for how the plugin's documentation is structured.
- `linting` – Language-independent quality rules for the plugin's code and the tools currently chosen for them.
<!-- amber:generated:end -->

## Project-specific rules
- `build-instructions-v2.md` is the origin specification of this blueprint. Decisions D00001–D00041 are its seed decisions; later numbers record choices made while building.
- Developer documentation lives in `docs/developer/`, integration documentation in `docs/integration/`, user documentation in `docs/user/`.
- Test command: `python tests/run.py` (writes `tests/reports/junit.xml`). On this machine use `python`, not `python3`.
- Code areas map to `skills/<name>/**` and `scripts/sdd_amber/<module>/**` as set in `amber.json` `areaPaths`.
- Rules without an audit event ("rules without origin") are expected until the first `sdd-amber audit new` runs in bootstrap step 2.
