"""The repository as a whole: manifest, marketplace, layout, code style, launchers, changelog and documentation index."""
import ast
import json
import re
import shutil
import subprocess
import unittest

from helpers import ROOT, ProjectTestCase, run_cli

MANIFEST = ROOT / ".claude-plugin" / "plugin.json"
SHIPPED = ("agents", "bin", "hooks", "presets", "scripts", "skills", "templates")
SKIPPED = {"__pycache__", ".git", ".idea", ".state", "reports"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def files(*folders, pattern="*"):
    for folder in folders:
        for path in sorted((ROOT / folder).rglob(pattern)):
            if path.is_file() and not SKIPPED & set(path.relative_to(ROOT).parts):
                yield path


def style_problems(name, source):
    """Problems of one Python source: syntax, unused imports, tabs, trailing blanks, final line break."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return ["%s:%s: %s" % (name, exc.lineno, exc.msg)]
    lines = source.split("\n")
    problems = ["%s:%d: tab" % (name, n) for n, line in enumerate(lines, 1) if "\t" in line]
    problems += ["%s:%d: trailing blank" % (name, n) for n, line in enumerate(lines, 1) if line != line.rstrip()]
    if source and not source.endswith("\n"):
        problems.append("%s: no line break at the end" % name)
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Import, ast.ImportFrom)) or getattr(node, "module", None) == "__future__":
            continue
        if "noqa: F401" in lines[node.lineno - 1]:      # imported for its effect, the comment says which
            continue
        rest = "\n".join(lines[:node.lineno - 1] + lines[node.end_lineno:])     # type comments count as a use
        for alias in node.names:
            word = (alias.asname or alias.name).split(".")[0]
            if not re.search(r"\b%s\b" % re.escape(word), rest):
                problems.append("%s:%d: unused import %s" % (name, node.lineno, word))
    return problems


class ManifestTests(unittest.TestCase):
    def test_manifest(self):
        """[integrations-5][integrations-F1][data-F1] The manifest has the name, all describing fields and the minimum version."""
        data = load(MANIFEST)
        self.assertEqual(data["name"], "sdd-amber")
        for key in ("version", "description", "author", "license", "keywords"):
            self.assertTrue(data[key], key)
        self.assertEqual(data["engines"], {"claude-code": ">=2.1.353"})

    def test_components_are_found_by_layout(self):
        """[integrations-7] The manifest lists no components; they lie in the standard folders."""
        self.assertFalse({"skills", "agents", "hooks", "commands", "bin", "mcpServers"} & set(load(MANIFEST)))
        for path in ("skills", "agents", "hooks/hooks.json", "bin/sdd-amber"):
            self.assertTrue((ROOT / path).exists(), path)

    def test_version_follows_the_release(self):
        """[integrations-6][operations-3] The manifest and the container name the version of the last release."""
        version = load(MANIFEST)["version"]
        self.assertEqual(version, load(ROOT / ".amber" / "amber.json")["projectVersion"])
        dockerfile = (ROOT / "examples" / "agentcore" / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("ARG SDD_AMBER_VERSION=%s\n" % version, dockerfile)

    def test_marketplace(self):
        """[operations-1] The marketplace file offers the plugin from this repository; the README names the local way."""
        entry = [p for p in load(ROOT / ".claude-plugin" / "marketplace.json")["plugins"] if p["name"] == "sdd-amber"]
        self.assertEqual([p["source"] for p in entry], ["./"])
        self.assertIn("claude --plugin-dir ", (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_license(self):
        """[operations-5] The LICENSE file is the license named in the manifest."""
        self.assertEqual(load(MANIFEST)["license"], "MIT")
        self.assertTrue((ROOT / "LICENSE").read_text(encoding="utf-8").startswith("MIT License"))


class LayoutTests(ProjectTestCase):
    def test_no_path_leaves_the_plugin(self):
        """[integrations-11] No shipped instruction, hook or template names a folder above the plugin."""
        for path in files("agents", "hooks", "skills", "templates"):
            self.assertNotIn("../", path.read_text(encoding="utf-8"), str(path))

    def test_plugin_folder_stays_unchanged(self):
        """[integrations-9] Commands that write to a project change nothing in the plugin's own folder."""
        def state():
            return {str(p): (p.stat().st_mtime_ns, p.stat().st_size) for p in files(*SHIPPED)}
        before = state()
        for args in (["init-blueprint"], ["area", "add", "fees"], ["index"], ["status", "--write"], ["migrate"],
                     ["presets", "install", "docs-split"], ["inbox", "add", "--text", "A note."], ["inventory"]):
            self.assertEqual(run_cli(args, self.root)[0], 0, args)
        self.assertEqual(state(), before)

    def test_every_area_path_exists(self):
        """[tech-5] Each path of the area mapping leads to files, and each package folder belongs to an area."""
        mapping = load(ROOT / ".amber" / "amber.json")["areaPaths"]
        for area, patterns in mapping.items():
            for pattern in patterns:
                self.assertTrue(any(ROOT.glob(pattern)), "%s: %s" % (area, pattern))
        known = {p.split("/")[2] for patterns in mapping.values() for p in patterns if p.startswith("scripts/")}
        folders = {p.name for p in (ROOT / "scripts" / "sdd_amber").iterdir() if p.is_dir()} - SKIPPED
        self.assertEqual(folders, known)

    def test_template_folders(self):
        """[tech-7] The blueprint skeleton and the schemas lie in templates/, and no folder there is named .amber."""
        self.assertTrue((ROOT / "templates" / "blueprint" / "amber.json").is_file())
        self.assertTrue(list((ROOT / "templates" / "schemas").glob("*.schema.json")))
        self.assertEqual(list((ROOT / "templates").rglob(".amber")), [])

    def test_rulebook_size(self):
        """[tech-17] The rulebook template has fewer than 150 lines."""
        text = (ROOT / "templates" / "blueprint" / "README.md").read_text(encoding="utf-8")
        self.assertLess(len(text.splitlines()), 150)

    def test_skills_call_the_bare_command(self):
        """[api-F1][tech-4] Skills start the program as the bare command sdd-amber."""
        for path in files("skills", pattern="SKILL.md"):
            text = path.read_text(encoding="utf-8")
            self.assertIn("`sdd-amber ", text, str(path))
            self.assertNotIn("bin/sdd-amber", text, str(path))


class SourceTests(unittest.TestCase):
    def test_python_style(self):
        """[linting-8] Python files have no unused import, tab, trailing blank or missing final line break."""
        problems = []
        for path in files("scripts", "tests", "examples", "presets", pattern="*.py"):
            problems += style_problems(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8"))
        self.assertEqual(problems, [])

    def test_style_check_finds_problems(self):
        """[linting-8] The style check reports each kind of problem."""
        found = " | ".join(style_problems("x.py", "import os\nimport re\nif re:\n\tpass \nx = 1"))
        for text in ("unused import os", "x.py:4: tab", "x.py:4: trailing blank", "no line break"):
            self.assertIn(text, found)
        self.assertNotIn("unused import re", found)
        self.assertIn("x.py:1:", style_problems("x.py", "def (:\n")[0])

    def test_json_files_parse(self):
        """[linting-7] Every JSON file of the repository parses."""
        paths = list(files(".", pattern="*.json"))
        self.assertGreater(len(paths), 40)
        for path in paths:
            with self.subTest(path=str(path)):
                load(path)

    @unittest.skipIf(shutil.which("sh") is None, "no POSIX sh found")
    def test_shell_syntax(self):
        """[linting-7] The launcher and the example shell scripts pass the shell's syntax check."""
        for path in [ROOT / "bin" / "sdd-amber"] + list(files("examples", pattern="*.sh")):
            done = subprocess.run([shutil.which("sh"), "-n", path.as_posix()], capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stderr), (0, ""), str(path))

    def test_line_endings_are_fixed(self):
        """[operations-8][tech-22] The repository settings keep the line endings of both launchers."""
        lines = [line.split() for line in (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()]
        self.assertIn(["bin/sdd-amber", "text", "eol=lf"], lines)
        self.assertIn(["bin/sdd-amber.cmd", "text", "eol=crlf"], lines)


class DocumentTests(unittest.TestCase):
    def test_changelog_format(self):
        """[release-11] The changelog has the standard header, newest version first and only the standard groups."""
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Changelog\n"))
        self.assertIn("keepachangelog.com", text.split("\n## ")[0])
        heads = re.findall(r"(?m)^## (.*)$", text)
        versions = []
        for head in heads:
            match = re.fullmatch(r"\[(\d+)\.(\d+)\.(\d+)\] - \d{4}-\d\d-\d\d", head)
            self.assertTrue(match, head)
            versions.append(tuple(map(int, match.groups())))
        self.assertEqual(versions, sorted(set(versions), reverse=True))
        self.assertEqual("%d.%d.%d" % versions[0], load(MANIFEST)["version"])
        groups = ["Added", "Changed", "Deprecated", "Removed", "Fixed", "Security"]
        for section in text.split("\n## ")[1:]:
            names = re.findall(r"(?m)^### (.*)$", section)
            self.assertEqual(names, [g for g in groups if g in names])

    def test_documentation_indexes(self):
        """[docs-2] Each documentation folder has an index that lists all its documents with a description."""
        for folder in ("user", "developer", "integration"):
            index = (ROOT / "docs" / folder / "index.md").read_text(encoding="utf-8")
            for path in (ROOT / "docs" / folder).glob("*.md"):
                if path.name != "index.md":
                    self.assertRegex(index, r"(?m)^\| .*\]\(%s\).*\|$" % re.escape(path.name), folder)


if __name__ == "__main__":
    unittest.main()
