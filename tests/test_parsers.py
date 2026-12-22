"""Parsers of the blueprint formats: discovery, amber.json, spec tables, decisions, overview, inbox, events."""
import json
import unittest
from pathlib import Path

from helpers import DASH, ProjectTestCase, decision_text, read, rule, spec_text, write

from sdd_amber.blueprint import audit, config as cfg, decisions, discovery, inbox, mdtable, overview, spec
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.platform.fsio import read_text_lf


class DiscoveryTests(ProjectTestCase):
    def test_nearest_blueprint_wins(self):
        """[data-1][data-2] The blueprint root is the nearest directory with .amber/amber.json, walking up."""
        outer = self.make_blueprint(areas=())
        inner = outer / "packages" / "inner app"
        (inner / ".amber").mkdir(parents=True)
        write(inner / ".amber" / "amber.json", "{}\n")
        deep = inner / "src" / "deep"
        deep.mkdir(parents=True)
        self.assertEqual(discovery.find_root(deep), inner)
        self.assertEqual(discovery.find_root(outer / "packages"), outer)
        self.assertEqual(discovery.find_root(outer), outer)

    def test_no_blueprint(self):
        """[data-3] Without .amber/amber.json above, there is no blueprint root; the project root holds .amber/."""
        lonely = self.tmp / "nothing here"
        lonely.mkdir()
        self.assertIsNone(discovery.find_root(lonely))
        self.make_blueprint(areas=())
        self.assertEqual(Blueprint(discovery.find_root(self.root / ".amber")).amber, self.root / ".amber")

    def test_bare_amber_folder(self):
        """[data-1] A bare .amber folder is found by the folder search so that validate can report the missing file."""
        (self.root / ".amber").mkdir()
        self.assertIsNone(discovery.find_root(self.root))
        self.assertEqual(discovery.find_amber_folder_root(self.root), self.root)


class ConfigTests(ProjectTestCase):
    def test_key_order_and_form(self):
        """[data-58][data-59] amber.json is written with the documented key order, two-space indent and a newline."""
        self.make_blueprint(areas=())
        data = self.config()
        shuffled = dict(reversed(list(data.items())))
        shuffled["customKey"] = {"keep": True}
        cfg.write_config(self.root, shuffled)
        raw = read(self.root / ".amber" / "amber.json")
        self.assertTrue(raw.endswith("}\n"))
        self.assertIn('\n  "formatVersion": 1,', raw)
        keys = list(json.loads(raw))
        self.assertEqual([k for k in keys if k in cfg.KEY_ORDER], [k for k in cfg.KEY_ORDER if k in keys])
        self.assertEqual(keys[-1], "customKey")
        self.assertEqual(json.loads(raw)["customKey"], {"keep": True})

    def test_unknown_keys_survive_layer_add(self):
        """[data-59] Unknown keys are preserved when a command rewrites amber.json."""
        self.make_blueprint(areas=())
        data = self.config()
        data["x-team"] = [1, 2]
        self.save_config(data)
        from helpers import run_cli
        code, _, _ = run_cli(["layer", "add", "accessibility"], self.root)
        self.assertEqual(code, 0)
        self.assertEqual(self.config()["x-team"], [1, 2])
        self.assertEqual(self.config()["layers"][-1], "accessibility")

    def test_issues(self):
        """[data-61] Model settings accept only the aliases haiku, sonnet, opus, fable and inherit."""
        self.make_blueprint(areas=())
        data = self.config()
        self.assertEqual(cfg.config_issues(data), [])
        data["models"]["extract"] = "gpt"
        self.assertEqual([c for c, _ in cfg.config_issues(data)], ["config-model"])
        data["models"]["extract"] = "inherit"
        data["testCommand"] = "npm test"
        self.assertEqual([c for c, _ in cfg.config_issues(data)], ["config-type"])
        del data["formatVersion"]
        self.assertIn("config-format-version", [c for c, _ in cfg.config_issues(data)])

    def test_commands_are_lists(self):
        """[data-63] A command written as a shell string is rejected."""
        self.make_blueprint(areas=())
        for key in ("testCommand", "lintCheckCommand", "goldenCommand", "apiExportCommand"):
            data = self.config()
            data[key] = "npm test"
            self.assertTrue(cfg.config_issues(data), key)

    def test_format_check(self):
        """[data-71] A lower format version needs migration, a higher one means: update the plugin."""
        self.assertEqual(cfg.format_check({"formatVersion": 1}), "ok")
        self.assertEqual(cfg.format_check({"formatVersion": 0}), "needs-migrate")
        self.assertEqual(cfg.format_check({}), "needs-migrate")
        self.assertEqual(cfg.format_check({"formatVersion": 2}), "too-new")

    def test_id_rules(self):
        """[data-4] Area and layer IDs match the pattern and are at most 30 characters."""
        self.assertIsNone(cfg.valid_id("rebuild-config"))
        self.assertIsNone(cfg.valid_id("a" * 30))
        self.assertIsNotNone(cfg.valid_id("a" * 31))
        for bad in ("Fees", "1fees", "fees_x", "fees-", "-fees", "a--b", "fees x", ""):
            self.assertIsNotNone(cfg.valid_id(bad), bad)


class TableTests(unittest.TestCase):
    def test_pipe_escape_and_strike(self):
        """[data-23] A literal pipe is written as backslash-pipe and does not split the cell."""
        cells = mdtable.split_row("| fees-1 | A \\| B | planned | \u2014 | test | \u2014 |")
        self.assertEqual(len(cells), 6)
        self.assertEqual(mdtable.unescape(cells[1]), "A | B")
        self.assertEqual(mdtable.escape("A | B"), "A \\| B")

    def test_removed_rule_is_struck(self):
        """[data-21] A removed rule's text is struck through and kept in the table."""
        text = spec_text("fees", rules=[rule("fees-1", "Old text.", "removed", "unreleased", decision="D00001"),
                                       rule("fees-2", "Pay 30 EUR | per year.")])
        parsed = spec.parse_spec_text(text, Path("spec.md"), "area", "fees")
        first, second = parsed.rules
        self.assertTrue(first.struck)
        self.assertEqual(first.text, "Old text.")
        self.assertEqual(first.decisions, ["D00001"])
        self.assertFalse(second.struck)
        self.assertEqual(second.text, "Pay 30 EUR | per year.")

    def test_spec_tables(self):
        """[data-14] Rule and fixed requirement tables are parsed by their columns; wrong columns are reported."""
        text = spec_text("fees", rules=[rule("fees-1")], fixed=[rule("fees-F1", status="implemented")],
                         rationale=[("fees-1, ~~fees-9~~", "Because.", "stated", "E00001")])
        parsed = spec.parse_spec_text(text, Path("spec.md"), "area", "fees")
        self.assertEqual([e.id for e in parsed.rules], ["fees-1"])
        self.assertEqual([e.id for e in parsed.fixed], ["fees-F1"])
        self.assertTrue(parsed.fixed[0].fixed)
        self.assertEqual(parsed.rationale[0].rules, ["fees-1", "fees-9"])
        self.assertEqual(parsed.rationale[0].basis, "stated")
        broken = spec.parse_spec_text(text.replace("| Verify | Decision |", "| Verify | Why |"), Path("s"), "area", "fees")
        self.assertEqual([p.code for p in broken.problems], ["table-columns"])
        self.assertEqual(broken.rules, [])

    def test_rationale_table(self):
        """[data-29] The Rationale table has the columns Rules, Reason, Basis and Origin."""
        text = spec_text("fees", rules=[rule("fees-1")], rationale=[("fees-1", "Why.", "not stated", "E00001")])
        parsed = spec.parse_spec_text(text, Path("s"), "area", "fees")
        entry = parsed.rationale[0]
        self.assertEqual((entry.rules, entry.reason, entry.basis, entry.origin), (["fees-1"], "Why.", "not stated", "E00001"))
        bad = spec.parse_spec_text(text.replace("| Rules | Reason | Basis | Origin |", "| Rules | Why | Basis | Origin |"),
                                   Path("s"), "area", "fees")
        self.assertEqual([p.code for p in bad.problems], ["table-columns"])

    def test_rewrite_rows_keeps_everything_else(self):
        """[api-4] Editing one rule row rewrites only that row and keeps CRLF line endings."""
        path = self.make_path()
        write(path, spec_text("fees", rules=[rule("fees-1"), rule("fees-2")]), "\r\n")
        before = path.read_bytes()
        parsed = spec.parse_spec(path, "area", "fees")
        spec.rewrite_rows(path, {parsed.rules[1].line: {2: "implemented", 3: "unreleased"}})
        after = path.read_bytes()
        self.assertIn(b"\r\n", after)
        self.assertNotIn(b"\n\n", after.replace(b"\r\n", b""))
        changed = [(a, b) for a, b in zip(before.split(b"\r\n"), after.split(b"\r\n")) if a != b]
        self.assertEqual(len(changed), 1)
        self.assertIn(b"| fees-2 | A rule. | implemented | unreleased | test |", changed[0][1])

    def make_path(self):
        import tempfile
        folder = Path(tempfile.mkdtemp(prefix="sdd amber \u00e4 "))
        self.addCleanup(__import__("shutil").rmtree, str(folder), True)
        return folder / "spec.md"


class DecisionParseTests(unittest.TestCase):
    def test_record(self):
        """[data-35] A decision record has the header keys in order and the four sections."""
        text = decision_text("D00003", "Half fee from July", origin="user", supersedes="D00001", rules="fees-3, fees-4")
        record = decisions.parse_decision_text(text, Path("D00003-half-fee-from-july.md"), "fees", "area")
        self.assertEqual(record.problems, [])
        self.assertEqual((record.id, record.title, record.status, record.origin), ("D00003", "Half fee from July",
                                                                                 "accepted", "user"))
        self.assertEqual(record.supersedes, ["D00001"])
        self.assertEqual(record.rules, ["fees-3", "fees-4"])
        self.assertEqual(record.section_order, decisions.SECTIONS)

    def test_header_problems(self):
        """[data-44] Missing header keys and a wrong file name are reported."""
        text = decision_text("D00003").replace("- Origin: ai\n", "")
        record = decisions.parse_decision_text(text, Path("D3-x.md"), "fees", "area")
        codes = sorted(p.code for p in record.problems)
        self.assertEqual(codes, ["decision-file-name", "decision-header"])

    def test_status_values(self):
        """[data-36] Status is accepted, superseded by D<nnnnn>, rejected or shortcut."""
        record = decisions.parse_decision_text(decision_text("D00001", status="superseded by D00002"),
                                               Path("D00001-a.md"), "fees", "area")
        self.assertEqual(record.superseded_by, "D00002")
        record = decisions.parse_decision_text(decision_text("D00001"), Path("D00001-a.md"), "fees", "area")
        self.assertIsNone(record.superseded_by)

    def test_index_rendering(self):
        """[data-45] The index is a table with ID, Title, Status and Version sorted by ID, titles with pipes escaped."""
        first = decisions.parse_decision_text(decision_text("D00010", "Ten | pipe"), Path("D00010-t.md"), "a", "area")
        second = decisions.parse_decision_text(decision_text("D00009", "Nine", status="shortcut"), Path("D00009-n.md"),
                                               "a", "area")
        rendered = decisions.render_index([first, second])
        self.assertEqual(rendered, "# Decisions\n\n<!-- generated by sdd-amber index; do not edit -->\n\n"
                                   "| ID | Title | Status | Version |\n|---|---|---|---|\n"
                                   "| D00009 | Nine | shortcut | unreleased |\n"
                                   "| D00010 | Ten \\| pipe | accepted | unreleased |\n")

    def test_id_numbers_grow_beyond_five_digits(self):
        """[data-F4] Decision IDs have five digits and beyond 99999 the number simply gets longer."""
        self.assertEqual(decisions.format_id(7), "D00007")
        self.assertEqual(decisions.format_id(100000), "D100000")
        self.assertEqual(decisions.numeric_id("D100000"), 100000)
        record = decisions.parse_decision_text(decision_text("D100000"), Path("D100000-x.md"), "a", "area")
        self.assertEqual(record.problems, [])

    def test_slug(self):
        """[data-35] The file name slug is kebab-case, cut at a word boundary."""
        self.assertEqual(decisions.slugify("Half fee from July!"), "half-fee-from-july")
        long = decisions.slugify("word " * 30)
        self.assertLessEqual(len(long), 60)
        self.assertFalse(long.endswith("-"))
        self.assertEqual(decisions.slugify("\u00c4\u00e4 ???"), "decision")


class OverviewTests(unittest.TestCase):
    def test_areas_table(self):
        """[data-8] overview.md has What and why, an Areas table with Area, Description and Keywords."""
        text = ("# P\n\n## What and why\nText.\n\n## Areas\n| Area | Description | Keywords |\n|---|---|---|\n"
                "| fees | Fees. | a, b |\n| data | Data. | c |\n\n## Cross-cutting behavior\nx\n")
        parsed = overview.parse_overview_text(text, Path("o.md"))
        self.assertEqual(parsed.problems, [])
        self.assertEqual([(r.area, r.description) for r in parsed.rows], [("fees", "Fees."), ("data", "Data.")])
        broken = overview.parse_overview_text(text.replace("What and why", "Why"), Path("o.md"))
        self.assertTrue(broken.problems)

    def test_add_row(self):
        """[data-88] A new area row is added at the end of the Areas table."""
        text = "# P\n\n## What and why\nT.\n\n## Areas\n| Area | Description | Keywords |\n|---|---|---|\n| a | A. | k |\n\n## X\n"
        new = overview.add_row_text(text, "b", "B.", "k2")
        parsed = overview.parse_overview_text(new, Path("o.md"))
        self.assertEqual([r.area for r in parsed.rows], ["a", "b"])
        self.assertIn("\n\n## X", new)


class InboxParseTests(unittest.TestCase):
    QUESTIONS = """---
source: resolve
date: 2026-12-21
kind: question
areas: fees
---

## Q7 [fees] Should late joiners pay half?
- Select: one
- Context: The code halves the fee.
- Evidence: src/fees/calc.py:42
- Options:
  - a: half fee
  - b: pro rata
  - c: full fee
- Suggested: a
- Answer:

## Q8 [fees] Accept these rules?
- Select: many
- Context: c
- Evidence: e
- Options:
  - a: one
  - b: two
- Suggested: a, b
- Answer: a, b

## Q9 [fees] Name of the format?
- Select: text
- Context: c
- Evidence: e
- Suggested: \u2014
- Answer: XYZ
"""

    def test_question_format(self):
        """[data-50] A question has Q<n>, area, title, Select, context, evidence, options, suggestion and answer."""
        questions = inbox.parse_questions_text(self.QUESTIONS)
        self.assertEqual([q.id for q in questions], ["Q7", "Q8", "Q9"])
        first = questions[0]
        self.assertEqual((first.area, first.select, first.suggested), ("fees", "one", "a"))
        self.assertEqual(first.options, [("a", "half fee"), ("b", "pro rata"), ("c", "full fee")])
        self.assertEqual(first.problems, [])
        self.assertEqual(questions[2].options, [])
        self.assertEqual(questions[2].problems, [])

    def test_text_question_has_no_options(self):
        """[data-51] A question of kind text has no options list."""
        bad = self.QUESTIONS.replace("- Suggested: \u2014\n- Answer: XYZ", "- Options:\n  - a: x\n- Suggested: \u2014\n- Answer: XYZ")
        question = inbox.parse_questions_text(bad)[2]
        self.assertIn("question-options", [code for code, _ in question.problems])

    def test_answer_grammar(self):
        """[data-52] The answer grammar for one, many, text, other, none, skip, drop and invalid answers."""
        question = inbox.parse_questions_text(self.QUESTIONS)[0]
        many = inbox.parse_questions_text(self.QUESTIONS)[1]
        text = inbox.parse_questions_text(self.QUESTIONS)[2]

        def state(item, answer):
            item.answer = answer
            return inbox.answer_state(item)

        self.assertEqual(state(question, ""), ("unanswered", None))
        self.assertEqual(state(question, "B"), ("answered", {"keys": ["b"]}))
        self.assertEqual(state(question, "a, b")[0], "invalid")
        self.assertEqual(state(question, "z")[0], "invalid")
        self.assertEqual(state(question, "none")[0], "invalid")
        self.assertEqual(state(question, "other: both"), ("answered", {"other": "both"}))
        self.assertEqual(state(question, "other:")[0], "invalid")
        self.assertEqual(state(question, "skip"), ("skipped", None))
        self.assertEqual(state(question, "DROP"), ("dropped", None))
        self.assertEqual(state(many, "a, b"), ("answered", {"keys": ["a", "b"]}))
        self.assertEqual(state(many, "none"), ("answered", {"keys": []}))
        self.assertEqual(state(many, "a, a")[0], "invalid")
        self.assertEqual(state(text, "Format XYZ"), ("answered", {"text": "Format XYZ"}))
        self.assertEqual(state(text, "skip"), ("skipped", None))

    def test_header(self):
        """[data-47] A header has source, date, kind and areas; a file without one is a human note."""
        header, problems, start = inbox.parse_header("---\nsource: extract\ndate: 2026-12-21\nkind: finding\nareas: fees, members\n---\nbody")
        self.assertEqual(problems, [])
        self.assertEqual(header["areas"], "fees, members")
        self.assertEqual(start, 6)
        self.assertEqual(inbox.parse_header("# Just a note\ntext"), (None, [], 0))

    def test_header_values(self):
        """[data-93] source and kind accept only the documented values."""
        _, problems, _ = inbox.parse_header("---\nsource: robot\ndate: 2026-12-21\nkind: gossip\nareas:\n---\n")
        self.assertEqual(len(problems), 2)
        _, problems, _ = inbox.parse_header("---\nsource: human\nkind: note\n---\n")
        self.assertEqual(sorted(problems), ["header key missing: areas", "header key missing: date"])
        _, problems, _ = inbox.parse_header("---\nsource: human\n")
        self.assertTrue(problems)

    def test_header_sources_implement_architect(self):
        """[data-93] implement, architect and external are allowed sources."""
        for source in ("implement", "architect", "external"):
            _, problems, _ = inbox.parse_header("---\nsource: %s\ndate: 2026-12-21\nkind: note\nareas:\n---\n" % source)
            self.assertEqual(problems, [], source)

    def test_requests_template(self):
        """[data-F2] requests.md has exactly the template; blank means the template after whitespace normalising."""
        template = read_text_lf(inbox.REQUESTS_TEMPLATE)
        self.assertEqual(template, "# Requests\n\n<!-- Write new features, changes or corrections below this line, in your own words.\n"
                                   "     Several wishes are fine. Then run /sdd-amber:resolve.\n"
                                   "     This file is emptied again once its content has been taken over. -->\n")
        self.assertFalse(inbox.requests_pending(template))
        self.assertFalse(inbox.requests_pending(template.replace("\n", "\r\n").replace("# Requests", "#  Requests ")))
        self.assertTrue(inbox.requests_pending(template + "\nA family discount, please.\n"))
        self.assertTrue(inbox.requests_pending(template.replace("Several wishes", "Many wishes")))


class InboxStateTests(ProjectTestCase):
    def test_state_order(self):
        """[data-54] The inbox state is needs-user, needs-resolve, empty or idle, in that order of priority."""
        self.make_blueprint(areas=())
        bp = lambda: Blueprint(self.root)
        self.assertEqual(bp().inbox_summary()["state"], "empty")
        questions = self.root / ".amber" / "inbox" / "questions.md"
        body = ("## Q1 [data] T\n- Select: text\n- Context: c\n- Evidence: e\n- Suggested: \u2014\n- Answer: %s\n")
        write(questions, body % "skip")
        self.assertEqual(bp().inbox_summary()["state"], "idle")
        write(questions, body % "done")
        self.assertEqual(bp().inbox_summary()["state"], "needs-resolve")
        write(questions, body % "done" + "\n" + (body % "").replace("Q1", "Q2"))
        summary = bp().inbox_summary()
        self.assertEqual((summary["state"], summary["questionsUnanswered"], summary["questionsAnswered"]),
                         ("needs-user", 1, 1))
        questions.unlink()
        write(self.root / ".amber" / "inbox" / "note.md", "# a note\n")
        self.assertEqual(bp().inbox_summary()["state"], "needs-resolve")

    def test_blank_requests_do_not_make_the_inbox_non_empty(self):
        """[data-53] A blank requests.md does not count; a pending one does."""
        self.make_blueprint(areas=())
        self.assertEqual(Blueprint(self.root).inbox_summary()["state"], "empty")
        requests = self.root / ".amber" / "inbox" / "requests.md"
        write(requests, read(requests) + "\nMake it faster.\n")
        summary = Blueprint(self.root).inbox_summary()
        self.assertTrue(summary["requestsPending"])
        self.assertEqual(summary["state"], "needs-resolve")


class EventParseTests(unittest.TestCase):
    TEXT = ("# E00002 \u2013 Family discount\n\n- Kind: feature\n- Date: 2026-12-21\n- Source: prompt\n- Areas: fees, members\n"
            "- Rules: fees-7, fees-8\n- Decisions: D00009\n- Comparison: \u2014\n- Relates to: \u2014\n\n## Summary\nx\n\n"
            "## Business reason\nx\n\n## Requirements\n| ID | Requirement | Reason | From source | Rules |\n|---|---|---|---|---|\n"
            "| E00002.R1 | A thing. | x | prompt | fees-7 |\n\n## Readiness\nx\n\n## Derived rules\n| Rule | Text when recorded |\n|---|---|\n\n## Assumptions\nNone.\n")

    def test_event_header(self):
        """[data-78] An event header has the keys Kind, Date, Source, Areas, Rules, Decisions, Comparison, Relates to."""
        event = audit.parse_event_text(self.TEXT, Path("E00002-feature-family-discount.md"))
        self.assertEqual(event.problems, [])
        self.assertEqual((event.id, event.kind, event.rules, event.decisions), ("E00002", "feature", ["fees-7", "fees-8"],
                                                                                 ["D00009"]))
        self.assertEqual(event.areas, ["fees", "members"])
        self.assertIsNone(event.comparison)
        self.assertEqual(event.requirements[0][0], "E00002.R1")
        shuffled = audit.parse_event_text(self.TEXT.replace("- Date: 2026-12-21\n- Source: prompt\n",
                                                            "- Source: prompt\n- Date: 2026-12-21\n"),
                                          Path("E00002-feature-family-discount.md"))
        self.assertIn("event-header", [p.code for p in shuffled.problems])

    def test_event_file_name_and_sections(self):
        """[data-77] An event file is E<nnnnn>-<kind>-<short-title>.md with the sections of its kind."""
        event = audit.parse_event_text(self.TEXT, Path("E2-feature-x.md"))
        self.assertIn("event-file-name", [p.code for p in event.problems])
        event = audit.parse_event_text(self.TEXT.replace("## Readiness", "## Other"), Path("E00002-feature-x.md"))
        self.assertIn("event-sections", [p.code for p in event.problems])
        event = audit.parse_event_text(self.TEXT, Path("E00002-baseline-x.md"))
        self.assertIn("event-kind", [p.code for p in event.problems])

    def test_feature_status(self):
        """[status-23][status-24] done, partial, planned, dropped and done with shortcuts."""
        self.assertEqual(audit.feature_status(["implemented", "implemented"]), "done")
        self.assertEqual(audit.feature_status(["implemented", "shortcut"]), "done-with-shortcuts")
        self.assertEqual(audit.feature_status(["implemented", "planned"]), "partial")
        self.assertEqual(audit.feature_status(["planned", "planned"]), "planned")
        self.assertEqual(audit.feature_status(["removed", "removed"]), "dropped")
        self.assertEqual(audit.feature_status(["removed", "implemented"]), "done")


if __name__ == "__main__":
    unittest.main()
