"""The skill and agent files of the plugin: frontmatter, size limits, tools, no model names, existing CLI commands."""
import re
import unittest

from helpers import ROOT

from sdd_amber import cli
from sdd_amber.cli import registry

SKILLS_DIR = ROOT / "skills"
AGENTS_DIR = ROOT / "agents"

# disable-model-invocation and argument-hint per skill (section 5.0); None = no argument hint
SKILLS = {
    "init": ("true", "[project description]"),
    "presets": ("true", "[preset-name …]"),
    "extract": ("true", "[area] [--history]"),
    "resolve": ("false", None),
    "status": ("false", "[--area <name>]"),
    "review": ("false", "[--area <name>] [--model <alias>]"),
    "release": ("false", "[version] [--bump-files]"),
    "migrate": ("true", None),
    "rebuild-export": ("true", None),
    "rebuild-import": ("true", None),
    "rebuild": ("true", None),
    "architect": ("false", "[topic]"),
    "implement": ("true", "[--area <id>] [--feature <E-id>] [<rule-id> …]"),
}
SKILL_KEYS = {"name", "description", "when_to_use", "disable-model-invocation", "allowed-tools"}
SKILLS_WITH_ANSWERS = {"presets", "extract", "resolve", "release", "rebuild-import"}
AGENTS = {
    "amber-extractor": ("Read, Grep, Glob, Write", "40"),
    "amber-resolver": ("Read, Grep, Glob, Write, Edit, Bash", "150"),
    "amber-architect": ("Read, Grep, Glob, Write, Edit, Bash, WebSearch, WebFetch", "150"),
    "amber-test-writer": ("Read, Grep, Glob, Write, Edit, Bash", "150"),
    "amber-implementer": ("Read, Grep, Glob, Write, Edit, Bash", "150"),
    "amber-verifier": ("Read, Grep, Glob, Write, Bash", "150"),
    "amber-reviewer": ("Read, Grep, Glob, Write, Bash", "150"),
    "amber-judge": ("Read, Write", "150"),
}
MODEL_NAMES = re.compile(r"\b(haiku|sonnet|opus|fable)\b|claude-(haiku|sonnet|opus|fable)", re.IGNORECASE)
COMMAND_USE = re.compile(r'(?m)(?:`|bin/|^[\s>$*-]*)sdd-amber"?[ \t]+([a-z][a-z0-9-]*)(?:[ \t]+([a-z][a-z0-9-]*))?')


def split_file(path):
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    assert lines[0] == "---", "%s must start with frontmatter" % path
    end = lines.index("---", 1)
    front = {}
    for line in lines[1:end]:
        key, _, value = line.partition(":")
        value = value.strip()
        if len(value) > 1 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        front[key.strip()] = value
    return front, "\n".join(lines[end + 1:]), text.count("\n") + (0 if text.endswith("\n") else 1)


class FileBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli.discover_commands()
        cls.commands = set(registry.REGISTRY)
        cls.groups = {name.split(" ")[0] for name in cls.commands if " " in name}


class SkillFileTests(FileBase):
    def test_every_skill_exists_with_its_frontmatter(self):
        """[architect-F1][extract-F2][implement-F1][init-F1][migrate-F1][presets-F1][rebuild-F1][release-F3][resolve-F1][review-F1][status-F1][copy-7][tech-15][tech-16][integrations-12] Every skill of section 5.0 exists with exactly the documented frontmatter."""
        found = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir()}
        self.assertEqual(found, set(SKILLS))
        for name, (invocation, hint) in SKILLS.items():
            front, _, _ = split_file(SKILLS_DIR / name / "SKILL.md")
            expected = set(SKILL_KEYS) | ({"argument-hint"} if hint else set())
            self.assertEqual(set(front), expected, name)
            self.assertEqual(front["name"], name)
            self.assertEqual(front["disable-model-invocation"], invocation, name)
            starts = {"implement": ("resolve", "release"), "rebuild": ("release",)}.get(name, ())
            self.assertEqual(front["allowed-tools"], " ".join(["Bash(sdd-amber *)"] + ["Skill(sdd-amber:%s)" % s for s in starts]), name)
            if hint:
                self.assertEqual(front["argument-hint"], hint, name)
            self.assertTrue(0 < len(front["description"]) <= 300, "%s: description has %d characters" % (
                name, len(front["description"])))
            self.assertTrue(front["when_to_use"], name)
            self.assertNotIn("context", front)

    def resolver_text(self):
        return " ".join((ROOT / "agents" / "amber-resolver.md").read_text(encoding="utf-8").split())

    def test_extraction_findings_never_become_questions(self):
        """[resolve-51] Resolver and skill forbid questions about extracted findings; the acceptance bundle is gone."""
        text = self.resolver_text()
        self.assertIn("**A finding from `extract` never becomes a question**", text)
        self.assertIn("never lead to a question", self.skill_text("resolve"))
        for content in (text, self.skill_text("resolve")):
            self.assertNotIn("rules as written?", content)
            self.assertNotIn("Individual questions only for", content)

    def test_findings_are_settled_in_a_fixed_order(self):
        """[resolve-52] User instruction first, then today's behavior, then the correction of an evident defect."""
        text = self.resolver_text()
        places = [text.index(part) for part in ("the user's own instruction from the session history wins",
                                                "keep what the software does today", "an evident defect",
                                                "leave it out")]
        self.assertEqual(places, sorted(places))

    def test_deviating_rules_are_planned_in_a_feature_event(self):
        """[resolve-53] A settled rule that the software does not follow yet is planned and gets a feature event."""
        self.assertIn("differs from the software is `planned` and goes into a `--kind feature` event", self.resolver_text())

    def test_resolver_decides_open_points(self):
        """[resolve-54] The resolver decides all open points; only facts or texts known to nobody else are asked."""
        text = self.resolver_text()
        self.assertIn("Decide, do not ask", text)
        self.assertIn("which linter or formatter", text)
        self.assertIn("nobody but the user can know", text)
        self.assertIn("newer wish of the user replaces", text)
        self.assertNotIn("contradicts an existing rule, fixed requirement or", text)

    def test_unrankable_structural_choice_goes_to_the_comparison(self):
        """[resolve-55] Without a trigger the comparison still runs for a structural choice the resolver cannot rank."""
        self.assertIn("`none`", self.resolver_text())
        self.assertIn("cannot rank", self.resolver_text())
        self.assertIn("omit the trigger", self.skill_text("resolve"))

    def test_choices_of_an_extraction_are_visible(self):
        """[resolve-56] The choices are recorded in a decision and the summary says how to change them."""
        self.assertIn("Choices made while taking over the existing software", self.resolver_text())
        self.assertIn("a note in `requests.md` changes any of them", self.skill_text("resolve"))

    def skill_text(self, name):
        return (SKILLS_DIR / name / "SKILL.md").read_text(encoding="utf-8")

    def test_resolve_never_asks_in_the_conversation(self):
        """[resolve-50] The resolve skill has no question-tool step and says that the inbox is the dialog."""
        text = self.skill_text("resolve")
        self.assertIn("Never ask in the conversation", text)
        self.assertNotIn("Interactive quick questions", text)
        self.assertNotIn("the question tool takes", text)

    def test_extract_uses_history_only_on_argument(self):
        """[extract-28] [extract-29] Extract reads history only with --history, creates areas and starts without a question."""
        text = self.skill_text("extract")
        self.assertIn("--history", text)
        self.assertNotIn("Read your past messages", text)
        self.assertNotIn("ask \"Start extraction?\"", text)
        self.assertNotIn("let the user confirm", text)

    def test_release_takes_the_proposal_without_asking(self):
        """[release-15] [release-16] Release asks nothing; project files change only with --bump-files."""
        text = self.skill_text("release")
        self.assertIn("**No questions.**", text)
        self.assertIn("--bump-files", text)
        self.assertNotIn("ask the user to confirm or change", text)

    def test_implement_starts_release_at_the_end(self):
        """[implement-23] [release-17] A finished implement run starts the release skill, which the model may invoke."""
        self.assertIn("sdd-amber:release", self.skill_text("implement"))
        front, _, _ = split_file(SKILLS_DIR / "release" / "SKILL.md")
        self.assertEqual(front["disable-model-invocation"], "false")

    def test_rebuild_releases_automatically(self):
        """[rebuild-61] A finished rebuild starts the release skill; without changed rules it is a patch version."""
        self.assertIn("start the `sdd-amber:release` skill now", self.skill_text("rebuild"))
        self.assertIn("Skill(sdd-amber:release)", self.skill_text("rebuild"))
        self.assertIn("the software was rebuilt", self.skill_text("release"))

    def test_skill_size_limit(self):
        """[tech-17][integrations-13] Every SKILL.md has fewer than 200 lines."""
        for name in SKILLS:
            _, _, count = split_file(SKILLS_DIR / name / "SKILL.md")
            self.assertLess(count, 200, name)

    def test_skills_start_with_preflight_and_end_with_last_run(self):
        """[api-14] Every skill names the preflight and the last-run file; asking skills accept --answers."""
        for name in SKILLS:
            _, body, _ = split_file(SKILLS_DIR / name / "SKILL.md")
            self.assertIn("sdd-amber preflight --skill %s --json" % name, body, name)
            self.assertIn("sdd-amber last-run --skill %s " % name, body, name)
            if name in SKILLS_WITH_ANSWERS:
                self.assertIn("--answers", body, name)
                self.assertTrue((ROOT / "templates" / "schemas" / ("answers-%s.schema.json" % name)).is_file(), name)

    def test_skills_use_no_model_names(self):
        """[tech-14][integrations-13] No model name appears in a skill file; models come from the configuration."""
        for name in SKILLS:
            for path in (SKILLS_DIR / name).rglob("*.md"):
                _, body, _ = split_file(path) if path.name == "SKILL.md" else ({}, path.read_text(encoding="utf-8"), 0)
                self.assertIsNone(MODEL_NAMES.search(body), "%s names a model" % path)

    def test_status_runs_only_the_status_command(self):
        """[status-1] The status skill's only job is running the status command with the user's arguments."""
        _, body, _ = split_file(SKILLS_DIR / "status" / "SKILL.md")
        self.assertIn("sdd-amber status $ARGUMENTS", body)

    def test_review_checklist_exists(self):
        """[review-5] The review checklist lies next to the skill and the skill names it."""
        self.assertTrue((SKILLS_DIR / "review" / "checklist.md").is_file())
        _, body, _ = split_file(SKILLS_DIR / "review" / "SKILL.md")
        self.assertIn("skills/review/checklist.md", body)

    def test_commands_mentioned_exist(self):
        """[api-14] Every `sdd-amber <command>` mentioned in a skill, a phase file or an agent exists in the CLI."""
        paths = list(SKILLS_DIR.rglob("*.md")) + list(AGENTS_DIR.glob("*.md"))
        self.assertTrue(paths)
        for path in paths:
            text = split_file(path)[1] if path.read_text(encoding="utf-8").startswith("---\n") else path.read_text(encoding="utf-8")
            for match in COMMAND_USE.finditer(text):
                first, second = match.group(1), match.group(2)
                if first in ("is", "to", "and", "or", "the", "command", "program", "cli", "by", "in", "when", "project", "blueprint", "plugin"):
                    continue
                if first in self.groups:
                    if second is None:
                        continue
                    self.assertIn("%s %s" % (first, second), self.commands,
                                  "%s: unknown command `sdd-amber %s %s`" % (path.name, first, second))
                else:
                    self.assertIn(first, self.commands, "%s: unknown command `sdd-amber %s`" % (path.name, first))


class AgentFileTests(FileBase):
    def test_agent_frontmatter(self):
        """[tech-14][tech-18][integrations-13] Every agent has exactly name, description, tools, model inherit and maxTurns."""
        found = {p.stem for p in AGENTS_DIR.glob("*.md")}
        self.assertEqual(found, set(AGENTS))
        for name, (tools, turns) in AGENTS.items():
            front, _, _ = split_file(AGENTS_DIR / (name + ".md"))
            self.assertEqual(set(front), {"name", "description", "tools", "model", "maxTurns"}, name)
            self.assertEqual(front["name"], name)
            self.assertEqual(front["tools"], tools, name)
            self.assertEqual(front["model"], "inherit", name)
            self.assertEqual(front["maxTurns"], turns, name)
            self.assertTrue(0 < len(front["description"]) <= 400, name)

    def test_agent_size_and_result_block(self):
        """[tech-14][tech-15][tech-17][tech-19][integrations-13] Every agent prompt has fewer than 150 lines, forbids git writes and ends with the result block."""
        for name in AGENTS:
            _, body, count = split_file(AGENTS_DIR / (name + ".md"))
            self.assertLess(count, 150, name)
            self.assertIn("RESULT: ok | partial | blocked", body, name)
            self.assertIn("Open points:", body, name)
            self.assertIn("git write", body, name)
            self.assertIsNone(MODEL_NAMES.search(body), "%s names a model" % name)

    def test_agents_call_the_launcher_by_absolute_path(self):
        """[tech-4][integrations-10][hooks-F2] Agents call the CLI through the plugin-root path and never use hooks in frontmatter."""
        for name in AGENTS:
            front, body, _ = split_file(AGENTS_DIR / (name + ".md"))
            self.assertNotIn("hooks", front, name)
            for line in body.split("\n"):
                if re.search(r"(?<![\"/])\bsdd-amber (inbox|decision|audit|arch|area|rules|status|validate|index) ", line):
                    # allowed only as a continuation of a quoted launcher call or as a prose name in backticks
                    self.assertTrue('bin/sdd-amber"' in line or "`" in line, "%s: %s" % (name, line))


if __name__ == "__main__":
    unittest.main()
