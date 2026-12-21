"""A fake project for the rebuild and run-engine tests.

The source project has the areas ``fees`` and ``members`` (implemented and shortcut rules, a fixed requirement and
a review rule) and a ``tech`` rule. ``rebuild config --from`` and ``rebuild scaffold`` create the target, in which
the tests play the agents: the "architect" sets the test settings, the "skeleton" writes ``runner.py`` (a Python
test command that writes a JUnit report from ``fake/results.json``), the "test writer" writes tagged test files and
the "implementer" makes their cases pass.
"""
import json
import os
import sys

from helpers import ProjectTestCase, read, rule, run_cli, write

from sdd_amber.blueprint import config as cfg
from sdd_amber.runs import clock

DASH = "\u2014"

RUNNER = '''import json, os, sys
from xml.sax.saxutils import quoteattr
path = os.path.join("fake", "results.json")
data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"cases": []}
if data.get("crash"):
    sys.exit(3)
os.makedirs("reports", exist_ok=True)
out = ['<?xml version="1.0" encoding="utf-8"?>', '<testsuite name="fake">']
for case in data["cases"]:
    out.append('<testcase classname="fake" name=%s>' % quoteattr(case["name"]))
    if case["status"] == "failed":
        out.append('<failure message="assertion failed"/>')
    elif case["status"] == "error":
        out.append('<error message="boom"/>')
    elif case["status"] == "skipped":
        out.append('<skipped/>')
    out.append('</testcase>')
out.append('</testsuite>')
with open(os.path.join("reports", "junit.xml"), "w", encoding="utf-8") as handle:
    handle.write("\\n".join(out))
sys.exit(1 if any(c["status"] != "passed" for c in data["cases"]) else 0)
'''

AREA_TESTS = {"fees": ["fees-1", "fees-2", "fees-F1"], "members": ["members-1"]}


def config_json(target, tech="keep", pause=False, review=False, override=False, order=("fees", "members"),
                old_code="reference-only"):
    return {"schema": "sdd-amber/rebuild-config", "schemaVersion": 1,
            "layers": {"design": "keep", "tech": tech, "copy": "free", "operations": "free", "docs": "free",
                       "linting": "free"},
            "models": {"architect": "opus", "judge": "sonnet", "tests": "sonnet", "implement": "inherit",
                       "verify": "sonnet", "review": "opus"},
            "options": {"source": "SOURCE", "oldCode": old_code, "target": str(target),
                        "pauseAfterArchitect": pause, "reviewAtEnd": review, "shortcuts": "keep",
                        "inboxOverride": override},
            "buildOrder": list(order)}


class RebuildBase(ProjectTestCase):
    """``self.root``: the source project; ``self.target``: the rebuild target (after :meth:`make_target`)."""

    def setUp(self):
        super().setUp()
        self.clock = clock.FakeClock(clock.now())
        clock.set_now(self.clock)
        self.addCleanup(clock.set_now, None)
        self.cases = {}
        self.target = self.tmp / "target \u00e9"

    # -- source and target ---------------------------------------------------------------------------------------
    def make_source(self, fees_rules=None, members_rules=None, fees_fixed=None):
        self.make_blueprint(areas=("fees", "members"))
        self.set_spec("fees", rules=fees_rules or [
            rule("fees-1", "A child pays 30 EUR per year.", status="implemented", since="1.0.0"),
            rule("fees-2", "Families get 20% off.", status="shortcut", since="1.1.0", decision="D00001")],
            fixed=fees_fixed if fees_fixed is not None else [
                rule("fees-F1", "Fees are shown in EUR.", status="implemented", since="1.0.0")])
        self.set_spec("members", rules=members_rules or [
            rule("members-1", "A family shares a billing address.", status="implemented", since="1.0.0"),
            rule("members-2", "Member names are shown politely.", status="implemented", since="1.0.0",
                 verify="review")])
        self.write_decision("fees", "D00001", "quick-discount", title="Quick discount", status="shortcut")
        self.set_spec("tech", rules=[rule("tech-1", "The software is written in Python.", status="implemented",
                                          since="1.0.0", verify="review")])
        self.reindex()
        return self.root

    def cli_json(self, cwd, *args):
        code, out, err = run_cli(list(args) + ["--json"], cwd)
        return code, (json.loads(out) if out.strip() else None), err

    def write_config_from(self, data):
        data = json.loads(json.dumps(data).replace("SOURCE", str(self.root).replace("\\", "/")))
        path = write(self.tmp / "config.json", json.dumps(data))
        return self.cli_json(self.root, "rebuild", "config", "--from", str(path))

    def make_target(self, **options):
        self.make_source()
        code, doc, err = self.write_config_from(config_json(self.target, **options))
        self.assertEqual(code, 0, (doc, err))
        code, doc, err = self.cli_json(self.root, "rebuild", "scaffold")
        self.assertEqual(code, 0, (doc, err))
        return self.target

    # -- the run ---------------------------------------------------------------------------------------------------
    def rb(self, *args):
        return self.cli_json(self.target, "rebuild", *args)

    def next(self):
        code, doc, err = self.rb("next")
        self.assertEqual(code, 0, (doc, err))
        return doc

    def advance(self, expect=None, *extra):
        code, doc, err = self.rb("advance", *extra)
        if expect is not None:
            self.assertEqual(code, expect, (doc, err))
        return code, doc

    def state(self):
        return json.loads(read(self.target / ".amber" / "rebuild-state.json"))

    def progress(self):
        return json.loads(read(self.target / ".amber" / "progress.json"))

    def tconfig(self):
        data, error = cfg.read_config(self.target)
        self.assertIsNone(error)
        return data

    # -- playing the agents ------------------------------------------------------------------------------------------
    def results(self, **statuses):
        for name, status in statuses.items():
            self.cases[name] = status
        self.write_results()

    def write_results(self, crash=False):
        cases = [{"name": name, "status": status} for name, status in sorted(self.cases.items())]
        write(self.target / "fake" / "results.json", json.dumps({"cases": cases, "crash": crash}))

    def case_name(self, rule_id):
        return "[%s] behaves" % rule_id

    def do_architecture(self, protected=("runner.py",)):
        config = self.tconfig()
        config.update({"areaPaths": {"fees": ["src/fees/**"], "members": ["src/members/**"]},
                       "testPaths": ["tests/**"], "testCommand": [sys.executable, "runner.py"],
                       "testReport": {"format": "junit", "path": "reports/junit.xml"}, "lintOnEdit": False})
        config["rebuild"] = {"maxAttempts": 3, "protectedPaths": list(protected)}
        cfg.write_config(self.target, config)

    def do_skeleton(self):
        write(self.target / "runner.py", RUNNER)
        self.write_results()

    def do_red(self, area, rules=None):
        rules = rules if rules is not None else AREA_TESTS[area]
        write(self.target / "tests" / ("test_%s.py" % area),
              "".join("def test():  # %s\n    pass\n" % self.case_name(r) for r in rules))
        for rule_id in rules:
            self.cases[self.case_name(rule_id)] = "failed"
        self.write_results()

    def do_green(self, area, rules=None):
        for rule_id in rules if rules is not None else AREA_TESTS[area]:
            self.cases[self.case_name(rule_id)] = "passed"
        self.write_results()

    def write_verdicts(self, verdict="pass", overrides=None, skip=()):
        ids = ["fees-F1", "members-2", "tech-1"]
        items = [{"id": i, "verdict": (overrides or {}).get(i, verdict), "reason": "checked", "evidence": "src/x.py:1"}
                 for i in ids if i not in skip]
        write(self.target / ".amber" / "rebuild-verdicts.json",
              json.dumps({"schema": "sdd-amber/rebuild-verdicts", "schemaVersion": 1, "items": items}))

    def touch_now(self, path):
        stamp = self.clock().timestamp()
        os.utime(str(path), (stamp, stamp))

    def do_docs(self):
        readme = write(self.target / "README.md", "# Rebuilt\n")
        path = write(self.target / ".amber" / "inbox" / ("rebuild-assumptions-%s.md" % clock.today()),
                     "---\nsource: rebuild\ndate: %s\nkind: note\nareas: \n---\n\nNone.\n" % clock.today())
        self.touch_now(readme)
        self.touch_now(path)

    def do_review(self):
        path = write(self.target / ".amber" / "inbox" / ("review-%s.md" % clock.today()), "# Review\n\nNo findings.\n")
        self.touch_now(path)

    def play(self, doc):
        """Do the work of the agent the step names (the happy path)."""
        step = doc["step"]
        sid = step["id"]
        if sid == "architecture":
            self.do_architecture()
        elif sid == "skeleton":
            self.do_skeleton()
        elif sid == "red":
            self.do_red(step["area"])
        elif sid in ("green", "repair"):
            if sid == "green":
                self.do_green(step["area"])
        elif sid == "verify":
            self.write_verdicts()
        elif sid == "review":
            self.do_review()
        elif sid == "docs":
            self.do_docs()

    def run_until(self, label=None, seconds=60, limit=60):
        """Loop next/play/advance until the next step has ``label`` (or the run is no longer running)."""
        for _ in range(limit):
            doc = self.next()
            if doc["status"] != "running" or (label and doc["step"] and doc["step"]["label"] == label):
                return doc
            self.play(doc)
            self.clock.advance(seconds)
            code, adv = self.advance()
            self.assertEqual(code, 0, adv)
        self.fail("run did not reach %s" % label)

    def labels(self):
        return [(s["label"], s["area"]["ref"][5:] if s["area"] else None, s["state"]) for s in self.state()["steps"]]
