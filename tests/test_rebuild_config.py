"""``rebuild.md``, ``rebuild config [--from|--check]`` and ``rebuild scaffold`` (section 5.9)."""
import json
import unittest

from helpers import read, rule, write
from rebuild_fixture import DASH, RebuildBase, config_json

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import validator
from sdd_amber.rebuild_config import model

SAMPLE = """# Rebuild configuration
Created: 2026-12-21   Blueprint format: 1   Source version: 1.4.0

## Layers
behavior:          keep (always)
layers/design:     keep
layers/tech:       free

## Models
architect: opus
judge:     sonnet
tests:     sonnet
implement: sonnet
verify:    sonnet
review:    opus

## Options
source:                /home/me/work/my-project
old-code:              reference-only
target:                ../my-project-rebuild
pause-after-architect: yes
review-at-end:         yes
shortcuts:             keep
inbox-override:        no

## Build order
1. data
2. fees
"""


class GrammarTests(unittest.TestCase):
    def test_parse_sample(self):
        """[rebuild-config-12] The format of section 5.9 parses into the JSON form with camelCase option keys."""
        data = model.parse_text(SAMPLE)
        self.assertEqual(data["layers"], {"design": "keep", "tech": "free"})
        self.assertEqual(data["models"]["review"], "opus")
        self.assertEqual(data["options"]["oldCode"], "reference-only")
        self.assertIs(data["options"]["pauseAfterArchitect"], True)
        self.assertIs(data["options"]["inboxOverride"], False)
        self.assertEqual(data["buildOrder"], ["data", "fees"])
        self.assertEqual((data["created"], data["blueprintFormat"], data["sourceVersion"]), ("2026-12-21", 1, "1.4.0"))
        self.assertEqual(validator.validate_named(data, "rebuild-config"), [])

    def test_round_trip(self):
        """[rebuild-config-12] [rebuild-config-13] Rendering and parsing again gives the same document."""
        data = model.parse_text(SAMPLE)
        text = model.render_text(data)
        self.assertEqual(model.parse_text(text), data)
        self.assertIn("layers/design:     keep", text)
        self.assertIn("pause-after-architect: yes", text)
        self.assertIn("1. data\n2. fees", text)

    def assert_problem(self, text, fragment):
        with self.assertRaises(model.ConfigError) as ctx:
            model.parse_text(text)
        self.assertTrue(any(fragment in p for p in ctx.exception.problems), ctx.exception.problems)

    def test_unknown_keys_and_sections_are_errors(self):
        """[rebuild-config-12] An unknown key or section is an error; so are missing keys and bad values."""
        self.assert_problem(SAMPLE.replace("review:    opus", "review:    opus\nwriter: opus"), "unknown key 'writer'")
        self.assert_problem(SAMPLE.replace("shortcuts:             keep", "shortcuts: keep\ncolor: red"),
                            "unknown key 'color'")
        self.assert_problem(SAMPLE.replace("## Options", "## Extras\nx: y\n## Options"), "unknown section")
        self.assert_problem(SAMPLE.replace("layers/tech:       free", "tech: free"), "unknown key 'tech'")
        self.assert_problem(SAMPLE.replace("judge:     sonnet\n", ""), "key 'judge' is missing")
        self.assert_problem(SAMPLE.replace("judge:     sonnet", "judge: gpt"), "is not one of")
        self.assert_problem(SAMPLE.replace("old-code:              reference-only", "old-code: template"),
                            "old-code must be")
        self.assert_problem(SAMPLE.replace("2. fees", "3. fees"), "expected 2")
        self.assert_problem(SAMPLE.replace("2. fees", "2. data"), "appears twice")
        self.assert_problem(SAMPLE.replace("pause-after-architect: yes", "pause-after-architect: maybe"), "yes or no")
        self.assert_problem(SAMPLE.replace("## Build order\n1. data\n2. fees\n", ""), "'## Build order' is missing")
        self.assert_problem(SAMPLE.replace("Created: 2026-12-21   Blueprint format: 1   Source version: 1.4.0\n", ""),
                            "Created:")

    def test_json_checks(self):
        """[rebuild-config-13] The JSON form is checked against the schema and for unknown keys; layers/<id> keys
        are accepted."""
        data = config_json("../t")
        data["options"]["source"] = "/src"
        self.assertEqual(model.from_json(json.loads(json.dumps(data)))["layers"]["tech"], "keep")
        data2 = json.loads(json.dumps(data))
        data2["layers"] = {"layers/tech": "free"}
        self.assertEqual(model.from_json(data2)["layers"], {"tech": "free"})
        for mutate in (lambda d: d.update(extra=1), lambda d: d["options"].update(color="red"),
                       lambda d: d["models"].update(architect="gpt"), lambda d: d.update(buildOrder=[]),
                       lambda d: d["options"].pop("target")):
            broken = json.loads(json.dumps(data))
            mutate(broken)
            with self.assertRaises(model.ConfigError):
                model.from_json(broken)


class ConfigCommandTests(RebuildBase):
    def test_from_writes_and_json_prints(self):
        """[rebuild-config-13] `rebuild config --from` writes rebuild.md; `rebuild config --json` prints it."""
        self.make_source()
        code, doc, err = self.write_config_from(config_json(self.target))
        self.assertEqual(code, 0, (doc, err))
        self.assertEqual(doc["changed"], [".amber/rebuild.md"])
        text = read(self.root / ".amber" / "rebuild.md")
        self.assertTrue(text.startswith("# Rebuild configuration\nCreated: "))
        self.assertIn("Source version: 0.0.0", text)
        code, printed, _ = self.cli_json(self.root, "rebuild", "config")
        self.assertEqual(code, 0)
        self.assertEqual(validator.validate_named(printed, "rebuild-config"), [])
        self.assertEqual(printed["buildOrder"], ["fees", "members"])
        self.assertEqual(printed["models"]["implement"], "inherit")
        self.assertEqual(validator.validate_named(doc["preconditions"], "rebuild-preconditions"), [])

    def test_from_refuses_invalid_documents(self):
        """[rebuild-config-12] [rebuild-config-13] Unknown keys and unknown areas or layers refuse the document."""
        self.make_source()
        data = config_json(self.target)
        data["options"]["speed"] = "fast"
        code, doc, _ = self.write_config_from(data)
        self.assertEqual((code, doc["error"]["code"]), (1, "rebuild-config-invalid"))
        data = config_json(self.target, order=("fees", "unknown"))
        code, doc, _ = self.write_config_from(data)
        self.assertEqual(code, 1)
        self.assertIn("unknown area unknown", doc["error"]["message"])
        data = config_json(self.target)
        del data["layers"]["design"]
        code, doc, _ = self.write_config_from(data)
        self.assertIn("design has no keep/free choice", doc["error"]["message"])
        self.assertFalse((self.root / ".amber" / "rebuild.md").exists())
        code, doc, _ = self.cli_json(self.root, "rebuild", "config")
        self.assertEqual((code, doc["error"]["code"]), (2, "rebuild-config-missing"))

    def test_validation_errors_stop(self):
        """[rebuild-config-1] Validation errors stop before anything is written."""
        self.make_source()
        self.set_spec("fees", rules=[rule("fees-1", "x", decision="D09999")])
        code, doc, _ = self.write_config_from(config_json(self.target))
        self.assertEqual((code, doc["result"]), (1, "stop"))
        self.assertIn("validation", doc["stop"])
        self.assertFalse((self.root / ".amber" / "rebuild.md").exists())

    def test_inbox_stops_unless_override(self):
        """[rebuild-config-2] [rebuild-config-3] A non-empty inbox stops and recommends resolve; the override
        writes `inbox-override: yes`."""
        self.make_source()
        write(self.root / ".amber" / "inbox" / "note.md", "A wish.\n")
        code, doc, _ = self.write_config_from(config_json(self.target))
        self.assertEqual(code, 1)
        self.assertIn("/sdd-amber:resolve", doc["stop"])
        self.assertEqual(doc["inbox"]["items"], [".amber/inbox/note.md"])
        code, doc, _ = self.write_config_from(config_json(self.target, override=True))
        self.assertEqual(code, 0, doc)
        self.assertIn("inbox-override:        yes", read(self.root / ".amber" / "rebuild.md"))

    def test_check_reports_information_and_proposals(self):
        """[rebuild-config-4] [rebuild-config-6] [rebuild-config-9] `--check` lists rules without a test, review
        rules, shortcuts, and proposes a build order without 'Not applicable' areas, data first, api last."""
        self.make_source()
        write(self.root / ".amber" / "behavior" / "integrations" / "spec.md",
              read(self.root / ".amber" / "behavior" / "integrations" / "spec.md").replace(
                  "## Purpose\n", "## Purpose\nNot applicable.\n", 1).replace(
                  "Everything external the software uses", "Old text", 1))
        code, doc, _ = self.cli_json(self.root, "rebuild", "config", "--check")
        self.assertEqual(code, 0, doc)
        self.assertEqual(validator.validate_named(doc, "rebuild-preconditions"), [])
        self.assertIn("fees-1", doc["rulesWithoutTest"])
        self.assertEqual(sorted(doc["reviewRules"]), ["members-2", "tech-1"])
        self.assertEqual(doc["shortcuts"], {"rules": ["fees-2"], "decisions": ["D00001"]})
        order = doc["proposal"]["buildOrder"]
        self.assertEqual(order[0], "data")
        self.assertEqual(order[-1], "api")
        self.assertNotIn("integrations", order)
        self.assertIn("cannot be verified mechanically", doc["note"])


class ScaffoldTests(RebuildBase):
    def test_target_checks(self):
        """[rebuild-config-11] The target must not exist or be empty and must not contain the source."""
        self.make_source()
        write(self.target / "file.txt", "x")
        self.write_config_from(config_json(self.target))
        code, doc, _ = self.cli_json(self.root, "rebuild", "scaffold")
        self.assertEqual((code, doc["error"]["code"]), (1, "rebuild-target"))
        self.assertIn("not empty", doc["error"]["message"])
        self.write_config_from(config_json(self.tmp))
        code, doc, _ = self.cli_json(self.root, "rebuild", "scaffold")
        self.assertIn("contains the source project", doc["error"]["message"])
        self.write_config_from(config_json(self.root))
        code, doc, _ = self.cli_json(self.root, "rebuild", "scaffold")
        self.assertEqual(code, 1)
        empty = self.tmp / "empty"
        empty.mkdir()
        self.write_config_from(config_json(empty))
        code, doc, _ = self.cli_json(self.root, "rebuild", "scaffold")
        self.assertEqual(code, 0, doc)

    def test_copied_content(self):
        """[rebuild-config-14] [rebuild-config-15] [rebuild-config-18] .amber/ without inbox content, .state or
        runtime files, a fresh requests.md, audit and CHANGELOG copied, reference blocks, no code/tests/docs."""
        from sdd_amber.audit import events
        self.make_source()
        events.create_event(Blueprint(self.root), "baseline", "Baseline", source="extract", rules=["fees-1"])
        self.write_config_from(config_json(self.target))
        write(self.root / ".amber" / "inbox" / "note.md", "A wish.\n")
        write(self.root / ".amber" / "inbox" / "requests.md", "# Requests\n\nPlease add X.\n")
        for name in ("rebuild-progress.md", ".lock-tests", "rebuild-verdicts.json", "progress.json"):
            write(self.root / ".amber" / name, "old\n")
        write(self.root / ".amber" / ".state" / "trust.json", "{}")
        write(self.root / "CHANGELOG.md", "# Changelog\n")
        for name in ("src/app.py", "tests/test_app.py", "docs/guide.md"):
            write(self.root / name, "x\n")
        code, doc, _ = self.cli_json(self.root, "rebuild", "scaffold")
        self.assertEqual(code, 0, doc)
        amber = self.target / ".amber"
        self.assertEqual(sorted(p.name for p in (amber / "inbox").iterdir()), ["requests.md"])
        from sdd_amber import PLUGIN_ROOT
        self.assertEqual(read(amber / "inbox" / "requests.md"),
                         read(PLUGIN_ROOT / "templates" / "blueprint" / "inbox" / "requests.md"))
        for name in (".state", "rebuild-progress.md", ".lock-tests", "rebuild-verdicts.json", "progress.json"):
            self.assertFalse((amber / name).exists(), name)
        self.assertTrue((amber / "rebuild.md").is_file())
        self.assertTrue(list((amber / "audit").glob("E00001-baseline-*.md")))
        self.assertEqual(read(self.target / "CHANGELOG.md"), "# Changelog\n")
        self.assertIn("sdd-amber", read(self.target / "CLAUDE.md"))
        self.assertIn("sdd-amber", read(self.target / "AGENTS.md"))
        for name in ("src", "tests", "docs"):
            self.assertFalse((self.target / name).exists(), name)

    def test_status_reset_and_seed(self):
        """[rebuild-config-16] Implemented and shortcut rules become planned with Since —; the originals are in the
        seed rebuild-state.json, which is not a run yet."""
        self.make_target()
        bp = Blueprint(self.target)
        entries = bp.entry_map()
        for rule_id in ("fees-1", "fees-2", "fees-F1", "members-1", "members-2", "tech-1"):
            self.assertEqual((entries[rule_id].status, entries[rule_id].since), ("planned", DASH), rule_id)
        seed = json.loads(read(self.target / ".amber" / "rebuild-state.json"))
        self.assertNotIn("state", seed)
        self.assertEqual(seed["originalStatus"]["fees-2"], {"status": "shortcut", "since": "1.1.0"})
        self.assertEqual(seed["originalStatus"]["fees-1"], {"status": "implemented", "since": "1.0.0"})
        source = Blueprint(self.root).entry_map()
        self.assertEqual(source["fees-1"].status, "implemented")
        code, doc, _ = self.cli_json(self.target, "status")
        self.assertEqual(doc["runs"], [])
        code, doc, _ = self.cli_json(self.target, "lock-tests", "on")
        code, doc, _ = self.cli_json(self.target, "lock-tests", "off")
        self.assertEqual(code, 0, doc)
        code, doc, _ = self.cli_json(self.target, "validate")
        self.assertEqual(doc["errors"], [])

    def test_tech_free_clears_settings(self):
        """[rebuild-config-17] With the technology layer free the technology settings are cleared."""
        self.make_source()
        config = self.config()
        config.update({"areaPaths": {"fees": ["src/**"]}, "testPaths": ["tests/**"], "testCommand": ["pytest"],
                       "lintOnEdit": True, "goldenCommand": ["x", "{case}", "{actual}"]})
        self.save_config(config)
        self.write_config_from(config_json(self.target, tech="free"))
        code, doc, _ = self.cli_json(self.root, "rebuild", "scaffold")
        self.assertEqual(code, 0, doc)
        target = json.loads(read(self.target / ".amber" / "amber.json"))
        self.assertEqual((target["areaPaths"], target["testPaths"], target["testCommand"], target["lintOnEdit"],
                          target["goldenCommand"], target["testReport"]), ({}, [], None, False, None, None))
        self.assertIn("lintOnEdit", doc["cleared"])

    def test_tech_keep_keeps_settings_and_start_instructions(self):
        """[rebuild-config-17] [rebuild-config-19] A kept technology layer keeps the settings; the output tells
        exactly how to start the rebuild."""
        self.make_source()
        config = self.config()
        config["testCommand"] = ["pytest"]
        self.save_config(config)
        self.write_config_from(config_json(self.target))
        code, doc, _ = self.cli_json(self.root, "rebuild", "scaffold")
        self.assertEqual(json.loads(read(self.target / ".amber" / "amber.json"))["testCommand"], ["pytest"])
        self.assertEqual(len(doc["start"]), 4)
        self.assertIn("--add-dir", doc["start"][1])
        self.assertIn("/sdd-amber:rebuild", doc["start"][3])
        self.assertIn("permission mode", doc["start"][2])
        self.assertEqual(doc["cleared"], [])

    def test_start_without_old_code(self):
        """[rebuild-config-8] [rebuild-config-19] With old code 'none' no --add-dir is suggested."""
        self.make_source()
        self.write_config_from(config_json(self.target, old_code="none"))
        code, doc, _ = self.cli_json(self.root, "rebuild", "scaffold")
        self.assertNotIn("--add-dir", doc["start"][1])


if __name__ == "__main__":
    unittest.main()
