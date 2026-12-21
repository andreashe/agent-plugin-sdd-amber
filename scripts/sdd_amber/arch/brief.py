"""``brief.md`` of a comparison: the first version from ``templates/records/brief.md`` and the parser.

The parser reads what the CLI needs:

* ``## Rules in scope`` - list items ``- <rule-id> – <text>``; the first token of each item is the ID;
* ``## Constraints`` - free text (the judge checks it; listed decision IDs are collected);
* ``## Change scenarios`` - table rows ``| S<n> | <scenario> |``.

A brief that still contains ``TODO`` markers is not finished.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Dict, List, Optional

from sdd_amber import PLUGIN_ROOT
from sdd_amber.blueprint import mdtable
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.blueprint.spec import DASH, RULE_ID_RE
from sdd_amber.init.templating import render
from sdd_amber.platform.fsio import read_text_lf

TEMPLATE = PLUGIN_ROOT / "templates" / "records" / "brief.md"
SCENARIO_RE = re.compile(r"^S\d+$")
MAX_BRIEF_LINES = 100
MIN_SCENARIOS, MAX_SCENARIOS = 3, 5
TODO = "TODO"


def initial_text(bp: Blueprint, comparison_id: str, topic: str, areas: List[str], rules: List[str],
                 trigger: Optional[str], supersedes: List[str], today: Optional[str] = None) -> str:
    entries = bp.entry_map()
    lines = ["- %s \u2013 %s" % (rule_id, entries[rule_id].text) for rule_id in rules if rule_id in entries]
    if not lines:
        lines = ["- TODO: list every non-removed rule and fixed requirement in scope as `- <rule-id> \u2013 <text>`."]
    constraints = ["- TODO: list the `Origin: user` decisions and fixed requirements no variant may contradict, "
                   "or write `None.`"]
    for decision_id in supersedes:
        constraints.append("- %s may be superseded by the winner (a variant that replaces it lists it under "
                           "`supersedes`)." % decision_id)
    return render(read_text_lf(TEMPLATE), {
        "id": comparison_id, "topic": topic, "areas": ", ".join(areas) or DASH, "trigger": trigger or DASH,
        "date": today or date.today().isoformat(),
        "problem": "TODO: describe the problem in a few sentences.",
        "rules_in_scope": "\n".join(lines), "constraints": "\n".join(constraints),
        "scenario_rows": "| S1 | TODO: a typical future change |\n| S2 | TODO |\n| S3 | TODO |\n"})


class Brief:
    def __init__(self) -> None:
        self.rules = []        # type: List[str]
        self.scenarios = []    # type: List[str]
        self.scenario_text = {}  # type: Dict[str, str]
        self.constraints = ""
        self.problems = []     # type: List[str]
        self.warnings = []     # type: List[str]
        self.lines = 0


def _sections(text: str) -> Dict[str, List[str]]:
    result = {}  # type: Dict[str, List[str]]
    current = None
    for line in text.split("\n"):
        if line.startswith("## "):
            current = line[3:].strip().lower()
            result[current] = []
        elif current is not None:
            result[current].append(line)
    return result


def parse(bp: Blueprint, text: str, required_rules: List[str]) -> Brief:
    brief = Brief()
    brief.lines = len([line for line in text.split("\n") if line.strip()])
    if brief.lines > MAX_BRIEF_LINES:
        brief.warnings.append("brief.md has %d lines of content; keep it to about %d" % (brief.lines, MAX_BRIEF_LINES))
    if TODO in text:
        brief.problems.append("brief.md still contains TODO markers")
    sections = _sections(text)
    entries = bp.entry_map()
    for name in ("problem", "rules in scope", "constraints", "change scenarios"):
        if name not in sections:
            brief.problems.append("brief.md has no '## %s' section" % name.capitalize())
    for number, line in enumerate(sections.get("rules in scope", []), 1):
        stripped = line.strip()
        if not stripped.startswith(("- ", "* ")):
            continue
        token = re.split(r"[\s:\u2013,]+", stripped[2:].strip().strip("`*"), 1)[0].strip("`*")
        if TODO in stripped:
            continue
        if not RULE_ID_RE.fullmatch(token):
            brief.problems.append("rules in scope: list item %r does not start with a rule ID" % stripped[:60])
            continue
        entry = entries.get(token)
        if entry is None:
            brief.problems.append("rules in scope: unknown rule %s" % token)
        elif entry.status == "removed":
            brief.problems.append("rules in scope: %s is removed" % token)
        elif token not in brief.rules:
            brief.rules.append(token)
    if not brief.rules and "rules in scope" in sections:
        brief.problems.append("brief.md lists no rule in scope")
    for rule_id in required_rules:
        if rule_id not in brief.rules:
            brief.problems.append("rules in scope: %s (given to arch new) is missing" % rule_id)
    brief.constraints = "\n".join(sections.get("constraints", [])).strip()
    lines = sections.get("change scenarios", [])
    table = mdtable.find_table(lines, 0, len(lines))
    for _, cells in (table[2] if table else []):
        if cells and SCENARIO_RE.match(cells[0].strip()):
            scenario = cells[0].strip()
            if scenario in brief.scenarios:
                brief.problems.append("change scenarios: %s is listed twice" % scenario)
                continue
            brief.scenarios.append(scenario)
            brief.scenario_text[scenario] = cells[1].strip() if len(cells) > 1 else ""
    if "change scenarios" in sections and not MIN_SCENARIOS <= len(brief.scenarios) <= MAX_SCENARIOS:
        brief.problems.append("brief.md needs %d to %d change scenarios, found %d" % (
            MIN_SCENARIOS, MAX_SCENARIOS, len(brief.scenarios)))
    return brief
