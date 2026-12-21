"""Rendering of ``result.md``, the decision record text and the sections of the ``architecture`` audit event.

``result.md`` starts with header lines that :mod:`sdd_amber.blueprint.comparisons` reads::

    - Winner: b
    - Decision: D00012
    - Passes agreed: yes | no | not judged
    - Tie-break: none | structure | build-effort | scenario-average | variant-a (candidates ...)
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sdd_amber.arch.state import CRITERIA
from sdd_amber.blueprint import mdtable
from sdd_amber.blueprint.spec import DASH

TIE_RULES = {"none": "none", "structure": "the variant without cycles and layer violations",
             "build-effort": "the lower build effort (fewer new components and interfaces)",
             "scenario-average": "the lower average scenario count", "variant-a": "variant a (still tied)"}


def _cell(text: Any) -> str:
    return mdtable.escape(" ".join(str(text).split()))


def _score(value: Optional[float]) -> str:
    return DASH if value is None else "%.2f" % value


def agreed_text(state: Dict[str, Any]) -> str:
    scoring = state.get("scoring") or {}
    if scoring.get("noAlternative"):
        return "not judged"
    return "yes" if scoring.get("agreed") else "no"


def tie_text(scoring: Dict[str, Any]) -> str:
    tie = scoring.get("tieBreak") or {"rule": "none"}
    if tie.get("rule", "none") == "none":
        return "none"
    return "%s (%s; tied within %s: %s)" % (tie["rule"], TIE_RULES.get(tie["rule"], tie["rule"]),
                                             scoring.get("tieMargin"), ", ".join(tie.get("candidates") or []))


def excluded_reason(metrics_entry: Dict[str, Any], scoring: Dict[str, Any], letter: str) -> Optional[str]:
    if metrics_entry.get("excluded"):
        if metrics_entry.get("excludedReason") == "knock-out":
            return "knock-out K1, uncovered: %s" % ", ".join(metrics_entry.get("uncoveredRules") or [])
        return "invalid variant file: %s" % "; ".join((metrics_entry.get("problems") or [])[:3])
    violation = (scoring.get("constraintViolations") or {}).get(letter)
    if violation:
        return "knock-out K1, contradicts a constraint: %s" % violation
    return None


def result_markdown(state: Dict[str, Any], metrics: Dict[str, Any], score_files: Dict[int, Dict[str, Any]],
                    decision_id: str, folder_rel: str) -> str:
    scoring = state.get("scoring") or {}
    entries = metrics.get("variants", {})
    letters = sorted(entries)
    winner = scoring.get("winner")
    out = ["# %s \u2013 %s" % (state["id"], state["topic"]), "",
           "- Winner: %s" % (winner or "none"),
           "- Decision: %s" % decision_id,
           "- Passes agreed: %s" % agreed_text(state),
           "- Tie-break: %s" % tie_text(scoring),
           "- Trigger: %s" % (state.get("trigger") or DASH),
           "- Started by: %s" % state.get("startedBy", "ai"),
           "- Areas: %s" % (", ".join(state.get("areas") or []) or DASH),
           "- Rules in scope: %s" % (", ".join(metrics.get("rulesInScope") or []) or DASH),
           "- Date: %s" % state.get("created", ""), ""]
    if scoring.get("noAlternative"):
        out += ["Only one viable variant: no real alternative. The judging passes were skipped.", ""]
    passes = sorted(int(n) for n in (scoring.get("passes") or {}))
    out += ["## Final scores", "",
            "| Variant | Title | %s | Final | Excluded |" % " | ".join("Pass %d" % n for n in passes) if passes
            else "| Variant | Title | Final | Excluded |",
            "|---|---|%s---|---|" % ("---|" * len(passes))]
    for letter in letters:
        reason = excluded_reason(entries[letter], scoring, letter)
        cells = [letter + (" (winner)" if letter == winner else ""), _cell(entries[letter].get("title", ""))]
        cells += [_score((scoring["passes"][str(n)]["weighted"]).get(letter)) for n in passes]
        cells += [_score((scoring.get("final") or {}).get(letter)), "yes: " + _cell(reason) if reason else "no"]
        out.append(mdtable.render_row(cells))
    out.append("")
    if passes:
        weights = scoring.get("weights") or {}
        out += ["## Scores per criterion", ""]
        for number in passes:
            data = score_files.get(number) or {}
            judged = sorted((data.get("variants") or {}).keys())
            out += ["### Pass %d (order %s; model %s)" % (number, ", ".join(data.get("order") or []),
                                                          (state.get("models") or {}).get(
                                                              "architect" if number == 3 else "judge")), "",
                    "| Criterion | Weight | %s |" % " | ".join(judged), "|---|---|%s" % ("---|" * len(judged))]
            for criterion, _, title in CRITERIA:
                out.append("| %s %s | %s | %s |" % (criterion, title, weights.get(criterion, ""), " | ".join(
                    str(data["variants"][v][criterion]["score"]) for v in judged)))
            out.append("| Weighted | | %s |" % " | ".join(
                _score(scoring["passes"][str(number)]["weighted"].get(v)) for v in judged))
            out += ["", "Evidence:", ""]
            for v in judged:
                for criterion, _, _ in CRITERIA:
                    item = data["variants"][v][criterion]
                    out.append("- %s %s (%d): %s" % (v, criterion, item["score"], " ".join(item["evidence"].split())))
            for v, text in sorted((data.get("constraintViolations") or {}).items()):
                out.append("- %s constraint violation: %s" % (v, " ".join(str(text).split())))
            out.append("")
    out += ["## Metrics", "", "| Metric | %s |" % " | ".join(letters), "|---|%s" % ("---|" * len(letters))]
    rows = [("Components", "components"), ("Interfaces", "interfaces"), ("Dependencies", "dependencies"),
            ("Max fan-in", "maxFanIn"), ("Max fan-out", "maxFanOut"), ("New components", "newComponents"),
            ("New interfaces", "newInterfaces"), ("Scenario average", "scenarioAverage"),
            ("Components per rule", "componentsPerRule")]
    for label, key in rows:
        out.append("| %s | %s |" % (label, " | ".join(
            DASH if entries[v].get(key) is None else str(entries[v].get(key)) for v in letters)))
    out.append("| Cycles | %s |" % " | ".join(
        "; ".join(" > ".join(c) for c in entries[v].get("cycles") or []) or "none" for v in letters))
    out.append("| Layer violations | %s |" % " | ".join(
        "; ".join("%s > %s" % (x["from"], x["to"]) for x in entries[v].get("layerViolations") or []) or "none"
        for v in letters))
    out += ["", "## Files", "", "- Folder: `%s/`" % folder_rel,
            "- `brief.md`, %s, `metrics.json`%s" % (", ".join("`variant-%s.json`" % v for v in letters),
                                                    "".join(", `scores-%d.json`" % n for n in passes)), ""]
    return "\n".join(out)


def why_lines(state: Dict[str, Any], score_files: Dict[int, Dict[str, Any]]) -> List[str]:
    """The two or three criteria that made the difference between the winner and the runner-up."""
    scoring = state.get("scoring") or {}
    winner = scoring.get("winner")
    lines = ["Passes agreed: %s." % agreed_text(state)]
    if scoring.get("noAlternative"):
        lines.append("Only one viable variant: no real alternative.")
        return lines
    ranking = [v for v in scoring.get("ranking") or [] if v != winner
               and v not in (scoring.get("constraintViolations") or {})]
    if not ranking:
        lines.append("All other variants were excluded.")
        return lines
    runner = ranking[0]
    weights = scoring.get("weights") or {}
    passes = sorted(score_files)
    differences = []
    for criterion, _, title in CRITERIA:
        mine = sum(score_files[n]["variants"][winner][criterion]["score"] for n in passes) / float(len(passes))
        other = sum(score_files[n]["variants"][runner][criterion]["score"] for n in passes) / float(len(passes))
        differences.append((-(weights.get(criterion, 0) * (mine - other)), criterion, title, mine, other))
    differences.sort()
    for weight_diff, criterion, title, mine, other in differences[:3]:
        if weight_diff >= 0:
            break
        evidence = " ".join(score_files[passes[0]]["variants"][winner][criterion]["evidence"].split())
        lines.append("- %s %s: %s %.1f vs. %s %.1f. %s" % (criterion, title, winner, mine, runner, other, evidence))
    tie = tie_text(scoring)
    if tie != "none":
        lines.append("Tie-break: %s." % tie)
    return lines


def event_result_rows(metrics: Dict[str, Any], scoring: Dict[str, Any]) -> str:
    rows = ""
    for letter in sorted(metrics.get("variants", {})):
        entry = metrics["variants"][letter]
        excluded = excluded_reason(entry, scoring, letter) is not None
        final = (scoring.get("final") or {}).get(letter)
        label = letter + (" (winner)" if letter == scoring.get("winner") else "")
        rows += "| %s | %s | %s | %s |\n" % (label, _cell(entry.get("title", "")),
                                             DASH if excluded or final is None else "%.2f" % final,
                                             "yes" if excluded else "no")
    return rows


def decision_sections(state: Dict[str, Any], metrics: Dict[str, Any], winner_data: Dict[str, Any],
                      folder_rel: str) -> Dict[str, str]:
    scoring = state.get("scoring") or {}
    winner = scoring.get("winner")
    final = scoring.get("final") or {}
    context = ("Architecture comparison %s on \"%s\" (trigger %s, started by %s). Areas: %s. Rules in scope: %s. "
               "Comparison folder: `%s/` (details in `%s/result.md`)." % (
                   state["id"], state["topic"], state.get("trigger") or DASH, state.get("startedBy", "ai"),
                   ", ".join(state.get("areas") or []) or DASH, ", ".join(metrics.get("rulesInScope") or []) or DASH,
                   folder_rel, folder_rel))
    if scoring.get("noAlternative"):
        score_text = "No real alternative: only one viable variant, not judged."
    else:
        passes = scoring.get("passes") or {}
        score_text = "Final score %.2f (passes: %s; passes agreed: %s; tie-break: %s)." % (
            final.get(winner, 0.0), ", ".join("%.2f" % passes[n]["weighted"][winner] for n in sorted(passes)),
            agreed_text(state), tie_text(scoring))
    decision = "Variant %s \u2013 %s. %s %s" % (winner, winner_data.get("title", ""),
                                               " ".join(str(winner_data.get("summary", "")).split()), score_text)
    consequences = []
    for item in winner_data.get("externalDependencies") or []:
        consequences.append("- External dependency %s (%s)%s." % (item.get("name"), item.get("purpose"),
                                                                  ", new" if item.get("new") else ""))
    if winner_data.get("dataChanges"):
        consequences.append("- Data: %s" % " ".join(str(winner_data["dataChanges"]).split()))
    for risk in winner_data.get("risks") or []:
        consequences.append("- Risk: %s" % " ".join(str(risk).split()))
    alternatives = []
    if scoring.get("noAlternative"):
        alternatives.append("- No real alternative: only one viable variant.")
    for letter in sorted(metrics.get("variants", {})):
        if letter == winner:
            continue
        entry = metrics["variants"][letter]
        reason = excluded_reason(entry, scoring, letter)
        detail = "excluded (%s)" % reason if reason else "final score %.2f" % final.get(letter, 0.0)
        alternatives.append("- Variant %s \u2013 %s: %s." % (letter, entry.get("title", ""), detail))
    return {"context": context, "decision": decision,
            "consequences": "\n".join(consequences) or "None beyond the structure of the variant.",
            "alternatives": "\n".join(alternatives) or "None."}
