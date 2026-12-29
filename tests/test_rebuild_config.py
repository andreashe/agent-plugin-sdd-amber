"""``rebuild.md``, ``rebuild config``, ``rebuild export`` and ``rebuild import``."""
import json
import shutil
import unittest

from helpers import ROOT, decision_text, read, rule, write
from rebuild_fixture import DASH, RebuildBase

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
        """[rebuild-config-12] [rebuild-config-42] Rendering and parsing again gives the same document."""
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


def tree(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*")
            if p.is_file() and ".state" not in p.parts and p.name not in ("status.json", "progress.json")}


class ExportTests(RebuildBase):
    def folder(self):
        return self.root / ".amber" / "rebuild" / "export"

    def manifest(self):
        return json.loads(read(self.folder() / "manifest.json"))

    def test_export_holds_everything_the_new_project_needs(self):
        """[rebuild-config-20] [rebuild-config-21] One folder with blueprint, audit, attachments, changelog, open inbox
        items, manifest and start page; no code, tests, docs, local state or files of an earlier rebuild."""
        from sdd_amber.audit import events
        self.make_source()
        events.create_event(Blueprint(self.root), "baseline", "Baseline", source="extract", rules=["fees-1"])
        amber = self.root / ".amber"
        write(amber / "behavior" / "fees" / "attachments" / "bank.md", "format\n")
        write(amber / "inbox" / "note.md", "A wish.\n")
        write(amber / "inbox" / "archive" / "old.md", "old\n")
        write(amber / ".state" / "trust.json", "{}")
        for name in ("rebuild-progress.md", ".lock-tests", "rebuild-verdicts.json", "progress.json", "rebuild.md"):
            write(amber / name, "old\n")
        write(amber / "rebuild" / "import" / "left-over.md", "x\n")
        write(self.root / "CHANGELOG.md", "# Changelog\n")
        for name in ("src/app.py", "tests/test_app.py", "docs/guide.md"):
            write(self.root / name, "x\n")
        doc = self.export()
        self.assertEqual(sorted(p.name for p in self.folder().iterdir()),
                         ["CHANGELOG.md", "START-HERE.md", "blueprint", "inbox", "manifest.json"])
        files = tree(self.folder())
        self.assertIn("blueprint/behavior/fees/attachments/bank.md", files)
        self.assertTrue([n for n in files if n.startswith("blueprint/audit/E00001-baseline")])
        self.assertTrue([n for n in files if n.startswith("blueprint/behavior/fees/decisions/D00001")])
        self.assertIn("inbox/note.md", files)
        for bad in (".state", "rebuild-progress.md", ".lock-tests", "rebuild-verdicts.json", "rebuild.md", "archive",
                    "left-over.md", "app.py", "test_app.py", "guide.md", "blueprint/inbox"):
            self.assertFalse([n for n in files if bad in n], bad)
        start = read(self.folder() / "START-HERE.md")
        for part in ("/sdd-amber:init", ".amber/rebuild/import/", "/sdd-amber:rebuild-import", "/sdd-amber:rebuild"):
            self.assertIn(part, start)
        self.assertEqual(validator.validate_named(self.manifest(), "rebuild-export"), [])
        self.assertEqual(validator.validate_named(doc, "command-result"), [])
        self.assertIn("export/", read(amber / "rebuild" / ".gitignore"))

    def test_validation_errors_and_active_runs_stop(self):
        """[rebuild-config-22] A stale index is repaired; validation errors or an active run list the reasons, write
        nothing and keep the earlier export."""
        self.make_source()
        index = self.root / ".amber" / "behavior" / "fees" / "decisions" / "index.md"
        write(index, "# stale\n")
        self.export()
        self.assertIn("D00001", read(index))
        before = tree(self.folder())
        path = next((self.root / ".amber" / "behavior" / "fees" / "decisions").glob("D00001-*.md"))
        good = read(path)
        write(path, "F" + good)
        doc = self.export(expect=1)
        self.assertEqual(doc["result"], "stop")
        self.assertTrue(doc["errors"][0]["path"].endswith(path.name))
        self.assertEqual(tree(self.folder()), before)
        write(path, good)
        write(self.root / ".amber" / ".state" / "implement-state.json", json.dumps({
            "schema": "sdd-amber/implement-state", "schemaVersion": 1, "kind": "implement", "state": "running",
            "step": "green", "steps": []}))
        doc = self.export(expect=1)
        self.assertIn("implement", doc["stop"])
        self.assertEqual(tree(self.folder()), before)

    def test_skill_repairs_formal_defects(self):
        """[rebuild-config-23] The export skill repairs format damage without asking and names every repair."""
        text = read(ROOT / "skills" / "rebuild-export" / "SKILL.md")
        self.assertIn("without asking", text)
        self.assertIn("stray character", text)
        self.assertIn("Name every repair", text)

    def test_open_inbox_and_information(self):
        """[rebuild-config-24] [rebuild-config-27] Open inbox items do not stop the export; rules without a test,
        review rules and shortcuts are reported."""
        self.make_source()
        write(self.root / ".amber" / "inbox" / "note.md", "A wish.\n")
        write(self.root / ".amber" / "inbox" / "requests.md", "# Requests\n\nPlease add X.\n")
        doc = self.export()
        self.assertEqual(doc["openInbox"], ["note.md", "requests.md"])
        self.assertIn("fees-1", doc["rulesWithoutTest"])
        self.assertEqual(sorted(doc["reviewRules"]), ["members-2", "tech-1"])
        self.assertEqual(doc["shortcuts"], {"rules": ["fees-2"], "decisions": ["D00001"]})

    def test_repeated_export_replaces_the_old_one(self):
        """[rebuild-config-25] A second export contains nothing of the first."""
        self.make_source()
        write(self.root / ".amber" / "inbox" / "note.md", "A wish.\n")
        self.export()
        write(self.folder() / "junk.md", "x")
        (self.root / ".amber" / "inbox" / "note.md").unlink()
        self.export()
        files = tree(self.folder())
        self.assertNotIn("junk.md", files)
        self.assertNotIn("inbox/note.md", files)
        self.assertEqual([p.name for p in (self.root / ".amber" / "rebuild").iterdir() if "tmp" in p.name], [])

    def test_detected_aspects(self):
        """[rebuild-config-26] Language, framework and every other layer with content, with the current value."""
        self.make_source()
        write(self.root / "package.json", json.dumps({"dependencies": {"express": "4", "typescript": "5"}}))
        self.set_spec("copy", rules=[rule("copy-1", "Texts are in German.", status="implemented", since="1.0.0")])
        self.export()
        aspects = {a["id"]: a for a in self.manifest()["aspects"]}
        self.assertEqual(sorted(aspects), ["copy", "framework", "language", "tech"])
        self.assertIn("typescript", aspects["language"]["current"])
        self.assertEqual(aspects["framework"]["current"], "Express")
        self.assertEqual(aspects["copy"]["rules"], [{"id": "copy-1", "text": "Texts are in German."}])
        self.assertEqual((aspects["language"]["layer"], aspects["copy"]["layer"]), ("tech", "copy"))

    def test_framework_of_other_ecosystems(self):
        """[rebuild-config-26] Frameworks are recognised from go.mod and Python files; unknown stays empty."""
        from sdd_amber.rebuild_config import aspects
        self.assertEqual(aspects.frameworks(self.root), [])
        write(self.root / "go.mod", "module x\n\nrequire github.com/gorilla/websocket v1.5.0\n")
        self.assertEqual(aspects.frameworks(self.root), ["Gorilla WebSocket"])
        write(self.root / "requirements.txt", "Django==5\nflask-login\n")
        self.assertEqual(aspects.frameworks(self.root), ["Gorilla WebSocket", "Django"])

    def test_build_order(self):
        """[rebuild-config-37] data first, api and integrations last, 'Not applicable' areas without rules left out."""
        self.make_source()
        path = self.root / ".amber" / "behavior" / "integrations" / "spec.md"
        write(path, read(path).replace("## Purpose\n", "## Purpose\nNot applicable.\n", 1))
        self.export()
        order = self.manifest()["buildOrder"]
        self.assertEqual((order[0], order[-1]), ("data", "api"))
        self.assertNotIn("integrations", order)


class ImportTests(RebuildBase):
    def config_of(self):
        return model.read(self.target)

    def test_import_as_it_was(self):
        """[rebuild-config-28] [rebuild-config-43] [rebuild-config-42] [rebuild-config-F4] Copying the export's content
        is enough; without a change every layer is kept and the defaults are used and shown."""
        self.make_source()
        self.transfer()
        moved = self.tmp / "gone"
        shutil.move(str(self.root), str(moved))     # the new project needs no access to the old one
        doc = self.import_()
        self.assertEqual(validator.validate_named(doc, "command-result"), [])
        config = self.config_of()
        self.assertEqual(set(config["layers"].values()), {"keep"})
        options = config["options"]
        self.assertEqual((options["oldCode"], options["shortcuts"], options["reviewAtEnd"],
                          options["pauseAfterArchitect"]), ("none", "keep", True, False))
        self.assertEqual(config["models"]["architect"], self.tconfig()["models"]["architect"])
        self.assertEqual(config["buildOrder"][0], "data")
        self.assertEqual(doc["defaults"]["oldCode"], "none")
        code, printed, _ = self.cli_json(self.target, "rebuild", "config")
        self.assertEqual((code, printed), (0, config))
        code, status, _ = self.cli_json(self.target, "validate")
        self.assertEqual(status["errors"], [])
        self.assertEqual(self.next()["status"], "running")

    def test_folder_inside_the_import_folder(self):
        """[rebuild-config-28] The export folder itself may be dropped into the import folder; two exports are refused."""
        self.make_source()
        self.export()
        self.new_project()
        self.copy_export("export")
        self.assertEqual(self.import_("--check")["export"]["name"], self.root.name)
        self.copy_export("second")
        doc = self.import_("--check", expect=1)
        self.assertEqual(doc["error"]["code"], "import-ambiguous")

    def test_empty_import_folder_says_what_to_do(self):
        """[rebuild-config-28] Without an export nothing changes and the message says what to copy where."""
        self.new_project()
        before = tree(self.target)
        doc = self.import_(expect=1)
        self.assertEqual(doc["error"]["code"], "import-empty")
        for part in ("/sdd-amber:rebuild-export", ".amber/rebuild/export", ".amber/rebuild/import"):
            self.assertIn(part, doc["error"]["message"])
        self.assertEqual(tree(self.target), before)

    def test_skill_asks_once(self):
        """[rebuild-config-29] The import skill has one question, takes wishes per aspect and asks nothing afterwards."""
        text = read(ROOT / "skills" / "rebuild-import" / "SKILL.md")
        for part in ("Everything as it was", "Choose what changes", "ask nothing more"):
            self.assertIn(part, text)

    def test_change_of_language_frees_technology(self):
        """[data-F7][rebuild-config-30] [rebuild-config-31] [rebuild-config-35] [rebuild-config-43] A changed language frees the
        technology layer, clears its settings, records the wish and what stays; the rebuild runs through."""
        self.make_source()
        config = self.config()
        config.update({"areaPaths": {"fees": ["src/**"]}, "testPaths": ["tests/**"], "testCommand": ["pytest"],
                       "lintOnEdit": True, "goldenCommand": ["x", "{case}", "{actual}"]})
        self.save_config(config)
        write(self.root / "package.json", json.dumps({"dependencies": {"express": "4"}}))
        self.transfer()
        doc = self.import_("--change", "language=Rust = fast")
        layers = self.config_of()["layers"]
        self.assertEqual((layers["tech"], layers["design"]), ("free", "keep"))
        self.assertFalse(self.config_of()["options"]["pauseAfterArchitect"])
        target = self.tconfig()
        self.assertEqual((target["areaPaths"], target["testPaths"], target["testCommand"], target["lintOnEdit"],
                          target["goldenCommand"], target["testReport"]), ({}, [], None, False, None, None))
        self.assertIn("testCommand", doc["cleared"])
        choices = read(self.target / ".amber" / "rebuild" / "import" / "choices.md")
        self.assertRegex(choices, r"Change: Programming language .*Rust = fast")
        self.assertRegex(choices, r"Keep: Framework .*Express")

    def test_unknown_aspect_changes_nothing(self):
        """[rebuild-config-33] A wrong choice is refused before anything changes."""
        self.make_source()
        self.transfer()
        before = tree(self.target)
        doc = self.import_("--change", "colour=red", expect=1)
        self.assertIn("language", doc["error"]["message"])
        self.assertEqual(tree(self.target), before)

    def test_damaged_export_changes_nothing(self):
        """[rebuild-config-33] An export that does not validate leaves the project as it was."""
        self.make_source()
        self.transfer()
        path = next((self.target / ".amber" / "rebuild" / "import" / "blueprint" / "behavior" / "fees" /
                     "decisions").glob("D00001-*.md"))
        write(path, "F" + read(path))
        before = tree(self.target)
        doc = self.import_(expect=1)
        self.assertEqual(doc["error"]["code"], "import-invalid")
        self.assertIn("D00001", doc["error"]["message"])
        self.assertEqual(tree(self.target), before)

    def test_existing_work_is_protected(self):
        """[rebuild-config-32] A project with its own rules is replaced only on request, after a backup."""
        self.make_source()
        self.transfer()
        path = self.target / ".amber" / "behavior" / "data" / "decisions" / "D00001-own.md"
        write(path, decision_text("D00001", title="Own work"))
        before = tree(self.target)
        self.assertFalse(self.import_("--check")["project"]["empty"])
        doc = self.import_(expect=1)
        self.assertEqual(doc["error"]["code"], "import-project-not-empty")
        self.assertEqual(tree(self.target), before)
        doc = self.import_("--replace")
        self.assertIn("Own work", read(self.target / doc["backup"] / "behavior" / "data" / "decisions" / path.name))
        self.assertFalse(path.exists())
        self.assertIn("fees-1", Blueprint(self.target).entry_map())
        self.assertEqual(len([p for p in (self.target / ".amber" / "inbox").glob("*.md")]), 1)

    def test_inbox_items_are_merged(self):
        """[rebuild-config-24] Exported items land in the inbox; files of the new project are never overwritten."""
        self.make_source()
        write(self.root / ".amber" / "inbox" / "note.md", "Old wish.\n")
        write(self.root / ".amber" / "inbox" / "requests.md", "# Requests\n\nPlease add X.\n")
        self.transfer()
        write(self.target / ".amber" / "inbox" / "note.md", "New wish.\n")
        write(self.target / ".amber" / "inbox" / "requests.md", "# Requests\n\nUse Node.\n")
        doc = self.import_()
        inbox = self.target / ".amber" / "inbox"
        self.assertEqual(read(inbox / "note.md"), "New wish.\n")
        self.assertEqual(read(inbox / "imported-note.md"), "Old wish.\n")
        self.assertIn("Use Node.", read(inbox / "requests.md"))
        self.assertIn("Please add X.", read(inbox / "imported-requests.md"))
        self.assertEqual(doc["openInbox"], [".amber/inbox/imported-note.md", ".amber/inbox/imported-requests.md"])
        self.assertTrue(self.config_of()["options"]["inboxOverride"])

    def test_statuses_are_reset_and_remembered(self):
        """[rebuild-config-34] Implemented and shortcut rules become planned with Since reset; the originals are kept
        in the seed state, which is not a run yet."""
        self.make_target()
        entries = Blueprint(self.target).entry_map()
        for rule_id in ("fees-1", "fees-2", "fees-F1", "members-1", "members-2", "tech-1"):
            self.assertEqual((entries[rule_id].status, entries[rule_id].since), ("planned", DASH), rule_id)
        seed = json.loads(read(self.target / ".amber" / "rebuild-state.json"))
        self.assertNotIn("state", seed)
        self.assertEqual(seed["originalStatus"]["fees-2"], {"status": "shortcut", "since": "1.1.0"})
        self.assertEqual(seed["originalStatus"]["fees-1"], {"status": "implemented", "since": "1.0.0"})
        code, doc, _ = self.cli_json(self.target, "status")
        self.assertEqual(doc["runs"], [])
        code, doc, _ = self.cli_json(self.target, "lock-tests", "on")
        code, doc, _ = self.cli_json(self.target, "lock-tests", "off")
        self.assertEqual(code, 0, doc)

    def test_old_code_only_on_request_and_when_reachable(self):
        """[rebuild-config-38] Old code is reference-only on request; an unreachable source is refused."""
        self.make_source()
        self.transfer()
        doc = self.import_(answers={"oldCode": "reference-only"})
        self.assertEqual(self.config_of()["options"]["oldCode"], "reference-only")
        self.assertTrue([line for line in doc["next"] if "--add-dir" in line])
        shutil.move(str(self.root), str(self.tmp / "gone"))
        doc = self.import_("--replace", answers={"oldCode": "reference-only"}, expect=1)
        self.assertEqual(doc["error"]["code"], "import-old-code")

    def test_refused_in_the_source_and_during_a_rebuild(self):
        """[rebuild-config-F2][rebuild-config-39] No import in the source project itself nor over a rebuild that is not archived."""
        self.make_source()
        self.export()
        shutil.copytree(str(self.root / ".amber" / "rebuild" / "export"),
                        str(self.root / ".amber" / "rebuild" / "import"), dirs_exist_ok=True)
        code, doc, _ = self.cli_json(self.root, "rebuild", "import", "--replace")
        self.assertEqual((code, doc["error"]["code"]), (1, "import-same-project"))
        self.new_project()
        self.copy_export()
        self.import_()
        self.next()
        doc = self.import_("--replace", expect=1)
        self.assertEqual(doc["error"]["code"], "import-run-exists")

    def test_format_versions(self):
        """[rebuild-config-40] An older export is migrated during the import, a newer one is refused."""
        from sdd_amber.migrate import steps
        self.addCleanup(steps.unregister_step, 1)
        self.make_source()
        self.transfer()
        path = self.target / ".amber" / "rebuild" / "import" / "blueprint" / "amber.json"
        data = json.loads(read(path))
        write(path, json.dumps(dict(data, formatVersion=99)))
        doc = self.import_(expect=1)
        self.assertEqual(doc["error"]["code"], "import-too-new")
        self.assertIn("update the plugin", doc["error"]["message"])
        write(path, json.dumps(dict(data, formatVersion=0)))
        steps.register_step(1, lambda ctx: ctx.write(".amber/behavior/marker.md", "x\n", "marker"))
        self.import_()
        self.assertEqual(self.tconfig()["formatVersion"], 1)
        self.assertTrue((self.target / ".amber" / "behavior" / "marker.md").is_file())

    def test_end_message_and_next_action(self):
        """[rebuild-config-41] [api-68] [api-76] [status-35] The end names the import folder, requests.md and the rebuild; the status'
        next action starts the rebuild."""
        self.make_source()
        self.transfer()
        text = " ".join(self.import_()["next"])
        for part in (".amber/rebuild/import/", ".amber/inbox/requests.md", "/sdd-amber:rebuild"):
            self.assertIn(part, text)
        code, doc, _ = self.cli_json(self.target, "status")
        self.assertEqual((doc["nextAction"]["what"], doc["nextAction"]["command"]), ("run-rebuild", "/sdd-amber:rebuild"))
        self.next()
        code, doc, _ = self.cli_json(self.target, "status")
        self.assertIn("Resume", doc["nextAction"]["hint"])

    def test_check_document(self):
        """[rebuild-config-26] [rebuild-config-28] `--check` shows export, aspects, project and material; writes nothing."""
        self.make_source()
        self.transfer()
        write(self.target / ".amber" / "rebuild" / "import" / "extra.md", "x\n")
        before = tree(self.target)
        doc = self.import_("--check")
        self.assertEqual(validator.validate_named(doc, "rebuild-import-check"), [])
        self.assertEqual(doc["material"], [".amber/rebuild/import/extra.md"])
        self.assertTrue(doc["project"]["empty"])
        self.assertEqual([a["id"] for a in doc["aspects"]], ["language", "framework", "tech"])
        self.assertEqual(tree(self.target), before)

    def test_skills(self):
        """[rebuild-config-F3] Both skills exist, are started by the user only, and rebuild-config is gone."""
        for name in ("rebuild-export", "rebuild-import"):
            text = read(ROOT / "skills" / name / "SKILL.md")
            self.assertIn("name: %s\n" % name, text)
            self.assertIn("disable-model-invocation: true", text)
        self.assertFalse((ROOT / "skills" / "rebuild-config").exists())


if __name__ == "__main__":
    unittest.main()
