"""``index`` and ``decision new|show|renumber``."""
import json
import re
import unittest

from helpers import DASH, ProjectTestCase, decision_text, read, rule, run_cli, spec_text, write

from sdd_amber.blueprint import decision_ops, index as index_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import validator


class DecisionNewTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees", "members"))
        self.set_spec("fees", rules=[rule("fees-1"), rule("fees-2")], rationale=[("fees-1, fees-2", "Because.", "stated", "E00001")])

    def new(self, *args):
        return run_cli(["decision", "new"] + list(args), self.root)

    def test_allocates_next_id_scanning_the_whole_blueprint(self):
        """[data-39] The next decision ID is the highest ID anywhere in the blueprint plus one."""
        self.write_decision("members", "D00007")
        write(self.root / ".amber" / "audit" / "E00001-feature-x.md", "mentions D00012 only in an event\n")
        code, out, _ = self.new("--area", "fees", "--title", "First choice")
        self.assertEqual(code, 0)
        self.assertTrue(list((self.root / ".amber" / "behavior" / "fees" / "decisions").glob("D00013-first-choice.md")))
        code, out, _ = self.new("--area", "fees", "--title", "Second choice")
        self.assertTrue(list((self.root / ".amber" / "behavior" / "fees" / "decisions").glob("D00014-*.md")))

    def test_first_id(self):
        """[data-F4] The first decision of a blueprint is D00001."""
        code, out, _ = self.new("--area", "fees", "--title", "Very first")
        self.assertIn("D00001-very-first.md", out)

    def test_record_from_template(self):
        """[data-40] A new record has today's date, Version unreleased, the header keys in order and empty sections."""
        from datetime import date
        code, out, _ = self.new("--area", "fees", "--title", "Half fee | from July", "--origin", "user", "--rules", "fees-1,fees-2")
        text = read(next((self.root / ".amber" / "behavior" / "fees" / "decisions").glob("D00001-*.md")))
        lines = text.split("\n")
        self.assertEqual(lines[0], "# D00001 \u2013 Half fee | from July")
        self.assertEqual(lines[2:8], ["- Status: accepted", "- Date: " + date.today().isoformat(), "- Version: unreleased",
                                      "- Origin: user", "- Supersedes: \u2014", "- Rules: fees-1, fees-2"])
        for section in ("## Context", "## Decision", "## Consequences", "## Alternatives considered"):
            self.assertIn(section, text)
        self.assertIn("created ", out)
        self.assertIn(".amber/behavior/fees/decisions/D00001-", out.replace("\\", "/"))

    def test_regenerates_index(self):
        """[data-40] Creating a decision refreshes the decisions index."""
        self.new("--area", "fees", "--title", "Indexed")
        index = read(self.root / ".amber" / "behavior" / "fees" / "decisions" / "index.md")
        self.assertIn("| D00001 | Indexed | accepted | unreleased |", index)

    def test_location_follows_first_rule(self):
        """[data-41] The record lives in the folder of the first rule listed, else in the given area."""
        self.new("--area", "members", "--title", "By rule", "--rules", "fees-1")
        self.assertTrue(list((self.root / ".amber" / "behavior" / "fees" / "decisions").glob("D00001-*.md")))
        self.new("--area", "members", "--title", "By area")
        self.assertTrue(list((self.root / ".amber" / "behavior" / "members" / "decisions").glob("D00002-*.md")))
        self.new("--area", "tech", "--title", "In a layer")
        self.assertTrue(list((self.root / ".amber" / "layers" / "tech" / "decisions").glob("D00003-*.md")))
        code, _, err = self.new("--title", "No place")
        self.assertEqual(code, 1)
        code, out, _ = self.new("--area", "nowhere", "--title", "No place", "--json")
        self.assertEqual(json.loads(out)["error"]["code"], "unknown-area")

    def test_supersede_changes_only_the_status_line(self):
        """[data-37][data-38] Superseding sets Supersedes in the new record and only the Status line in the old one."""
        self.new("--area", "fees", "--title", "Old way")
        old_path = next((self.root / ".amber" / "behavior" / "fees" / "decisions").glob("D00001-*.md"))
        before = read(old_path)
        code, out, _ = self.new("--area", "fees", "--title", "New way", "--supersedes", "D00001")
        self.assertEqual(code, 0)
        after = read(old_path)
        diff = [(a, b) for a, b in zip(before.split("\n"), after.split("\n")) if a != b]
        self.assertEqual(diff, [("- Status: accepted", "- Status: superseded by D00002")])
        new_text = read(next((self.root / ".amber" / "behavior" / "fees" / "decisions").glob("D00002-*.md")))
        self.assertIn("- Supersedes: D00001", new_text)
        self.assertEqual(self.validate_codes()[1], [])
        code, out, _ = self.new("--area", "fees", "--title", "Again", "--supersedes", "D00001", "--json")
        self.assertEqual(json.loads(out)["error"]["code"], "already-superseded")
        code, out, _ = self.new("--area", "fees", "--title", "Ghost", "--supersedes", "D00099", "--json")
        self.assertEqual(json.loads(out)["error"]["code"], "unknown-decision")

    def test_prints_changed_files_and_json(self):
        """[api-5] A command that changes files prints the list of changed files; --json lists them too."""
        code, out, _ = self.new("--area", "fees", "--title", "Listed")
        self.assertIn("changed files:", out)
        self.assertIn("decisions/index.md", out.replace("\\", "/"))
        code, out, _ = self.new("--area", "fees", "--title", "Listed json", "--json")
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "command-result"), [])
        self.assertEqual(doc["decision"]["ref"], "decision:D00002")
        self.assertEqual(len(doc["changed"]), 2)

    def test_origin_and_status_values(self):
        """[data-36] Origin is user or ai, status accepted, shortcut or rejected."""
        code, _, _ = self.new("--area", "fees", "--title", "x", "--origin", "robot")
        self.assertEqual(code, 2)
        code, _, _ = self.new("--area", "fees", "--title", "x", "--status", "superseded")
        self.assertEqual(code, 2)
        code, out, _ = self.new("--area", "fees", "--title", "A shortcut", "--status", "shortcut")
        self.assertEqual(code, 0)
        self.assertIn("- Status: shortcut", read(next((self.root / ".amber" / "behavior" / "fees" / "decisions").glob("*.md"))))


class DecisionShowAndRenumberTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))
        self.set_spec("fees", rules=[rule("fees-1", decision="D00003")], rationale=[("fees-1", "x", "stated", "D00003")])

    def test_show_finds_record_anywhere(self):
        """[data-42] decision show finds a record wherever it lives and prints path and content."""
        self.write_decision("tech", "D00003", slug="somewhere", title="Found me")
        code, out, _ = run_cli(["decision", "show", "D00003"], self.root)
        self.assertEqual(code, 0)
        self.assertIn("path: .amber/layers/tech/decisions/D00003-somewhere.md", out)
        self.assertIn("# D00003 \u2013 Found me", out)
        code, out, _ = run_cli(["decision", "show", "D00003", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "decision"), [])
        self.assertEqual(doc["sections"]["Context"], "Why.")
        code, out, _ = run_cli(["decision", "show", "D00099", "--json"], self.root)
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["error"]["ref"], "decision:D00099")

    def test_renumber_updates_references(self):
        """[data-43] Renumbering gives an unreleased record the next free ID and updates all references."""
        self.write_decision("fees", "D00003", slug="mine", title="Mine", status="superseded by D00004")
        self.write_decision("tech", "D00004", slug="other", title="Other", supersedes="D00003")
        write(self.root / ".amber" / "inbox" / "note.md", "see D00003 and D000031 not touched\n")
        self.reindex()
        code, out, _ = run_cli(["decision", "renumber", "D00003"], self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("D00003 is now D00005", out)
        fees = self.root / ".amber" / "behavior" / "fees"
        self.assertFalse((fees / "decisions" / "D00003-mine.md").exists())
        renamed = read(fees / "decisions" / "D00005-mine.md")
        self.assertTrue(renamed.startswith("# D00005 \u2013 Mine"))
        self.assertIn("| fees-1 | A rule. | planned | \u2014 | test | D00005 |", read(fees / "spec.md"))
        self.assertIn("- Supersedes: D00005", read(self.root / ".amber" / "layers" / "tech" / "decisions" / "D00004-other.md"))
        self.assertIn("| D00005 | Mine |", read(fees / "decisions" / "index.md"))
        self.assertIn("D000031", read(self.root / ".amber" / "inbox" / "note.md"))
        self.assertEqual(self.validate_codes()[1], [])

    def test_renumber_refuses_released(self):
        """[data-43] Released records cannot be renumbered."""
        self.write_decision("fees", "D00003", slug="released", version="1.2.0")
        code, out, _ = run_cli(["decision", "renumber", "D00003", "--json"], self.root)
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["error"]["code"], "released-decision")
        self.assertTrue((self.root / ".amber" / "behavior" / "fees" / "decisions" / "D00003-released.md").exists())

    def test_renumber_duplicate_needs_a_choice(self):
        """[data-39] With a duplicate ID the record to renumber is chosen by path; other references are reported."""
        self.write_decision("fees", "D00003", slug="first")
        self.write_decision("tech", "D00003", slug="second")
        code, out, _ = run_cli(["decision", "renumber", "D00003", "--json"], self.root)
        self.assertEqual(json.loads(out)["error"]["code"], "ambiguous-decision")
        code, out, _ = run_cli(["decision", "renumber", "D00003", "--path", ".amber/layers/tech/decisions/D00003-second.md"], self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("left unchanged", out)
        self.assertTrue((self.root / ".amber" / "layers" / "tech" / "decisions" / "D00004-second.md").exists())
        self.assertTrue((self.root / ".amber" / "behavior" / "fees" / "decisions" / "D00003-first.md").exists())
        code, errors, _, _ = self.validate_codes()
        self.assertNotIn("decision-duplicate-id", errors)


class IndexTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))

    def test_regenerates_decision_indexes_and_readme_only(self):
        """[data-90] index regenerates the decision indexes and the README block and changes nothing else."""
        self.write_decision("fees", "D00002", title="Second")
        self.write_decision("fees", "D00001", title="First")
        write(self.root / ".amber" / "README.md", read(self.root / ".amber" / "README.md").replace("fees things.", "stale"))
        before = {p: p.read_bytes() for p in (self.root / ".amber").rglob("*") if p.is_file()}
        code, out, _ = run_cli(["index"], self.root)
        self.assertEqual(code, 0)
        after = {p: p.read_bytes() for p in (self.root / ".amber").rglob("*") if p.is_file()}
        changed = {p.relative_to(self.root).as_posix() for p in after if before.get(p) != after[p]}
        self.assertEqual(changed - {".amber/.state/log.jsonl", ".amber/status.json"},
                         {".amber/behavior/fees/decisions/index.md", ".amber/README.md"})
        index = read(self.root / ".amber" / "behavior" / "fees" / "decisions" / "index.md")
        self.assertEqual(index.index("D00001") < index.index("D00002"), True)
        self.assertEqual(index, "# Decisions\n\n<!-- generated by sdd-amber index; do not edit -->\n\n"
                                "| ID | Title | Status | Version |\n|---|---|---|---|\n"
                                "| D00001 | First | accepted | unreleased |\n| D00002 | Second | accepted | unreleased |\n")

    def test_idempotent_and_dry_run(self):
        """[data-45] A second index run changes nothing; --dry-run lists stale files and writes nothing; --check fails."""
        self.write_decision("fees", "D00001")
        code, out, _ = run_cli(["index", "--dry-run"], self.root)
        self.assertIn("would change", out)
        self.assertIn("decisions/index.md", out.replace("\\", "/"))
        self.assertFalse(any("D00001" in read(p) for p in (self.root / ".amber").rglob("index.md")))
        code, _, _ = run_cli(["index", "--check"], self.root)
        self.assertEqual(code, 1)
        run_cli(["index"], self.root)
        code, out, _ = run_cli(["index"], self.root)
        self.assertEqual(code, 0)
        self.assertIn("up to date", out)
        code, _, _ = run_cli(["index", "--check"], self.root)
        self.assertEqual(code, 0)

    def test_readme_blocks(self):
        """[data-73][data-74] index rewrites only the generated block; the managed block and project part are untouched."""
        path = self.root / ".amber" / "README.md"
        text = read(path)
        write(path, text.replace("fees things.", "STALE") + "\n## Mine\nProject rule.\n")
        run_cli(["index"], self.root)
        after = read(path)
        self.assertIn("- `fees` \u2013 fees things.", after)
        self.assertNotIn("STALE", after)
        managed = lambda t: t[t.index("<!-- amber:managed:start"):t.index("<!-- amber:managed:end -->")]
        self.assertEqual(managed(after), managed(text))
        self.assertTrue(after.endswith("## Mine\nProject rule.\n"))

    def test_audit_step_hook(self):
        """[data-90] Later blocks add generators with register_step; index and validate pick them up."""
        def step(bp):
            return {".amber/audit/index.md": "generated\n"}
        index_mod.register_step("audit-test", step)
        self.addCleanup(lambda: index_mod._STEPS.__setitem__(slice(None), [s for s in index_mod._STEPS if s[0] != "audit-test"]))
        code, out, _ = run_cli(["index"], self.root)
        self.assertEqual(read(self.root / ".amber" / "audit" / "index.md"), "generated\n")
        code, errors, warnings, _ = self.validate_codes()
        self.assertNotIn("index-stale", warnings)
        write(self.root / ".amber" / "audit" / "index.md", "hand edited\n")
        self.assertIn("index-stale", self.validate_codes()[2])

    def test_crlf_files_are_kept(self):
        """[api-4] A CRLF index file is rewritten with CRLF."""
        path = self.root / ".amber" / "behavior" / "fees" / "decisions" / "index.md"
        write(path, read(path), "\r\n")
        self.write_decision("fees", "D00001")
        run_cli(["index"], self.root)
        raw = path.read_bytes()
        self.assertIn(b"D00001", raw)
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))


if __name__ == "__main__":
    unittest.main()
