"""A fake project for the implement tests (builds on the B08 fixture :mod:`rebuild_fixture`).

The project has the areas ``fees`` and ``members`` with planned rules (``fees-1``, ``fees-2``, the fixed requirement
``fees-F1``, ``members-1`` and the review rule ``members-2``) of one ready feature event (path A, ``Source: prompt``),
a ``runner.py`` test command that reads ``fake/results.json`` (see the B08 fixture). The tests
play the agents: the "test writer" writes tagged test files and the "implementer" turns the cases green.
"""
import json
import os
import subprocess
import sys

from helpers import ROOT, read, rule, run_cli, write
from rebuild_fixture import AREA_TESTS, RUNNER, RebuildBase

from sdd_amber.blueprint import config as cfg
from sdd_amber.runs import clock

REQUIREMENTS = [
    {"text": "The yearly fee of a child is thirty euros.", "reason": None, "from": None, "type": "rule",
     "rules": ["fees-1"]},
    {"text": "Large families pay a reduced fee.", "reason": None, "from": None, "type": "rule",
     "rules": ["fees-2"]},
    {"text": "Amounts are always shown in the euro currency.", "reason": None, "from": None, "type": "fixed",
     "rules": ["fees-F1"]},
    {"text": "Households share one billing address.", "reason": None, "from": None, "type": "rule",
     "rules": ["members-1", "members-2"]}]
DRAFT = ("Please set the club price for kids to thirty euros and give big households a lower price.\n"
         "Show money in euro. Households share an address.\n")


class ImplementBase(RebuildBase):
    """``self.root`` is the project and the place the run happens (``self.target`` points to it too)."""

    def setUp(self):
        super().setUp()
        self.target = self.root
        self.make_blueprint(areas=("fees", "members"))
        self.set_spec("fees", rules=[rule("fees-1", "A child pays 30 EUR per year."),
                                     rule("fees-2", "Families get 20% off.")],
                      fixed=[rule("fees-F1", "Fees are shown in EUR.")])
        self.set_spec("members", rules=[rule("members-1", "A family shares a billing address."),
                                        rule("members-2", "Member names are shown politely.", verify="review")])
        config = self.config()
        config.update({"areaPaths": {"fees": ["src/fees/**"], "members": ["src/members/**"]},
                       "testPaths": ["tests/**"], "testCommand": [sys.executable, "runner.py"],
                       "testReport": {"format": "junit", "path": "reports/junit.xml"}, "lintOnEdit": False,
                       "implement": {"reviewRounds": 0}})  # the review loop has its own tests (ReviewLoopTests)
        self.save_config(config)
        write(self.root / "runner.py", RUNNER)
        self.write_results()
        self.event = self.make_event(["fees-1", "fees-2", "fees-F1", "members-1", "members-2"])
        self.reindex()

    # -- setup helpers -------------------------------------------------------------------------------------------
    def make_event(self, rules, kind="feature", title="Fees", relates=None, requirements=None):
        """A ``prompt`` event (path A) written through ``audit new``; returns its ID."""
        write(self.root / ".amber" / ".state" / "audit-draft-source.md", DRAFT)
        wanted = set(rules)
        items = requirements or [dict(item, rules=[r for r in item["rules"] if r in wanted])
                                 for item in REQUIREMENTS if wanted & set(item["rules"])]
        path = write(self.tmp / ("req-%s.json" % title), json.dumps(items))
        args = ["audit", "new", "--kind", kind, "--title", title, "--rules", ",".join(rules), "--source", "prompt",
                "--summary", "The club defines how fees and households work.", "--requirements-file", str(path),
                "--json"]
        if relates:
            args += ["--relates", relates]
        code, out, err = run_cli(args, self.root)
        self.assertEqual(code, 0, out + err)
        return self.last_event_id()

    def last_event_id(self):
        names = sorted(p.name for p in (self.root / ".amber" / "audit").glob("E*.md"))
        return names[-1].split("-")[0]

    def event_path(self, event_id):
        return next((self.root / ".amber" / "audit").glob(event_id + "-*.md"))

    def make_inbox_event(self, readiness, rules=("fees-1", "fees-2", "fees-F1", "members-1", "members-2")):
        """An event from the inbox with the given Readiness text (written into the file)."""
        event_id = self.make_event(list(rules), title="Inbox feature")
        path = self.event_path(event_id)
        text = read(path).replace("- Source: prompt", "- Source: inbox:archive/2026-12-21/note.md")
        text = text.replace("Path A, checked by Claude.", readiness)
        write(path, text)
        return event_id

    def iimpl(self, *args):
        return self.cli_json(self.root, "implement", *args)

    def start(self, *args, expect=0):
        code, doc, err = self.iimpl("start", *args)
        self.assertEqual(code, expect, (doc, err))
        return doc

    def inext(self):
        code, doc, err = self.iimpl("next")
        self.assertEqual(code, 0, (doc, err))
        return doc

    def iadvance(self, expect=None):
        code, doc, err = self.iimpl("advance")
        if expect is not None:
            self.assertEqual(code, expect, (doc, err))
        return code, doc

    def state(self):
        return json.loads(read(self.root / ".amber" / ".state" / "implement-state.json"))

    def state_path(self):
        return self.root / ".amber" / ".state" / "implement-state.json"

    def lock_lines(self):
        path = self.root / ".amber" / ".lock-tests"
        return [line for line in read(path).split("\n") if line.strip()] if path.is_file() else None

    def rule_status(self, rule_id):
        from sdd_amber.blueprint.model import Blueprint
        return Blueprint(self.root).entry_map()[rule_id].status

    def play(self, doc):
        step = doc["step"]
        if step["id"] == "red":
            self.do_red(step["area"], [r["id"] for r in doc["inputs"]["rules"]])
        elif step["id"] == "green":
            self.do_green(step["area"], [r["id"] for r in doc["inputs"]["rules"]])
        elif step["id"] == "review":
            findings = getattr(self, "findings_by_round", {}).get(doc["inputs"]["round"], [])
            write(self.root / doc["inputs"]["findingsFile"], json.dumps({"findings": findings, "verdicts": self.verdicts(doc, findings)}))
        elif step["id"] == "strengthen":
            self.do_strengthen(doc)

    def verdicts(self, doc, findings):
        """The reviewer's verdict for every rule the step asks for: met with a place, or not-met with a finding."""
        blamed = {item.get("rule") for item in findings}
        return [{"rule": r, "verdict": "not-met" if r in blamed else "met", "places": [] if r in blamed else self.places(r)}
                for r in doc["inputs"]["verdictRules"]]

    def places(self, rule_id):
        return [{"file": "runner.py", "line": 1, "endLine": 3}]

    def do_strengthen(self, doc):
        pass

    def run_all(self, limit=60, seconds=30):
        """Loop next / play / advance until the run is no longer running; returns the last document."""
        for _ in range(limit):
            doc = self.inext()
            if doc["status"] != "running":
                return doc
            self.play(doc)
            self.clock.advance(seconds)
            code, adv = self.iadvance()
            self.assertEqual(code, 0, adv)
        self.fail("the run did not end")

    def assert_progress_valid(self):
        from sdd_amber.machine import validator
        data = json.loads(read(self.root / ".amber" / "progress.json"))
        self.assertEqual(validator.validate_named(data, "progress"), [])
        return data

    def write_assumption(self, text="One reading was chosen."):
        path = write(self.root / ".amber" / "inbox" / ("implement-assumption-%s.md" % clock.today()),
                     "---\nsource: implement\ndate: %s\nkind: note\nareas: fees\n---\n\n%s\n" % (clock.today(), text))
        return path
