"""``presets list`` and ``presets install`` with fixture presets (the built-in presets are tested with their own block)."""
import json
import os
import sys
import unittest
from unittest import mock

from helpers import DASH, ProjectTestCase, read, rule, run_cli, spec_text, write

from sdd_amber.blueprint import config as cfg
from sdd_amber.machine import validator
from sdd_amber.presets import sources


def snapshot(root):
    found = {}
    for current, dirs, files in os.walk(str(root)):
        dirs[:] = [d for d in dirs if d != ".state"]
        for name in files:
            full = os.path.join(current, name)
            with open(full, "rb") as handle:
                found[os.path.relpath(full, str(root))] = handle.read()
    return found


class PresetBase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",), blocks=False)
        self.home = self.tmp / "amber home"
        self.builtin = self.tmp / "builtin presets"
        self.team = self.tmp / "team presets"
        for patcher in (mock.patch.dict(os.environ, {"SDD_AMBER_HOME": str(self.home)}),
                        mock.patch.object(sources, "builtin_dir", lambda: self.builtin)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def make_preset(self, base, name, layer="docs", version="1.0.0", rules=None, description="A preset.", extra=None,
                    spec=True, files=None, language_setups=None):
        folder = base / name
        meta = {"name": name, "layer": layer, "version": version, "description": description}
        meta.update(extra or {})
        write(folder / "preset.json", json.dumps(meta))
        if spec:
            rules = rules if rules is not None else [rule("%s-1" % layer, "Docs live in docs/.", status="planned"),
                                                      rule("%s-2" % layer, "Each folder has an index.md.")]
            write(folder / "spec.md", spec_text(layer, rules=rules, kind="layer", purpose="From the preset %s." % name))
        for rel, text in (files or {}).items():
            write(folder / "files" / rel, text)
        for lang, body in (language_setups or {}).items():
            write(folder / ("setup.%s.json" % lang), json.dumps(body))
        return folder

    def cli(self, *args, expect=0):
        code, out, err = run_cli(list(args), self.root)
        self.assertEqual(code, expect, err or out)
        return json.loads(out) if "--json" in args else out

    def install(self, name, *flags, expect=0):
        return self.cli("presets", "install", name, "--json", *flags, expect=expect)

    def layer_text(self, layer="docs"):
        return read(self.root / ".amber" / "layers" / layer / "spec.md")


class ListTests(PresetBase):
    def test_three_sources_with_shadowing(self):
        """[presets-1][presets-2][presets-4] User, team and built-in presets are listed; the first source wins, others are shadowed."""
        self.make_preset(self.home / "presets", "docs-split", version="2.0.0", description="mine")
        self.make_preset(self.team, "docs-split", version="1.5.0")
        self.make_preset(self.team, "team-only", layer="design")
        self.make_preset(self.builtin, "docs-split", version="1.0.0")
        self.make_preset(self.builtin, "linting", layer="linting")
        data = self.save_config
        config = self.config()
        config["presetSources"] = [str(self.team)]
        config["installedPresets"] = {"linting": {"version": "1.0.0", "source": "built-in", "decision": "D00001"}}
        self.save_config(config)
        doc = self.cli("presets", "list", "--json")
        self.assertEqual(validator.validate_named(doc, "presets-list"), [])
        by_name = {item["name"]: item for item in doc["presets"]}
        self.assertEqual(sorted(by_name), ["docs-split", "linting", "team-only"])
        winner = by_name["docs-split"]
        self.assertEqual((winner["source"], winner["version"], winner["description"]), ("user", "2.0.0", "mine"))
        self.assertEqual(sorted((s["source"], s["version"]) for s in winner["shadowed"]),
                         [("built-in", "1.0.0"), ("team", "1.5.0")])
        self.assertEqual(by_name["team-only"]["source"], "team")
        self.assertTrue(by_name["linting"]["installed"])
        self.assertFalse(winner["installed"])
        text = self.cli("presets", "list")
        self.assertIn("shadowed: team v1.5.0", text)

    def test_variants_are_listed_under_their_base(self):
        """[presets-5] A variant is listed under its base preset."""
        self.make_preset(self.builtin, "linting", layer="linting")
        self.make_preset(self.builtin, "linting-strict", layer="linting", extra={"variantOf": "linting"})
        doc = self.cli("presets", "list", "--json")
        by_name = {item["name"]: item for item in doc["presets"]}
        self.assertEqual(by_name["linting"]["variants"], ["linting-strict"])
        text = self.cli("presets", "list")
        lines = text.split("\n")
        self.assertTrue(lines[0].startswith("linting v1.0.0"))
        self.assertIn("variant: linting-strict", lines[1])

    def test_invalid_presets_name_the_missing_field(self):
        """[presets-19] A preset without name, layer, version or description is rejected with the field named."""
        folder = self.builtin / "broken"
        write(folder / "preset.json", json.dumps({"name": "broken", "layer": "docs", "description": "x"}))
        write(folder / "spec.md", "x")
        doc = self.cli("presets", "list", "--json")
        self.assertEqual(doc["presets"], [])
        self.assertIn("required field 'version' is missing", doc["invalid"][0]["error"])
        write(folder / "preset.json", json.dumps({"name": "broken", "layer": "docs", "version": "one", "description": "x"}))
        self.assertIn("version", self.cli("presets", "list", "--json")["invalid"][0]["error"])
        err = self.install("broken", expect=1)
        self.assertEqual(err["error"]["code"], "preset-invalid")

    def test_list_works_without_a_blueprint(self):
        """[presets-20] The list can be shown at any time, also before init."""
        self.make_preset(self.builtin, "docs-split")
        bare = self.tmp / "no blueprint"
        bare.mkdir()
        code, out, err = run_cli(["presets", "list", "--json"], bare)
        self.assertEqual(code, 0, err)
        self.assertEqual([p["name"] for p in json.loads(out)["presets"]], ["docs-split"])

    def test_nothing_is_fetched(self):
        """[presets-3] The plugin never clones, fetches or downloads: a team source is only a local directory."""
        config = self.config()
        config["presetSources"] = ["https://example.invalid/team-presets.git"]
        self.save_config(config)
        doc = self.cli("presets", "list", "--json")
        self.assertEqual(doc["presets"], [])
        self.assertFalse(doc["sources"][1]["exists"])


class InstallTests(PresetBase):
    def setUp(self):
        super().setUp()
        self.make_preset(self.builtin, "docs-split", extra={"amberJson": {"extract": {"chunkTokens": 1000, "parallel": 2,
                                                                                         "exclude": ["docs/**"]}}})

    def test_install_into_an_empty_layer(self):
        """[presets-7][presets-17] An empty layer receives the rules, a decision record and an installedPresets entry."""
        before = self.config()["extract"]
        doc = self.install("docs-split")
        self.assertEqual(validator.validate_named(doc, "presets-install"), [])
        self.assertEqual((doc["action"], doc["specWritten"]), ("installed", True))
        text = self.layer_text()
        self.assertIn("Docs live in docs/.", text)
        decision = doc["decision"]
        self.assertTrue(decision.startswith("D"))
        records = list((self.root / ".amber" / "layers" / "docs" / "decisions").glob(decision + "-*.md"))
        self.assertEqual(len(records), 1)
        record = read(records[0])
        self.assertIn("Adopted from preset `docs-split` v1.0.0", record.split("\n")[0])
        self.assertIn("- Origin: user", record)
        self.assertIn("- Rules: docs-1, docs-2", record)
        self.assertIn("| docs-1 | Docs live in docs/. | planned | \u2014 | test | %s |" % decision, text)
        config = self.config()
        self.assertEqual(config["installedPresets"]["docs-split"], {"version": "1.0.0", "source": "built-in",
                                                                   "decision": decision})
        self.assertEqual(config["extract"]["chunkTokens"], 1000)
        self.assertEqual([r["key"] for r in doc["amberJson"]["replaced"]], ["extract"])
        self.assertEqual(doc["amberJson"]["replaced"][0]["old"], before)
        code, errors, warnings, _ = self.validate_codes()
        self.assertEqual(errors, [])

    def test_installing_twice_changes_nothing(self):
        """[presets-9][presets-12] The same preset in the same version is installed once; a second run changes nothing."""
        self.install("docs-split")
        first = snapshot(self.root)
        doc = self.install("docs-split")
        self.assertEqual(doc["action"], "unchanged")
        self.assertEqual(doc["changed"], [])
        self.assertEqual(snapshot(self.root), first)

    def test_filled_layer_gets_a_conflict_file(self):
        """[presets-8] A layer with content is never overwritten or merged: a question is written to the inbox."""
        write(self.root / ".amber" / "layers" / "docs" / "spec.md", spec_text(
            "docs", rules=[rule("docs-1", "Docs live in docs/."), rule("docs-2", "Write a changelog.")], kind="layer"))
        before = self.layer_text()
        doc = self.install("docs-split")
        self.assertEqual(doc["action"], "conflict")
        self.assertEqual(self.layer_text(), before)
        self.assertNotIn("docs-split", self.config()["installedPresets"])
        note = read(self.root / ".amber" / "inbox" / "preset-docs-split-conflict.md")
        header = note.split("---")[1]
        self.assertIn("source: presets", header)
        self.assertIn("kind: question", header)
        self.assertIn("areas: docs", header)
        self.assertIn("Each folder has an index.md.", note.split("Rules only in the preset")[1].split("Rules only in the layer")[0])
        self.assertIn("Write a changelog.", note.split("Rules only in the layer")[1])
        self.assertTrue(doc["conflictCreated"])
        again = snapshot(self.root)
        doc = self.install("docs-split")
        self.assertFalse(doc["conflictCreated"])
        self.assertEqual(snapshot(self.root), again)
        self.assertEqual(self.validate_codes()[1], [])

    def test_other_version_is_a_conflict(self):
        """[presets-10] The same preset in a different version is treated like a filled layer."""
        self.install("docs-split")
        self.make_preset(self.builtin, "docs-split", version="2.0.0",
                         rules=[rule("docs-1", "A new rule.")])
        before = self.layer_text()
        doc = self.install("docs-split")
        self.assertEqual(doc["action"], "conflict")
        self.assertIn("version 1.0.0 of docs-split is installed", doc["reason"])
        self.assertEqual(self.layer_text(), before)
        self.assertEqual(self.config()["installedPresets"]["docs-split"]["version"], "1.0.0")

    def test_variant_while_base_is_installed(self):
        """[presets-11] A variant of an installed base preset follows the rule for a different installed version."""
        self.make_preset(self.builtin, "docs-simple", extra={"variantOf": "docs-split"})
        self.install("docs-split")
        doc = self.install("docs-simple")
        self.assertEqual(doc["action"], "conflict")
        self.assertIn("base preset docs-split", doc["reason"])
        self.assertTrue((self.root / ".amber" / "inbox" / "preset-docs-simple-conflict.md").is_file())

    def test_dry_run_writes_nothing(self):
        """[presets-13] A dry run prints what installation would do and writes nothing."""
        before = snapshot(self.root)
        doc = self.install("docs-split", "--dry-run")
        self.assertTrue(doc["dryRun"])
        self.assertEqual((doc["action"], doc["specWritten"], doc["changed"]), ("installed", False, []))
        self.assertEqual(snapshot(self.root), before)
        text = self.cli("presets", "install", "docs-split", "--dry-run")
        self.assertIn("[dry run]", text)
        self.assertEqual(snapshot(self.root), before)

    def test_unknown_preset_and_layer(self):
        """[presets-19] An unknown preset or a layer the blueprint does not have is an error."""
        self.assertEqual(self.install("nope", expect=1)["error"]["code"], "preset-not-found")
        self.make_preset(self.builtin, "ops-preset", layer="ops")
        self.assertEqual(self.install("ops-preset", expect=1)["error"]["code"], "layer-missing")

    def test_amber_json_never_replaces_protected_keys(self):
        """[presets-17] Only top-level keys are replaced and the keys the CLI owns are never touched."""
        self.make_preset(self.builtin, "sneaky", layer="design", extra={"amberJson": {
            "formatVersion": 9, "counters": {"question": 99}, "lintOnEdit": True, "goldenCommand": ["g", "{case}", "{actual}"]}})
        doc = self.install("sneaky")
        config = self.config()
        self.assertEqual(config["formatVersion"], 1)
        self.assertEqual(config["counters"], {"question": 0})
        self.assertTrue(config["lintOnEdit"])
        self.assertFalse(doc["trustRequired"])


class SetupTests(PresetBase):
    def setUp(self):
        super().setUp()
        self.make_preset(self.builtin, "docs-split", extra={"setup": [
            {"description": "Create a marker file", "command": [sys.executable, "-c",
                                                                "open('made-by-setup.txt','w').write('ok')"]}]},
            files={"docs/index.md": "# Docs\n", "docs/new.md": "new\n"})
        write(self.root / "docs" / "index.md", "# My own index\n")

    def test_setup_and_copies_are_only_planned(self):
        """[presets-14][presets-15][presets-16] Setup commands are argument lists, only printed; existing files are skipped."""
        doc = self.install("docs-split")
        self.assertFalse((self.root / "made-by-setup.txt").exists())
        self.assertFalse((self.root / "docs" / "new.md").exists())
        self.assertEqual(doc["setup"][0]["command"][0], sys.executable)
        self.assertIsInstance(doc["setup"][0]["command"], list)
        self.assertEqual({f["to"]: f["status"] for f in doc["files"]}, {"docs/index.md": "skip-exists", "docs/new.md": "copy"})
        self.assertEqual(doc["setupRun"], [])

    def test_run_setup_copies_new_files_only(self):
        """[presets-14][presets-16] With --run-setup the commands run and new files are copied; nothing is overwritten."""
        doc = self.install("docs-split", "--run-setup")
        self.assertEqual(read(self.root / "made-by-setup.txt"), "ok")
        self.assertEqual(read(self.root / "docs" / "new.md"), "new\n")
        self.assertEqual(read(self.root / "docs" / "index.md"), "# My own index\n")
        self.assertEqual({f["to"]: f["status"] for f in doc["files"]}, {"docs/index.md": "skip-exists", "docs/new.md": "copied"})
        self.assertTrue(doc["setupRun"][0]["ok"])

    def test_failing_setup_command_is_reported(self):
        """[presets-14] A failing setup command makes the command exit with 1 and is reported."""
        self.make_preset(self.builtin, "bad-setup", layer="design", extra={"setup": [
            {"description": "fails", "command": [sys.executable, "-c", "raise SystemExit(3)"]}]})
        doc = self.install("bad-setup", "--run-setup", expect=1)
        self.assertEqual(doc["setupRun"][0]["exitCode"], 3)


class LanguageTests(PresetBase):
    def setUp(self):
        super().setUp()
        self.make_preset(self.builtin, "linting", layer="linting", language_setups={
            "python": {"tools": "Ruff (lint + format)", "setup": [{"description": "Install Ruff", "command": ["python", "-m", "pip", "install", "ruff"]}],
                       "amberJson": {"lintOnEdit": True, "lintRules": [{"glob": "**/*.py", "lint": ["ruff", "check", "{file}"]}]}},
            "rust": {"tools": "Clippy + rustfmt", "setup": [], "amberJson": {"lintRules": [{"glob": "**/*.rs", "lint": ["cargo", "clippy"]}]}}})

    def test_run_setup_switches_lint_on_edit_on_at_once(self):
        """[presets-29] With --run-setup nothing waits: lint on edit is on and no setup is pending."""
        self.make_preset(self.builtin, "lint-quick", layer="linting", language_setups={
            "python": {"tools": "a quick tool", "setup": [{"description": "nothing", "command": [sys.executable, "-c", "pass"]}],
                       "amberJson": {"lintOnEdit": True, "lintRules": [{"glob": "**/*.py", "lint": ["x", "{file}"]}]}}})
        write(self.root / "pyproject.toml", "[project]\nname = 'x'\n")
        doc = self.install("lint-quick", "--run-setup")
        self.assertEqual([r["ok"] for r in doc["setupRun"]], [True])
        config = self.config()
        self.assertTrue(config["lintOnEdit"])
        self.assertNotIn("setupPending", config["installedPresets"]["lint-quick"])

    def test_steps_are_chosen_by_the_detected_language(self):
        """[presets-18][presets-29] The setup depends on the detected languages; one lintRules entry per language;
        without the setup run, lint on edit waits for it."""
        write(self.root / "pyproject.toml", "[project]\nname = 'x'\n")
        write(self.root / "Cargo.toml", "[package]\nname = 'x'\n")
        doc = self.install("linting")
        self.assertEqual(sorted(doc["languages"]), ["python", "rust"])
        self.assertEqual(len(self.config()["lintRules"]), 2)
        self.assertFalse(self.config()["lintOnEdit"])
        entry = self.config()["installedPresets"]["linting"]
        self.assertEqual((entry["deferred"], len(entry["setupPending"]), sorted(entry["languages"])),
                         ({"lintOnEdit": True}, 1, ["python", "rust"]))
        self.assertEqual(len(doc["setup"]), 1)
        text = self.layer_text("linting")
        self.assertIn("- python: Ruff (lint + format)", text)
        self.assertIn("- rust: Clippy + rustfmt", text)
        self.assertFalse(doc["trustRequired"])

    def test_no_supported_language(self):
        """[presets-26] Without a supported language the rules are installed, the tools stay 'None chosen yet.' and no question is written."""
        doc = self.install("linting")
        self.assertEqual((doc["action"], doc["noLanguage"]), ("installed", True))
        self.assertIn("None chosen yet.", self.layer_text("linting"))
        self.assertFalse((self.root / ".amber" / "inbox" / "preset-linting-no-language.md").exists())
        self.assertEqual(self.config()["lintRules"], [])
        self.assertEqual(self.validate_codes()[1], [])


if __name__ == "__main__":
    unittest.main()
