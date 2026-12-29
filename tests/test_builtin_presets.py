"""The built-in presets ``docs-split`` and ``linting`` (areas: presets)."""
import json
import unittest

from helpers import ProjectTestCase, read, run_cli, write

from sdd_amber import PLUGIN_ROOT
from sdd_amber.blueprint import spec as spec_mod
from sdd_amber.machine import validator
from sdd_amber.presets import sources

BUILTIN = PLUGIN_ROOT / "presets"
LANGUAGES = ("javascript", "typescript", "python", "rust", "go")
MARKERS = {"javascript": ("package.json", "{}"), "typescript": ("package.json", '{"devDependencies": {"typescript": "5"}}'),
           "python": ("pyproject.toml", "[project]\nname = 'x'\n"), "rust": ("Cargo.toml", "[package]\nname = 'x'\n"),
           "go": ("go.mod", "module x\n")}


class BuiltinFormat(unittest.TestCase):
    def test_presets_validate_and_parse(self):
        """[presets-F2][presets-21] Both built-in presets are valid, named as required, and their specs are layer specs."""
        for name, layer in (("docs-split", "docs"), ("linting", "linting")):
            preset = sources.Preset(BUILTIN / name, "built-in")
            sources.check_preset(preset)
            self.assertIsNone(preset.error, name)
            self.assertEqual(validator.validate_named(preset.data, "preset"), [])
            self.assertEqual(preset.layer, layer)
            parsed = spec_mod.parse_spec_text(read(preset.spec_path), preset.spec_path, "layer", layer)
            self.assertEqual((parsed.marker_kind, parsed.marker_id), ("layer", layer))
            self.assertEqual(parsed.problems, [])
            ids = [e.id for e in parsed.rules]
            self.assertEqual(ids, ["%s-%d" % (layer, n) for n in range(1, len(ids) + 1)])

    def test_language_setups_are_argument_lists(self):
        """[presets-15][presets-18][presets-29][presets-24] Every language setup sets the lint keys with argument lists."""
        preset = sources.Preset(BUILTIN / "linting", "built-in")
        sources.check_preset(preset)
        self.assertEqual(sorted(preset.language_setups), sorted(LANGUAGES))
        for lang, body in preset.language_setups.items():
            self.assertTrue(body["tools"], lang)
            for step in body["setup"]:
                self.assertTrue(step["description"] and all(isinstance(a, str) for a in step["command"]), lang)
            extra = body["amberJson"]
            self.assertIs(extra["lintOnEdit"], True)
            self.assertTrue(all(isinstance(a, str) for a in extra["lintCheckCommand"]))
            for rule in extra["lintRules"]:
                self.assertTrue(rule["glob"])
                self.assertIn("{file}", rule["format"])
                self.assertTrue(all(isinstance(a, str) for a in rule["lint"]))


class BuiltinInstall(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",), blocks=False)
        from unittest import mock
        import os
        patcher = mock.patch.dict(os.environ, {"SDD_AMBER_HOME": str(self.tmp / "home")})
        patcher.start()
        self.addCleanup(patcher.stop)

    def install(self, name, expect=0):
        code, out, err = run_cli(["presets", "install", name, "--json"], self.root)
        self.assertEqual(code, expect, err or out)
        return json.loads(out)

    def layer_text(self, layer):
        return read(self.root / ".amber" / "layers" / layer / "spec.md")

    def test_docs_split_installs_and_second_run_is_noop(self):
        """[presets-7][presets-9][presets-12][presets-21] docs-split fills the empty docs layer; a second install changes nothing."""
        doc = self.install("docs-split")
        self.assertEqual(doc["action"], "installed")
        self.assertIn("docs-1", self.layer_text("docs"))
        self.assertIn("docs-split", self.config()["installedPresets"])
        self.assertEqual([f["status"] for f in doc["files"]], ["copy", "copy"])
        before = self.layer_text("docs")
        self.assertEqual(self.install("docs-split")["action"], "unchanged")
        self.assertEqual(self.layer_text("docs"), before)

    def test_docs_split_files_never_overwrite(self):
        """[presets-16] An existing docs/user/index.md is reported and skipped."""
        write(self.root / "docs" / "user" / "index.md", "mine\n")
        doc = self.install("docs-split")
        status = {f["to"]: f["status"] for f in doc["files"]}
        self.assertEqual(status["docs/user/index.md"], "skip-exists")
        self.assertEqual(status["docs/developer/index.md"], "copy")

    def test_linting_per_language(self):
        """[presets-18][presets-29] linting picks the setup of the detected language and sets the lint keys; lint on edit waits for the setup."""
        for lang in LANGUAGES:
            with self.subTest(language=lang):
                self.setUp()
                name, body = MARKERS[lang]
                write(self.root / name, body)
                doc = self.install("linting")
                self.assertEqual(doc["languages"], [lang])
                self.assertFalse(doc["noLanguage"])
                self.assertFalse(doc["trustRequired"])
                self.assertTrue(doc["setup"])
                apply = doc["amberJson"]["apply"]
                self.assertNotIn("lintOnEdit", apply)  # waits for the setup (presets-27)
                self.assertEqual(len(apply["lintRules"]), 1)
                config = self.config()
                self.assertIs(config["lintOnEdit"], False)
                self.assertEqual(config["installedPresets"]["linting"]["deferred"], {"lintOnEdit": True})
                self.assertTrue(config["lintCheckCommand"])
                self.assertIn("- %s:" % lang, self.layer_text("linting"))
                self.assertNotIn("None chosen yet", self.layer_text("linting"))
                self.assertEqual(self.install("linting")["action"], "unchanged")

    def test_linting_several_languages_one_rule_each(self):
        """[presets-18] One lintRules entry per detected language."""
        write(self.root / "pyproject.toml", "[project]\nname = 'x'\n")
        write(self.root / "go.mod", "module x\n")
        doc = self.install("linting")
        self.assertEqual(sorted(doc["languages"]), ["go", "python"])
        self.assertEqual(len(self.config()["lintRules"]), 2)

    def test_linting_without_language(self):
        """[presets-26] No detected language: rules installed, tools 'none chosen yet', no inbox question, no lint settings."""
        doc = self.install("linting")
        self.assertTrue(doc["noLanguage"])
        self.assertIn("linting-1", self.layer_text("linting"))
        self.assertIn("None chosen yet.", self.layer_text("linting"))
        note = self.root / ".amber" / "inbox" / "preset-linting-no-language.md"
        self.assertFalse(note.exists())
        self.assertIs(self.config()["lintOnEdit"], False)
        self.assertEqual(self.install("linting")["action"], "unchanged")

    def test_filled_layer_gives_conflict_file(self):
        """[presets-8] A layer with content is never overwritten; a conflict file is written."""
        for name, layer in (("docs-split", "docs"), ("linting", "linting")):
            path = self.root / ".amber" / "layers" / layer / "spec.md"
            text = read(path)
            row = "| %s-1 | Own rule. | planned | — | review | — |\n" % layer
            write(path, text.replace("|---|---|---|---|---|---|\n", "|---|---|---|---|---|---|\n" + row, 1))
            before = read(path)
            doc = self.install(name)
            self.assertEqual(doc["action"], "conflict")
            self.assertEqual(read(path), before)
            self.assertTrue((self.root / ".amber" / "inbox" / ("preset-%s-conflict.md" % name)).is_file())


    def test_tools_are_completed_once_the_language_is_known(self):
        """[presets-26] Installing again after the tech layer names a language fills in the tools, without a question."""
        self.install("linting")
        tech = self.root / ".amber" / "layers" / "tech" / "spec.md"
        write(tech, read(tech).rstrip("\n") + "\n| tech-1 | The application is written in Go. | planned | \u2014 | review | \u2014 |\n")
        doc = self.install("linting")
        self.assertEqual(doc["action"], "completed")
        self.assertEqual(doc["languages"], ["go"])
        self.assertNotIn("None chosen yet.", self.layer_text("linting"))
        entry = self.config()["installedPresets"]["linting"]
        self.assertEqual((entry["languages"], entry["deferred"]), (["go"], {"lintOnEdit": True}))
        self.assertTrue(entry["setupPending"])
        self.assertTrue(self.config()["lintRules"])

    def test_implement_start_completes_a_preset_whose_tools_were_never_chosen(self):
        """[presets-28] complete_pending (used by implement start) chooses the tools once the language is known, also
        when someone wrote other text into the tools section, and leaves the setup pending."""
        from sdd_amber.blueprint.model import Blueprint
        from sdd_amber.presets import install as presets_install
        self.install("linting")
        layer = self.root / ".amber" / "layers" / "linting" / "spec.md"
        write(layer, read(layer).replace("None chosen yet.", "- gofmt and go vet."))
        tech = self.root / ".amber" / "layers" / "tech" / "spec.md"
        write(tech, read(tech).rstrip("\n") + "\n| tech-1 | The application is written in Go. | planned | \u2014 | review | \u2014 |\n")
        done = presets_install.complete_pending(Blueprint(self.root), "2026-01-02")
        self.assertEqual([(d["name"], d["languages"]) for d in done], [("linting", ["go"])])
        config = self.config()
        self.assertTrue(config["lintCheckCommand"])
        self.assertFalse(config["lintOnEdit"])
        self.assertTrue(config["installedPresets"]["linting"]["setupPending"])
        self.assertIn("- gofmt and go vet.", read(layer))  # text written by someone else stays
        self.assertEqual(presets_install.complete_pending(Blueprint(self.root), "2026-01-02"), [])


if __name__ == "__main__":
    unittest.main()
