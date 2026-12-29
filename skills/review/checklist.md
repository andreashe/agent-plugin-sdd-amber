# Review checklist

Used by `amber-reviewer`. Check only what is in your scope. Report each problem as one finding block (type
`problem`, severity in the notes). A check you cannot perform is reported as unverified, never as passed.

## 1. Hard check results (given in the task)
- [ ] Every check with state `fail` is a finding with its output as evidence.
- [ ] Every check with state `unverified` is one finding "could not be verified: <why>".
- [ ] Rules marked `implemented` or `shortcut` whose tests fail: finding, severity high.

## 2. Compliance
- [ ] Every non-superseded decision of `layers/tech` is respected by the code (language, frameworks, storage,
      structure, dependencies). A violation is medium; a violated `Origin: user` decision is high.
- [ ] Every fixed requirement of the areas in scope is reproduced exactly in the code (literal values, formats, command
      lines, names). A deviation is high.
- [ ] Rules of the layers in scope (`design`, `copy`, `operations`, `docs`, `linting`) that the code can be compared
      with are followed.
- [ ] Shortcut decisions (`Status: shortcut`) are still justified; note shortcuts that have outlived their reason.

## 3. Code quality
- [ ] Readability: names, function size, duplication, dead code, comments that contradict the code.
- [ ] Error handling: invalid input, empty data, missing files and external failures are handled as the rules say;
      errors are not swallowed silently.
- [ ] Security: injection (SQL, shell, path), unsafe deserialization, missing authorization checks, secrets or
      credentials in code or config, unsafe defaults, outdated or risky dependencies the project documents.
- [ ] Consistency of code with the specs: behavior the rules do not describe (unspecified behavior), rules the code
      does not implement, rules whose tagged tests do not test what the rule says.

## 4. Spec quality (blueprint)
- [ ] Litmus test: a rule that would be false after rewriting the code in another language (implementation detail in
      `behavior/`) is a finding.
- [ ] Behavior described in a layer, or design described in behavior (for example "the button is red" as a behavior
      rule).
- [ ] Rules without an example where the text leaves room for interpretation (amounts, limits, formats).
- [ ] Rules without a stated reason (`Rationale` entry missing or `not stated`), where the reason would help later
      decisions; and code that defeats the stated reason of a rule.
- [ ] Rules without tagged tests among `Verify: test` rules; tests tagged with unknown rule IDs.
- [ ] Superseded decisions still referenced by non-removed rules.

## 5. Token economy of the blueprint
- [ ] `spec.md` files above 300 lines, an `overview.md` that no longer routes well, a rulebook above 150 lines.
- [ ] Skill or agent files of the project above their line limits (SKILL.md 200, agent prompts 150), if present.

## 6. Static analysis and assumptions
- [ ] Results of linting and static analysis (including heavy tools such as SonarQube when `layers/linting`
      documents how to run them): summarize per tool; do not paste raw output.
- [ ] Assumptions recorded by `implement` runs (`.amber/inbox/implement-assumption-*.md`, and after a finished run the
      unreleased decisions titled "Best-practice assumptions made while building …"): one finding per assumption
      that changes behavior the user may not expect (severity medium), so the user can confirm or correct it.

## Severity
- **high**: wrong behavior, security issue, violated fixed requirement or `Origin: user` decision, failing tests.
- **medium**: violated `layers/tech` rule, missing error handling, spec/code inconsistency, behavior-changing assumption.
- **low**: readability, naming, minor spec-quality or token-economy issues.
