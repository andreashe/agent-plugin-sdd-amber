"""``init-blueprint``, ``area add``, ``layer add``, ``detect`` and the CLAUDE.md / AGENTS.md blocks."""
import json
import os
import unittest

from helpers import ROOT, ProjectTestCase, read, run_cli, write

from sdd_amber.blueprint import rulebook
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.init import create, detect, refblocks
from sdd_amber.init.templating import render
from sdd_amber.machine import validator

DEFAULT_LAYERS = ["design", "tech", "copy", "operations", "docs", "linting"]


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class InitBlueprintTests(ProjectTestCase):
    def init(self, *args):
        return run_cli(["init-blueprint", "--name", "Club \u00e4", "--description", "A club tool."] + list(args), self.root)

    def test_creates_standard_structure(self):
        """[init-1] A new blueprint has README, amber.json, .gitignore, overview, the standard areas, six layers and only requests.md in the inbox."""
        code, out, _ = self.init()
        self.assertEqual(code, 0)
        amber = self.root / ".amber"
        for name in ("README.md", "amber.json", ".gitignore", "behavior/overview.md", "inbox/requests.md"):
            self.assertTrue((amber / name).is_file(), name)
        for area in ("data", "api", "integrations"):
            self.assertTrue((amber / "behavior" / area / "spec.md").is_file())
            self.assertTrue((amber / "behavior" / area / "decisions" / "index.md").is_file())
        for layer in DEFAULT_LAYERS:
            self.assertTrue((amber / "layers" / layer / "spec.md").is_file())
            self.assertTrue((amber / "layers" / layer / "decisions" / "index.md").is_file())
        self.assertEqual(sorted(p.name for p in (amber / "inbox").iterdir()), ["requests.md"])
        self.assertIn("changed files:", out)

    def test_import_folder(self):
        """[init-26] init creates the import folder with a page that explains it; repair adds it to older projects."""
        self.init()
        folder = self.root / ".amber" / "rebuild" / "import"
        self.assertEqual([p.name for p in folder.iterdir()], ["README.md"])
        text = read(folder / "README.md")
        for part in ("/sdd-amber:rebuild-export", ".amber/rebuild/export", "/sdd-amber:rebuild-import"):
            self.assertIn(part, text)
        (folder / "README.md").unlink()
        folder.rmdir()
        self.init("--repair")
        self.assertTrue((folder / "README.md").is_file())
        skill = read(ROOT / "skills" / "init" / "SKILL.md")
        self.assertIn("/sdd-amber:rebuild-import", skill)

    def test_amber_json_defaults(self):
        """[init-2] A new amber.json holds format version 1, project version 0.0.0 and the six layers."""
        self.init()
        data = self.config()
        self.assertEqual((data["formatVersion"], data["projectVersion"], data["layers"]), (1, "0.0.0", DEFAULT_LAYERS))
        self.assertEqual(validator.validate_named(data, "amber"), [])

    def test_requests_md_is_the_template(self):
        """[init-3][data-F2] requests.md has exactly the template text and no example wishes."""
        self.init()
        text = read(self.root / ".amber" / "inbox" / "requests.md")
        self.assertEqual(text, "# Requests\n\n<!-- Write new features, changes or corrections below this line, in your own words.\n"
                               "     Several wishes are fine. Then run /sdd-amber:resolve.\n"
                               "     This file is emptied again once its content has been taken over. -->\n")

    def test_gitignore_has_six_entries(self):
        """[data-96] The blueprint's .gitignore consists of the six lines."""
        self.init()
        self.assertEqual(read(self.root / ".amber" / ".gitignore").split(), [".state/", "status.json", "progress.json", "inbox/status.json",
                                                                              "inbox/request.json", "runtime-session-id"])

    def test_readme_has_rulebook_and_lists(self):
        """[init-4][data-73] The new README has the managed block, the generated list of areas and layers and a project part."""
        self.init()
        text = read(self.root / ".amber" / "README.md")
        self.assertIsNotNone(rulebook.managed_block(text))
        generated = rulebook.generated_block(text)
        for name in ("data", "api", "integrations"):
            self.assertIn("- `%s` \u2013 " % name, generated)
        for name in DEFAULT_LAYERS:
            self.assertIn("- `%s` \u2013 " % name, generated)
        self.assertIn("## Project-specific rules", text)
        self.assertLessEqual(len(text.split("\n")), 150)

    def test_managed_block_equals_the_template(self):
        """[data-76] The managed block of a new README is the shipped rulebook."""
        self.init()
        template = read(create.BLUEPRINT_TEMPLATE / "README.md")
        self.assertEqual(rulebook.managed_block(read(self.root / ".amber" / "README.md")), rulebook.managed_block(template))

    def test_overview_filled(self):
        """[data-8] The overview has the project name and description and the three standard areas."""
        self.init()
        bp = Blueprint(self.root)
        self.assertEqual(bp.overview.title, "Club \u00e4")
        self.assertEqual([r.area for r in bp.overview.rows], ["data", "api", "integrations"])
        self.assertIn("A club tool.", read(self.root / ".amber" / "behavior" / "overview.md"))

    def test_fresh_blueprint_validates(self):
        """[init-1] A new blueprint validates without errors."""
        self.init()
        code, errors, warnings, _ = self.validate_codes()
        self.assertEqual((code, errors), (0, []))
        self.assertNotIn("index-stale", warnings)
        self.assertNotIn("reference-block", warnings)

    def test_reference_blocks_written(self):
        """[init-16] init adds the import block to CLAUDE.md and the plain block to AGENTS.md, creating the files."""
        self.init()
        self.assertEqual(read(self.root / "CLAUDE.md"), "<!-- sdd-amber -->\nThis project uses sdd-amber. Before changing behavior, follow the rules in @.amber/README.md\n<!-- /sdd-amber -->\n")
        self.assertEqual(read(self.root / "AGENTS.md"), "<!-- sdd-amber -->\nThis project uses sdd-amber. Before changing behavior, read `.amber/README.md` and follow it.\n<!-- /sdd-amber -->\n")

    def test_running_twice_changes_nothing(self):
        """[init-22][init-6] Running init twice leaves every file unchanged and overwrites nothing."""
        self.init()
        first = snapshot(self.root)
        code, out, _ = self.init()
        self.assertEqual(code, 0)
        self.assertIn("nothing changed", out)
        code, out, _ = self.init("--repair")
        self.assertEqual(code, 0)
        second = snapshot(self.root)
        self.assertEqual(set(first) - {".amber/.state/log.jsonl", ".amber/status.json"}, set(second) - {".amber/.state/log.jsonl", ".amber/status.json"})
        for name in first:
            if name not in (".amber/.state/log.jsonl", ".amber/status.json"):
                self.assertEqual(first[name], second[name], name)

    def test_existing_files_are_never_overwritten(self):
        """[init-6] An existing file in .amber is kept as it is."""
        amber = self.root / ".amber"
        write(amber / "README.md", "my own readme\n")
        write(amber / "inbox" / "requests.md", "# Requests\n\nmy wish\n")
        self.init()
        self.assertEqual(read(amber / "README.md"), "my own readme\n")
        self.assertEqual(read(amber / "inbox" / "requests.md"), "# Requests\n\nmy wish\n")
        self.assertTrue((amber / "amber.json").is_file())

    def test_repair_adds_missing_files_only(self):
        """[init-21][init-20] Repair adds missing standard files, including requests.md, and changes no existing file."""
        self.init()
        amber = self.root / ".amber"
        (amber / "inbox" / "requests.md").unlink()
        (amber / "layers" / "copy" / "decisions" / "index.md").unlink()
        (amber / ".gitignore").unlink()
        write(amber / "layers" / "design" / "spec.md", "# my design\n")
        (self.root / "CLAUDE.md").unlink()
        write(self.root / "AGENTS.md", "# mine\n")
        before = snapshot(self.root)
        code, out, _ = self.init("--repair")
        self.assertEqual(code, 0)
        self.assertTrue((amber / "inbox" / "requests.md").is_file())
        self.assertTrue((amber / "layers" / "copy" / "decisions" / "index.md").is_file())
        self.assertTrue((amber / ".gitignore").is_file())
        self.assertIn("<!-- sdd-amber -->", read(self.root / "CLAUDE.md"))
        self.assertTrue(read(self.root / "AGENTS.md").startswith("# mine\n"))
        after = snapshot(self.root)
        self.assertEqual(read(amber / "layers" / "design" / "spec.md"), "# my design\n")
        for name, content in before.items():
            if name not in (".amber/.state/log.jsonl", ".amber/status.json", "AGENTS.md"):
                self.assertEqual(after[name], content, name)

    def test_repair_recreates_declared_layers_and_areas(self):
        """[init-21] Repair creates the standard files of layers and areas the blueprint declares."""
        self.make_blueprint(areas=("fees",))
        run_cli(["layer", "add", "accessibility"], self.root)
        import shutil
        shutil.rmtree(str(self.root / ".amber" / "layers" / "accessibility"))
        shutil.rmtree(str(self.root / ".amber" / "behavior" / "fees"))
        code, out, _ = run_cli(["init-blueprint", "--repair"], self.root)
        self.assertTrue((self.root / ".amber" / "layers" / "accessibility" / "spec.md").is_file())
        self.assertTrue((self.root / ".amber" / "behavior" / "fees" / "decisions" / "index.md").is_file())
        self.assertEqual(self.validate_codes()[1], [])

    def test_init_creates_nothing_elsewhere(self):
        """[init-27] Commands other than init never create .amber."""
        lonely = self.tmp / "lonely"
        lonely.mkdir()
        for args in (["validate"], ["status"], ["index"], ["trust"], ["area", "add", "x"], ["decision", "new", "--area", "a", "--title", "t"]):
            code, _, _ = run_cli(args, lonely)
            self.assertEqual(code, 2, args)
        self.assertEqual(list(lonely.iterdir()), [])


class InitTestSetupTests(ProjectTestCase):
    def test_detected_test_setup_is_stored_and_trusted_without_asking(self):
        """[init-25] [init-24] init-blueprint stores the detected test command and trust; no argument is needed."""
        write(self.root / "go.mod", "module x\n")
        code, out, err = run_cli(["init-blueprint", "--json"], self.root)
        self.assertEqual(code, 0, err)
        config = json.loads(read(self.root / ".amber" / "amber.json"))
        self.assertEqual(config["testCommand"], ["go", "test", "./..."])
        self.assertTrue((self.root / ".amber" / ".state" / "trust.json").is_file())

    def test_nothing_detected_stores_nothing(self):
        """[init-25] Without detectable test files no command is stored."""
        code, out, err = run_cli(["init-blueprint", "--json"], self.root)
        self.assertEqual(code, 0, err)
        self.assertIsNone(json.loads(read(self.root / ".amber" / "amber.json")).get("testCommand"))


class AreaLayerTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        run_cli(["init-blueprint", "--name", "P"], self.root)

    def test_area_add(self):
        """[data-88][init-10] area add creates the folder with the standard files, an overview row and refreshes the README."""
        code, out, _ = run_cli(["area", "add", "event-planning", "--description", "Events.", "--keywords", "event, date"], self.root)
        self.assertEqual(code, 0)
        base = self.root / ".amber" / "behavior" / "event-planning"
        spec_text = read(base / "spec.md")
        self.assertTrue(spec_text.startswith("# Event planning\n\n<!-- amber:area id=event-planning -->\n"))
        self.assertTrue((base / "decisions" / "index.md").is_file())
        bp = Blueprint(self.root)
        self.assertEqual([(r.area, r.description, r.keywords) for r in bp.overview.rows][-1], ("event-planning", "Events.", "event, date"))
        self.assertIn("- `event-planning` \u2013 Events.", read(self.root / ".amber" / "README.md"))
        self.assertIn("changed files:", out)
        self.assertEqual(self.validate_codes()[1], [])

    def test_area_add_placeholders_and_refusals(self):
        """[data-4] An area name must follow the ID rules and be new; the overview row holds placeholders."""
        run_cli(["area", "add", "members"], self.root)
        self.assertIn("TODO", read(self.root / ".amber" / "behavior" / "overview.md"))
        for name, code in (("Members", "invalid-id"), ("a" * 31, "invalid-id"), ("members", "id-exists"), ("tech", "id-exists"), ("data", "id-exists")):
            status, out, _ = run_cli(["area", "add", name, "--json"], self.root)
            self.assertEqual(status, 1, name)
            self.assertEqual(json.loads(out)["error"]["code"], code, name)

    def test_layer_add(self):
        """[data-89] layer add creates the folder, registers it in amber.json and refreshes the README block."""
        code, out, _ = run_cli(["layer", "add", "accessibility", "--purpose", "Accessibility rules."], self.root)
        self.assertEqual(code, 0)
        base = self.root / ".amber" / "layers" / "accessibility"
        self.assertTrue(read(base / "spec.md").startswith("# Accessibility\n\n<!-- amber:layer id=accessibility -->\n"))
        self.assertTrue((base / "decisions" / "index.md").is_file())
        self.assertEqual(self.config()["layers"], DEFAULT_LAYERS + ["accessibility"])
        self.assertIn("- `accessibility` \u2013 Accessibility rules.", read(self.root / ".amber" / "README.md"))
        self.assertEqual(self.validate_codes()[1], [])

    def test_rendered_standard_specs_are_empty_layers(self):
        """[data-6] The shipped layer specs are the rendering of the layer template with the default purposes."""
        for layer in DEFAULT_LAYERS:
            shipped = read(create.BLUEPRINT_TEMPLATE / "layers" / layer / "spec.md")
            purpose = Blueprint(self.root).specs[layer].purpose
            self.assertEqual(shipped.split("\n")[1:], create.render_spec("layer", layer, purpose).split("\n")[1:])


class TemplatingTests(unittest.TestCase):
    def test_substitution_rules(self):
        """[data-88] Placeholders are replaced, lone empty placeholder lines vanish and other braces stay."""
        text = "# {title}\n\n{rows}\nafter {x} {Upper} { spaced } {\"a\": 1}\n{empty}\nend\n"
        out = render(text, {"title": "T", "rows": "| a |\n| b |\n", "x": "1"})
        self.assertEqual(out, "# T\n\n| a |\n| b |\nafter 1 {Upper} { spaced } {\"a\": 1}\nend\n")


class ReferenceBlockTests(ProjectTestCase):
    def test_idempotent_single_block(self):
        """[init-17] Running again leaves exactly one block in each file."""
        write(self.root / "CLAUDE.md", "# Mine\n\nExisting text.\n")
        refblocks.write_reference_blocks(self.root)
        first = read(self.root / "CLAUDE.md")
        self.assertEqual(refblocks.write_reference_blocks(self.root), [])
        self.assertEqual(read(self.root / "CLAUDE.md"), first)
        self.assertEqual(first.count("<!-- sdd-amber -->"), 1)
        self.assertTrue(first.startswith("# Mine\n\nExisting text.\n\n<!-- sdd-amber -->"))

    def test_replaces_old_block_and_removes_duplicates(self):
        """[init-17] An outdated or duplicated block is replaced by exactly one current block."""
        old = "<!-- sdd-amber -->\nold text\n<!-- /sdd-amber -->\n"
        write(self.root / "CLAUDE.md", "top\n" + old + "middle\n" + old + "end\n")
        refblocks.write_reference_blocks(self.root)
        text = read(self.root / "CLAUDE.md")
        self.assertEqual(text.count("<!-- sdd-amber -->"), 1)
        self.assertNotIn("old text", text)
        self.assertTrue(text.startswith("top\n<!-- sdd-amber -->"))
        self.assertIn("middle\nend\n", text)

    def test_claude_imports_agents(self):
        """[init-18] When CLAUDE.md contains @AGENTS.md both files still get their block."""
        write(self.root / "CLAUDE.md", "@AGENTS.md\n")
        write(self.root / "AGENTS.md", "# agents\n")
        refblocks.write_reference_blocks(self.root)
        claude, agents = read(self.root / "CLAUDE.md"), read(self.root / "AGENTS.md")
        self.assertIn("@.amber/README.md", claude)
        self.assertTrue(claude.startswith("@AGENTS.md\n"))
        self.assertIn("read `.amber/README.md` and follow it.", agents)
        status = refblocks.reference_status(self.root)
        self.assertEqual((status["claude"], status["agents"], status["rulebookImport"]), ("ok", "ok", True))

    def test_symlink_writes_once(self):
        """[init-19] When one file is a symbolic link to the other the block is written once, in the CLAUDE.md form."""
        write(self.root / "AGENTS.md", "# shared\n")
        try:
            os.symlink("AGENTS.md", str(self.root / "CLAUDE.md"))
        except (OSError, NotImplementedError):
            self.skipTest("symbolic links are not available")
        changed = refblocks.write_reference_blocks(self.root)
        self.assertEqual(changed, ["CLAUDE.md"])
        self.assertTrue(os.path.islink(str(self.root / "CLAUDE.md")))
        text = read(self.root / "AGENTS.md")
        self.assertEqual(text.count("<!-- sdd-amber -->"), 1)
        self.assertIn("@.amber/README.md", text)
        self.assertEqual(refblocks.reference_status(self.root)["agents"], "ok")

    def test_keeps_crlf(self):
        """[api-4] A CRLF CLAUDE.md keeps its line endings when the block is added."""
        write(self.root / "CLAUDE.md", "# Mine\n", "\r\n")
        refblocks.write_reference_blocks(self.root)
        raw = (self.root / "CLAUDE.md").read_bytes()
        self.assertIn(b"<!-- sdd-amber -->\r\n", raw)
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))


class DetectTests(ProjectTestCase):
    def test_node_project(self):
        """[init-11] Detection reads package.json: language, test command, test paths and lint tools."""
        write(self.root / "package.json", json.dumps({"scripts": {"test": "jest"}, "devDependencies": {"jest": "1", "eslint": "9", "typescript": "5"}}))
        (self.root / "tests").mkdir()
        found = detect.detect(self.root)
        self.assertEqual(found["languages"], ["javascript", "typescript"])
        self.assertEqual(found["testCommand"], ["npm", "test"])
        self.assertEqual(found["testPaths"], ["tests/**"])
        self.assertIn("eslint", found["lintTools"])
        self.assertTrue(any("jest-junit" in note for note in found["notes"]))
        self.assertIsNone(found["testReport"])

    def test_python_project(self):
        """[init-11] Detection reads pyproject.toml: pytest command with a JUnit report option and ruff."""
        write(self.root / "pyproject.toml", "[tool.pytest.ini_options]\naddopts = '-q'\n\n[tool.ruff]\nline-length = 100\n")
        found = detect.detect(self.root)
        self.assertEqual(found["languages"], ["python"])
        self.assertEqual(found["testCommand"], ["python", "-m", "pytest", "--junitxml=reports/junit.xml"])
        self.assertEqual(found["testReport"], {"format": "junit", "path": "reports/junit.xml"})
        self.assertEqual(found["lintTools"], ["ruff"])

    def test_other_ecosystems(self):
        """[init-11] Detection knows Cargo.toml, go.mod, pom.xml, build.gradle and a Makefile test target."""
        for name, content, command in (("Cargo.toml", "[package]\n", ["cargo", "test"]), ("go.mod", "module x\n", ["go", "test", "./..."]),
                                       ("pom.xml", "<project/>", ["mvn", "test"]), ("build.gradle", "", ["gradle", "test"]),
                                       ("Makefile", "build:\n\techo\ntest:\n\techo\n", ["make", "test"])):
            folder = self.tmp / ("proj " + name)
            write(folder / name, content)
            self.assertEqual(detect.detect(folder)["testCommand"], command, name)
        empty = self.tmp / "empty"
        empty.mkdir()
        found = detect.detect(empty)
        self.assertEqual((found["testCommand"], found["languages"], found["confidence"]), (None, [], "none"))

    def test_area_path_proposal(self):
        """[init-14] Source folders under src/ are proposed as area paths."""
        for name in ("fees", "members", ".hidden", "__pycache__"):
            (self.root / "src" / name).mkdir(parents=True)
        write(self.root / "package.json", "{}")
        self.assertEqual(detect.detect(self.root)["proposedAreaPaths"], {"fees": ["src/fees/**"], "members": ["src/members/**"]})

    def test_detection_never_runs_commands(self):
        """[init-12] Detection only reads files; a script in package.json is not executed."""
        marker = self.root / "marker.txt"
        script = "python -c \"open('marker.txt','w').write('x')\""
        write(self.root / "package.json", json.dumps({"scripts": {"test": script, "pretest": script}}))
        write(self.root / "Makefile", "test:\n\tpython -c \"open('marker.txt','w').write('x')\"\n")
        code, out, _ = run_cli(["detect", "--json"], self.root)
        self.assertEqual(code, 0)
        self.assertFalse(marker.exists())
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "detect"), [])
        self.assertEqual(doc["testCommand"], ["npm", "test"])

    def test_detect_human_output(self):
        """[api-2] detect prints readable text without --json."""
        write(self.root / "go.mod", "module x\n")
        code, out, _ = run_cli(["detect"], self.root)
        self.assertIn("test command: go test ./...", out)
        self.assertIn("languages: go", out)


if __name__ == "__main__":
    unittest.main()
